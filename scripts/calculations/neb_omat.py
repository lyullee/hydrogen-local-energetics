#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
neb_omat.py — 4.4 확산 경로 계산 (MACE-omat-0)

무엇을 하나
  수소가 한 자리에서 옆자리로 넘어갈 때 넘어야 하는 언덕 높이를 잰다.
  fcc(오스테나이트)와 bcc(페라이트) 둘 다 재서 비교한다.
  4.4 의 핵심 주장이 "fcc 가 bcc 보다 수소를 훨씬 잘 가둔다" 이다.

왜 새로 만들었나
  mlip_cross_compare_v2.py 에는 fcc 만 있고 bcc 함수가 없었다.
  그리고 격자상수 기본값이 3.4855 라 MACE-omat 평형(3.3982)과 달랐다.

계산 3종
  fcc_full   octa -> octa   (11 image)  전체 경로 모양
  fcc_half   octa -> tetra  ( 9 image)  ★안장점 높이 확정용
             전체 경로는 봉우리가 둘이라 CI-NEB 가 하나만 오른다.
             반쪽으로 자르면 봉우리가 하나뿐이라 정확히 수렴한다.
  bcc        tetra -> tetra ( 9 image)  ★4.4 비교 대상

기하 (검증 완료)
  fcc  octa-host  a/2      = 1.6991    octa-octa  a/sqrt2   = 2.4029
       octa 배위 6,  tetra 배위 4,  그 사이 공유면 배위 3
  bcc  tetra-host sqrt5/4a = 1.5912    tetra-tetra a/(2sqrt2) = 1.0064
       tetra 배위 4,  ★안장점(공유 삼각면) 배위 3   (fcc 와 다르다)

사용
  python neb_omat.py --system fcc_half        ★먼저 이것
  python neb_omat.py --system bcc             ★4.4 필수
  python neb_omat.py --system fcc_full
  python neb_omat.py --system all

출력
  neb_omat.csv        결과 한 줄씩
  콘솔에 이미지별 배위 / 분율좌표 / 최근접 8개 거리
"""

import argparse
import csv
import os
import sys
import time

import numpy as np
from ase import Atom
from ase.build import bulk
from ase.optimize import BFGS

# ── MACE-omat-0 상수 (v3 §3-1) ──────────────────────────────
A_FCC = 3.3982
A_BCC = 2.8464
REP = (4, 4, 4)          # fcc 256원자 / bcc 128원자
FMAX = 0.05
STEPS = 300
# 참고값
DFT_NEB_FCC = 0.44       # Hirata 2018, AFM fcc, O1-T-O3 이동에너지
CHGNET_NEB_FCC = 0.2434
CHGNET_NEB_BCC = 0.030


def load_calc(dtype="float64"):
    """★구조 최적화이므로 float64. float32 승인은 MD 전용 (v3 §4)."""
    from mace.calculators import mace_mp
    return mace_mp(model="medium-omat-0", default_dtype=dtype)


def relax(atoms, fmax=FMAX, steps=STEPS):
    opt = BFGS(atoms, logfile=None)
    opt.run(fmax=fmax, steps=steps)
    return opt.get_number_of_steps()


def add_h(host, frac, a):
    at = host.copy()
    at.append(Atom("H", position=np.array(frac) * a))
    return at, len(at) - 1


def probe(at, hi, cutoff):
    """배위수 + 분율좌표 + 최근접 8개 거리. 직각셀 MIC."""
    L = np.diag(np.array(at.cell))
    p = at.positions[hi]
    d = []
    for i in range(len(at)):
        if i == hi:
            continue
        v = at.positions[i] - p
        v -= np.round(v / L) * L
        d.append(np.linalg.norm(v))
    d = np.sort(np.asarray(d))
    frac = at.get_scaled_positions()[hi]
    return int((d <= cutoff).sum()), np.round(frac, 4), np.round(d[:8], 3)


# ── 계산 설정 3종 ────────────────────────────────────────────
SYSTEMS = {
    "fcc_full": dict(lat="fcc", a=A_FCC, nimg=11, cut_f=0.55,
                     ini=(0.5, 0.0, 0.0), fin=(0.0, 0.5, 0.0),
                     d_ideal=lambda a: a / np.sqrt(2),
                     saddle_coord_ok=(3, 4),
                     note="octa->octa 전체. 봉우리 2개 + 중간 tetra 골"),
    "fcc_half": dict(lat="fcc", a=A_FCC, nimg=9, cut_f=0.55,
                     ini=(0.5, 0.0, 0.0), fin=(0.25, 0.25, 0.25),
                     d_ideal=lambda a: a * np.sqrt(3) / 4,
                     saddle_coord_ok=(3,),
                     note="octa->tetra 반쪽. 봉우리 1개라 CI-NEB 가 정확히 수렴"),
    "bcc": dict(lat="bcc", a=A_BCC, nimg=9, cut_f=0.65,
                ini=(0.5, 0.25, 0.0), fin=(0.5, 0.0, 0.25),
                d_ideal=lambda a: a / (2 * np.sqrt(2)),
                saddle_coord_ok=(3,),
                note="tetra->tetra. ★안장점 배위 3 이 정상 (fcc 는 4)"),
}


def run_one(key, calc, args):
    S = SYSTEMS[key]
    a = S["a"]
    cut = a * S["cut_f"]
    nimg = args.nimg or S["nimg"]

    print("=" * 70)
    print(f" [{key}]  {S['note']}")
    print(f"   격자 a={a:.4f}   이미지 {nimg}개   컷오프 {cut:.3f}")

    host = bulk("Fe", S["lat"], a=a, cubic=True).repeat(REP)
    host.calc = calc
    f0 = float(np.abs(np.linalg.norm(host.get_forces(), axis=1)).max())
    print(f"   host {len(host)}원자   fmax={f0:.2e}", end="")
    if f0 > 1e-2:
        print("   ★경고: 이 격자가 모델의 평형이 아니다")
    else:
        print("   (평형 확인)")

    # ── 끝점 ──────────────────────────────────────────────
    # ★두 끝점을 각각 순수 host 에서 독립 생성한다.
    #   (이완된 시작점을 복사해 H 만 옮기면 host 에 시작자리 왜곡이 남는다)
    ini, hi = add_h(host, S["ini"], a)
    ini.calc = calc
    t0 = time.time(); n_ini = relax(ini)
    fin, _ = add_h(host, S["fin"], a)
    fin.calc = calc
    n_fin = relax(fin)
    print(f"   끝점 이완  {n_ini}/{n_fin}스텝  {time.time()-t0:.0f}s")

    d_hop = float(np.linalg.norm(fin.positions[hi] - ini.positions[hi]))
    d_id = S["d_ideal"](a)
    E_ini = float(ini.get_potential_energy())
    E_fin = float(fin.get_potential_energy())
    dE_end = E_fin - E_ini

    for lab, at in (("시작", ini), ("끝점", fin)):
        n, fr, d8 = probe(at, hi, cut)
        print(f"   {lab} 배위={n}  frac={fr}  d8={d8}")
    print(f"   d_hop={d_hop:.4f}  (이상값 {d_id:.4f})   E_fin-E_ini={dE_end:+.4f} eV")

    bad = []
    if abs(d_hop - d_id) > 0.30:
        bad.append("d_hop 이탈")
    # ★반쪽 경로는 끝점이 서로 다른 자리이므로 대칭 검사를 하지 않는다
    if key != "fcc_half" and abs(dE_end) > 0.05:
        bad.append("끝점 비대칭")
    if bad:
        print(f"   ★중단: {', '.join(bad)}")
        return dict(system=key, status="endpoint_invalid", d_hop=d_hop,
                    dE_end=dE_end, barrier=None, converged=False)

    # ── NEB 2단계 ────────────────────────────────────────
    try:
        from ase.mep import NEB
    except ImportError:
        from ase.neb import NEB
    images = [ini] + [ini.copy() for _ in range(nimg - 2)] + [fin]
    for im in images:
        im.calc = calc

    t1 = time.time()
    neb1 = NEB(images, climb=False, method="improvedtangent",
               allow_shared_calculator=True)
    neb1.interpolate(method="idpp")
    print(f"   [1단계] climb=False, fmax={args.neb_fmax*3:.2f}")
    sys.stdout.flush()
    o1 = BFGS(neb1, logfile=None)
    o1.run(fmax=args.neb_fmax * 3, steps=args.neb_steps)
    n1 = o1.get_number_of_steps()

    neb2 = NEB(images, climb=True, method="improvedtangent",
               allow_shared_calculator=True)
    print(f"   [2단계] climb=True,  fmax={args.neb_fmax}")
    sys.stdout.flush()
    o2 = BFGS(neb2, logfile=None)
    o2.run(fmax=args.neb_fmax, steps=args.neb_steps)
    n2 = o2.get_number_of_steps()
    wall = time.time() - t1
    fmax_fin = float(np.max(np.linalg.norm(neb2.get_forces(), axis=1)))
    conv = bool(fmax_fin <= args.neb_fmax)

    # ── 결과 ──────────────────────────────────────────────
    E = np.array([im.get_potential_energy() for im in images])
    e_rel = E - E[0]
    isad = int(np.argmax(e_rel))
    bar = float(e_rel.max())

    print(f"\n   e_rel = {np.round(e_rel, 4)}")
    print("   이미지별 상세:")
    coords = []
    for k, im in enumerate(images):
        n, fr, d8 = probe(im, hi, cut)
        coords.append(n)
        mark = " ★안장점" if k == isad else ""
        print(f"     img{k}  E={e_rel[k]:+.4f}  배위={n}  frac={fr}  d8={d8}{mark}")

    nc = coords[isad]
    ok_c = nc in S["saddle_coord_ok"]
    print(f"\n   장벽 {bar:.4f} eV   안장점 image {isad}/{nimg-1}  배위 {nc}"
          f"  {'정상' if ok_c else '★이상'} (기대 {S['saddle_coord_ok']})")
    print(f"   {n1}+{n2}스텝  fmax={fmax_fin:.4f}  수렴={conv}  {wall:.0f}s")
    if key.startswith("fcc"):
        print(f"   참고: DFT(Hirata) {DFT_NEB_FCC:.2f} / CHGNet {CHGNET_NEB_FCC:.4f}")
    else:
        print(f"   참고: CHGNet bcc {CHGNET_NEB_BCC:.3f}")

    return dict(system=key, status="ok", a=a, natom=len(host), nimg=nimg,
                barrier=round(bar, 4), saddle_img=isad, saddle_coord=nc,
                saddle_coord_ok=ok_c, coords="|".join(map(str, coords)),
                e_rel="|".join(f"{v:.4f}" for v in e_rel),
                d_hop=round(d_hop, 4), dE_end=round(dE_end, 4),
                fmax=round(fmax_fin, 4), converged=conv,
                steps=f"{n1}+{n2}", wall_s=round(wall, 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", default="all",
                    choices=["all", "fcc_full", "fcc_half", "bcc"])
    ap.add_argument("--nimg", type=int, default=None, help="기본값 덮어쓰기")
    ap.add_argument("--neb-fmax", type=float, default=0.05)
    ap.add_argument("--neb-steps", type=int, default=200)
    ap.add_argument("--dtype", default="float64")
    ap.add_argument("--out", default="neb_omat.csv")
    args = ap.parse_args()

    print(f"[설정] MACE-omat-0  dtype={args.dtype}  "
          f"a_fcc={A_FCC}  a_bcc={A_BCC}")
    calc = load_calc(args.dtype)

    keys = ["fcc_half", "bcc", "fcc_full"] if args.system == "all" else [args.system]
    rows = []
    for k in keys:
        r = run_one(k, calc, args)
        r.update(model="mace-omat-0", dtype=args.dtype,
                 stamp=time.strftime("%Y-%m-%d %H:%M:%S"))
        rows.append(r)
        print()

    keys_all = sorted({k for r in rows for k in r})
    new = not os.path.exists(args.out)
    with open(args.out, "a", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=keys_all)
        if new:
            w.writeheader()
        w.writerows(rows)
    print(f"[저장] {args.out}")

    ok = [r for r in rows if r.get("barrier") is not None]
    if len(ok) >= 2:
        f = next((r for r in ok if r["system"] == "fcc_half"), None)
        b = next((r for r in ok if r["system"] == "bcc"), None)
        if f and b and b["barrier"] > 1e-6:
            print("=" * 70)
            print(f" fcc {f['barrier']:.4f} eV  /  bcc {b['barrier']:.4f} eV"
                  f"   =  {f['barrier']/b['barrier']:.1f}배")
            print(f" (CHGNet 대조군 {CHGNET_NEB_FCC:.4f} / {CHGNET_NEB_BCC:.3f}"
                  f" = {CHGNET_NEB_FCC/CHGNET_NEB_BCC:.1f}배)")
            print("=" * 70)


if __name__ == "__main__":
    main()
