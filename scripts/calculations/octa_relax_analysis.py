#!/usr/bin/env python3
"""
octa_relax_analysis.py
======================
목적: octa census npz(relax 후 좌표 전량)를 near-인덱스 한계 없이 재분석.
      csv의 d6_std(초기 near 기반)가 BFGS relax 후 어긋나는 문제를 우회하고,
      relax 후 실제 좌표로 (1) 진짜 octahedral 재판정 (2) 이완량-trap 관계
      (3) Cr/Ni 조성이 이완을 어떻게 가르는지 를 직접 계산.

입력: octa_static_run 폴더(또는 ckpt 폴더)의 sus_*_b*_s*.npz 들
출력: octa_relax_reanalysis.csv (자리별 재계산 지표)
      + 콘솔에 요약 통계

npz 키 (octa_pipeline.py 저장 형식):
  h_pos_final       : relax 후 H 위치 (3,)
  relaxed_clean_pos : H 없이 relax한 깨끗한 슬랩 좌표 (N,3)  ← disp 기준
  slabH_pos         : H 넣고 relax한 전체 좌표 (N+1,3, 마지막이 H)
  near_idx          : 초기 6배위 인덱스 (참고용, 신뢰 안 함)
  symbols           : host 원소 배열 (N,)
  cell              : 셀 (3,3)
  E_H, E0, E_slabH, material, batch_seed, site_idx, label
"""

import numpy as np
import pandas as pd
import glob, os, sys

# ── 설정 ──
SEARCH_DIRS = [r".\octa_static_omat"]
OUT_CSV = "octa_relax_reanalysis.csv"
OCTA_NN_CUTOFF = 2.6   # 이 거리 안쪽 원자를 "이웃 후보"로 (fcc octa 1NN ~1.8, 2NN ~2.5)
N_SHELL = 6            # octahedral = 6배위


def mic_vec(dvecs, cell):
    """최소 이미지 규약: 변위벡터들을 셀 기준 최단으로 접기. dvecs (M,3)."""
    inv = np.linalg.inv(cell)
    frac = dvecs @ inv
    frac -= np.round(frac)
    return frac @ cell


def analyze_one(npz_path):
    """npz 하나 = 자리 하나 재분석. dict 반환 (실패 시 None)."""
    try:
        d = np.load(npz_path, allow_pickle=True)
    except Exception:
        return None
    # ★ static census npz인지 키로 확인 (md/hfill 등 다른 형식 건너뜀)
    required = {"h_pos_final", "relaxed_clean_pos", "slabH_pos", "cell", "symbols", "E_H"}
    if not required.issubset(set(d.keys())):
        return None

    hp = np.asarray(d["h_pos_final"], dtype=float)          # relax 후 H (3,)
    clean = np.asarray(d["relaxed_clean_pos"], dtype=float)  # H없이 relax (N,3)
    slabH = np.asarray(d["slabH_pos"], dtype=float)          # H넣고 relax (N+1,3)
    cell = np.asarray(d["cell"], dtype=float)
    sym = np.asarray(d["symbols"])
    N = len(clean)

    # H 넣고 relax한 host 좌표 = slabH의 앞 N개 (마지막이 H)
    hostH = slabH[:N]

    # ── (A) relax 후 실제 6배위 재탐지 (near_idx 안 씀) ──
    # H에서 모든 host까지 MIC 거리
    dvec = mic_vec(hostH - hp[None, :], cell)
    dist = np.linalg.norm(dvec, axis=1)
    order = np.argsort(dist)
    near6 = order[:N_SHELL]              # 진짜 최근접 6개 (relax 후)
    d6 = dist[near6]

    # octahedral 품질 지표 (relax 후 실제)
    d6_mean = float(d6.mean())
    d6_std_real = float(d6.std())        # ★ 진짜 6배위 거리 표준편차 (csv와 다름)
    d6_min, d6_max = float(d6.min()), float(d6.max())
    nn_dist = float(dist[order[0]])      # 최근접

    # H가 6배위 중심에서 벗어난 정도 (relax 후 실제 중심)
    center = hostH[near6].mean(axis=0)
    h_offset = float(np.linalg.norm(mic_vec((hp - center)[None, :], cell)[0]))

    # octahedral 판정: 6배위 거리가 충분히 균일한가
    # fcc octa면 6개 거리가 비슷(std 작음). 1NN+2NN 섞이면 std 큼.
    is_octa = (d6_std_real < 0.25) and (d6_max < 2.3)   # relax 후 실제 기준

    # ── (B) 이완량 재계산 (H 없는 clean → H 넣은 hostH, 같은 인덱스) ──
    # 6배위 원자들이 H 도입으로 얼마나 움직였나 (clean 기준)
    disp_all = np.linalg.norm(mic_vec(hostH - clean, cell), axis=1)
    disp6_real = float(disp_all[near6].mean())    # ★ 진짜 6배위 이완량
    disp6_max = float(disp_all[near6].max())
    disp_total = float(disp_all.sum())             # 전체 격자 이완

    # ── (C) 조성 (relax 후 실제 6배위 기준) ──
    near_sym = sym[near6]
    comp = {el: int((near_sym == el).sum()) for el in ["Fe", "Cr", "Ni", "Mo"]}
    nn_symbol = str(sym[order[0]])

    return {
        "material": str(d["material"]),
        "batch_seed": int(d["batch_seed"]),
        "site_idx": int(d["site_idx"]),
        "label_csv": str(d["label"]),          # csv 초기 라벨 (참고)
        "E_H": float(d["E_H"]),
        # relax 후 실제 6배위 조성 (csv 라벨과 다를 수 있음!)
        "Fe6r": comp["Fe"], "Cr6r": comp["Cr"], "Ni6r": comp["Ni"], "Mo6r": comp["Mo"],
        # relax 후 실제 기하
        "d6_mean_real": round(d6_mean, 4),
        "d6_std_real": round(d6_std_real, 4),
        "d6_min": round(d6_min, 4), "d6_max": round(d6_max, 4),
        "nn_dist": round(nn_dist, 4),
        "nn_symbol": nn_symbol,
        "h_offset": round(h_offset, 4),
        "is_octa": bool(is_octa),
        # relax 후 실제 이완량
        "disp6_real": round(disp6_real, 4),
        "disp6_max": round(disp6_max, 4),
        "disp_total": round(disp_total, 4),
    }


def main():
    # npz 수집
    files = []
    for dd in SEARCH_DIRS:
        files += glob.glob(os.path.join(dd, "sus_*_b*_s*.npz"))  # ★ recursive 끔 (폴더 직속만)
    files = sorted(set(files))
    if not files:
        print("npz를 못 찾음. SEARCH_DIRS 경로 확인:", SEARCH_DIRS)
        print("현재 위치에서 보이는 npz:")
        for f in glob.glob("**/*.npz", recursive=True)[:10]:
            print("  ", f)
        sys.exit(1)

    print(f"npz {len(files)}개 발견. 재분석 시작...")
    rows = []
    fail = 0
    for i, f in enumerate(files):
        r = analyze_one(f)
        if r is None:
            fail += 1
            continue
        rows.append(r)
        if (i + 1) % 200 == 0:
            print(f"  {i+1}/{len(files)}...")

    df = pd.DataFrame(rows)
    df.to_csv(OUT_CSV, index=False)
    print(f"\n저장: {OUT_CSV} ({len(df)}자리, 실패 {fail})")

    # ── 요약 통계 ──
    print("\n" + "=" * 60)
    print("① 진짜 octahedral인가 (relax 후 실제 6배위 기준)")
    print("=" * 60)
    print(f"  is_octa=True: {df.is_octa.sum()} / {len(df)} ({df.is_octa.mean()*100:.1f}%)")
    print(f"  d6_std_real 분포: 중앙 {df.d6_std_real.median():.3f}, "
          f"95%ile {df.d6_std_real.quantile(0.95):.3f}")
    print(f"  E_H 전체 음수(trap): {(df.E_H<0).sum()}/{len(df)}, "
          f"양수: {(df.E_H>=0).sum()}")
    nonocta = df[~df.is_octa]
    if len(nonocta):
        print(f"  非octa {len(nonocta)}개의 E_H 평균: {nonocta.E_H.mean():.3f} "
              f"(정상 octa: {df[df.is_octa].E_H.mean():.3f})")

    print("\n" + "=" * 60)
    print("② 이완량(disp6_real) ↔ trap 깊이(E_H) 관계  ★ 핵심 인사이트")
    print("=" * 60)
    print(f"  전체 상관 r = {df[['disp6_real','E_H']].corr().iloc[0,1]:.3f}")
    print(f"  (음수 = 많이 이완할수록 깊은 trap)")
    for lo, hi in [(0, 0.03), (0.03, 0.06), (0.06, 0.09), (0.09, 1)]:
        s = df[(df.disp6_real >= lo) & (df.disp6_real < hi)]
        if len(s):
            print(f"    disp6 {lo:.2f}-{hi:.2f}: E_H {s.E_H.mean():.3f} (n={len(s)})")

    print("\n" + "=" * 60)
    print("③ 조성(relax 후 실제)이 이완·trap을 어떻게 가르나")
    print("=" * 60)
    fe6 = df[(df.Cr6r == 0) & (df.Ni6r == 0) & (df.Mo6r == 0)]
    fe6_EH = fe6.E_H.mean() if len(fe6) else np.nan
    print(f"  Fe6 기준 E_H = {fe6_EH:.4f} (n={len(fe6)})")
    for el in ["Cr", "Ni"]:
        col = f"{el}6r"
        o = "Ni6r" if el == "Cr" else "Cr6r"
        line = df[(df[o] == 0) & (df.Mo6r == 0)]
        print(f"  -- {el} 순도라인 (relax 후 실제 6배위) --")
        for n in range(4):
            s = line[line[col] == n]
            if len(s):
                print(f"    n={n}: E_H {s.E_H.mean():.4f} "
                      f"(ΔE {s.E_H.mean()-fe6_EH:+.4f}) "
                      f"disp6 {s.disp6_real.mean():.4f} "
                      f"n={len(s)}")

    print("\n" + "=" * 60)
    print("④ csv 라벨 vs relax 후 실제 조성 불일치 (원소 이동 확인)")
    print("=" * 60)
    # csv 라벨에서 조성 파싱해서 relax 후와 비교
    def parse_label(lab):
        import re
        c = {"Fe":0,"Cr":0,"Ni":0,"Mo":0}
        for el,nn in re.findall(r'(Fe|Cr|Ni|Mo)(\d+)', str(lab)):
            c[el] = int(nn)
        return c
    mism = 0
    for _, r in df.iterrows():
        lc = parse_label(r["label_csv"])
        if (lc["Cr"] != r["Cr6r"]) or (lc["Ni"] != r["Ni6r"]) or (lc["Mo"] != r["Mo6r"]):
            mism += 1
    print(f"  초기라벨 ≠ relax후 조성: {mism}/{len(df)} ({mism/len(df)*100:.1f}%)")
    print(f"  → 이게 'relax 중 원소가 이동해 6배위 조성이 바뀐' 자리.")
    print(f"     높으면 csv 조성 라벨 자체를 relax 후로 재정의해야 함.")


if __name__ == "__main__":
    main()