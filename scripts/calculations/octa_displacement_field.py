#!/usr/bin/env python3
"""
octa_displacement_field.py
==========================
목적: octa census npz의 '전체 변위장'으로 H trap의 국소성을 직접 규명.
      csv의 disp6(6배위 요약)을 넘어, H 도입이 격자를 거리별로 어떻게
      흔드는지(변위장 거리 감쇠)를 1562자리 전체에서 계산.

핵심 질문:
  ① H 영향이 1NN(6배위)에 집중되고 2NN부터 급감하는가? (= trap 국소성)
  ② H가 주변을 미는가/당기는가? (radial 변위 = 국부 팽창/수축)
  ③ 이 국소성이 조성(Cr/Ni)·trap 깊이와 어떻게 연관되는가?

★ 주의 (DFT 정합):
  - "H가 주변 민다(국부 팽창)"는 H interstitial 공통 거동.
    원소별 차이를 '인과 메커니즘'으로 단정하지 말 것 (DFT는 Cr=chemistry,
    Mo=strain으로 분리). 이 분석은 'trap의 국소성' 증거로만 사용.
  - 자성 정보는 npz에 없음 (CHGNet census는 자성 출력 안 함).

입력: octa_static_run 폴더의 sus_*_b*_s*.npz (1562개)
출력: octa_dispfield.csv (자리별 변위장 지표)
      + 콘솔 요약 (DFT방 의뢰용 정리)

npz 키:
  h_pos_final, relaxed_clean_pos(H없이 relax), slabH_pos(H넣고 relax),
  cell, symbols, E_H, label, material, batch_seed, site_idx
"""

import numpy as np
import pandas as pd
import glob, os, sys

# ── 설정 ──
SEARCH_DIRS = [r".\octa_static_omat"]
OUT_CSV = "octa_dispfield.csv"

# 거리 쉘 경계 (Å) — fcc Fe: 1NN octa~1.8, 2NN~2.5, 3NN~3.6...
SHELL_EDGES = [0.0, 2.2, 3.2, 4.2, 5.5, 9.0]
SHELL_NAMES = ["1NN", "2NN", "3NN", "4NN", "far"]


def mic(dvecs, cell):
    """최소 이미지 규약."""
    inv = np.linalg.inv(cell)
    frac = dvecs @ inv
    frac -= np.round(frac)
    return frac @ cell


def analyze_one(npz_path):
    try:
        d = np.load(npz_path, allow_pickle=True)
    except Exception:
        return None
    req = {"h_pos_final", "relaxed_clean_pos", "slabH_pos", "cell", "symbols", "E_H"}
    if not req.issubset(set(d.files)):
        return None

    hp = np.asarray(d["h_pos_final"], float)
    clean = np.asarray(d["relaxed_clean_pos"], float)   # H 없이 relax
    slabH = np.asarray(d["slabH_pos"], float)           # H 넣고 relax
    cell = np.asarray(d["cell"], float)
    sym = np.asarray(d["symbols"])
    N = len(clean)
    hostH = slabH[:N]

    # H 도입에 의한 각 원자 변위 (clean → hostH, 같은 인덱스)
    disp_vec = mic(hostH - clean, cell)
    disp = np.linalg.norm(disp_vec, axis=1)

    # H로부터의 거리 (relax 후)
    dvec_to_H = mic(hostH - hp[None, :], cell)
    dist = np.linalg.norm(dvec_to_H, axis=1)

    # radial 성분 (양수=H에서 멀어짐=밀림/팽창, 음수=끌림/수축)
    unit_to_H = dvec_to_H / (dist[:, None] + 1e-12)
    radial = np.sum(disp_vec * unit_to_H, axis=1)

    row = {
        "material": str(d["material"]),
        "batch_seed": int(d["batch_seed"]),
        "site_idx": int(d["site_idx"]),
        "label": str(d["label"]),
        "E_H": float(d["E_H"]),
    }

    # ── 쉘별 평균 변위 + radial ──
    for i, name in enumerate(SHELL_NAMES):
        lo, hi = SHELL_EDGES[i], SHELL_EDGES[i + 1]
        m = (dist >= lo) & (dist < hi)
        row[f"disp_{name}"] = round(float(disp[m].mean()), 5) if m.any() else np.nan
        row[f"radial_{name}"] = round(float(radial[m].mean()), 5) if m.any() else np.nan
        row[f"n_{name}"] = int(m.sum())

    # ── 국소성 지표: 1NN 변위 대비 far 변위 비 (클수록 국소적) ──
    d1 = row.get("disp_1NN", np.nan)
    df_ = row.get("disp_far", np.nan)
    row["localization_ratio"] = round(float(d1 / df_), 3) if (df_ and df_ > 1e-6) else np.nan

    # ── 전체 격자 이완 + H 1NN 조성 (relax 후) ──
    near6 = np.argsort(dist)[:6]
    near_sym = sym[near6]
    for el in ["Fe", "Cr", "Ni", "Mo"]:
        row[f"{el}6"] = int((near_sym == el).sum())
    row["disp_total"] = round(float(disp.sum()), 4)
    row["disp6_mean"] = round(float(disp[near6].mean()), 5)

    return row


def main():
    files = []
    for dd in SEARCH_DIRS:
        files += glob.glob(os.path.join(dd, "sus_*_b*_s*.npz"))
    files = sorted(set(files))
    if not files:
        print("npz 못 찾음. SEARCH_DIRS 확인:", SEARCH_DIRS)
        for f in glob.glob("**/*.npz", recursive=True)[:10]:
            print("  보임:", f)
        sys.exit(1)

    print(f"npz {len(files)}개. 변위장 분석 시작...")
    rows = []
    for i, f in enumerate(files):
        r = analyze_one(f)
        if r:
            rows.append(r)
        if (i + 1) % 200 == 0:
            print(f"  {i+1}/{len(files)}...")

    df = pd.DataFrame(rows)
    df.to_csv(OUT_CSV, index=False)
    print(f"\n저장: {OUT_CSV} ({len(df)}자리)\n")

    # ═══════════ DFT방 의뢰용 요약 ═══════════
    print("=" * 64)
    print("① 변위장 거리 감쇠 — H trap의 국소성 (전체 평균)")
    print("=" * 64)
    for name in SHELL_NAMES:
        c = f"disp_{name}"
        if c in df:
            print(f"  {name:4s}: 평균변위 {df[c].mean():.5f} Å  "
                  f"(radial {df['radial_'+name].mean():+.5f})")
    print(f"\n  국소화 비율 (1NN/far): {df.localization_ratio.median():.1f}배 (중앙값)")
    print("  → 1NN >> far 면 H 영향이 국소적 = trap 국소현상 증거")

    print("\n" + "=" * 64)
    print("② 국부 팽창/수축 (radial 부호)")
    print("=" * 64)
    print(f"  1NN radial: {df.radial_1NN.mean():+.5f} Å "
          f"({'팽창(밀림)' if df.radial_1NN.mean()>0 else '수축(끌림)'})")
    print("  → 양수면 H가 1NN을 바깥으로 밂 = 국부 격자 팽창")

    print("\n" + "=" * 64)
    print("③ 국소성 ↔ trap 깊이 / 조성 (상관)")
    print("=" * 64)
    print(f"  disp_1NN vs E_H 상관: r={df[['disp_1NN','E_H']].corr().iloc[0,1]:+.3f}")
    print(f"  localization_ratio vs E_H: r={df[['localization_ratio','E_H']].corr().iloc[0,1]:+.3f}")
    # 조성별 1NN 변위
    print("\n  조성별 1NN 변위 / radial (relax후 6배위):")
    fe6 = df[(df.Cr6==0)&(df.Ni6==0)&(df.Mo6==0)]
    print(f"    Fe6:  disp_1NN {fe6.disp_1NN.mean():.5f}  radial {fe6.radial_1NN.mean():+.5f} (n={len(fe6)})")
    for el in ["Cr", "Ni"]:
        o = "Ni6" if el == "Cr" else "Cr6"
        for n in [1, 2, 3]:
            s = df[(df[f"{el}6"] == n) & (df[o] == 0) & (df.Mo6 == 0)]
            if len(s) >= 5:
                print(f"    {el}{n}:  disp_1NN {s.disp_1NN.mean():.5f}  "
                      f"radial {s.radial_1NN.mean():+.5f} (n={len(s)})")

    print("\n" + "=" * 64)
    print("④ DFT방 의뢰 포인트 (정합성 확인 요청)")
    print("=" * 64)
    print("""  census 변위장 관찰:
    - H 영향 1NN 집중, 2NN부터 급감 (국소성)
    - 1NN 국부 팽창 (radial 양수)
    - 조성별 1NN 변위 차이 (Cr vs Ni)

  DFT방 확인 요청:
    Q1. 국부 팽창(radial+)이 DFT vc-relax 변위장과 방향 일치하는가?
    Q2. Cr/Ni의 1NN 변위 차이가 DFT 메커니즘(Cr chemistry/자성,
        Mo strain)과 모순되지 않는가?
        ★ 주의: '국부 팽창'을 Cr 특이 메커니즘으로 쓰면 안 됨
          (H interstitial 공통). trap '국소성' 증거로만.
    Q3. localization(국소성)은 양적 보강이지 새 인과 주장 아님 — 동의?
  """)


if __name__ == "__main__":
    main()