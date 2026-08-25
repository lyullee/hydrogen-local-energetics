#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
 build_bulk.py — SESSION-0 공통 빌드 모듈 (확산갭 미시재현 보완)
--------------------------------------------------------------------------------
 역할: fcc/bcc periodic bulk 셀 + H 선호자리(octa/tetra) 삽입 + 단일치환.
       모든 SESSION(S1~S4)이 이 모듈을 import해서 동일 빌드함수 사용.

 ★ 컨트롤방 잠금 (회신 반영):
   - vacuum 없음, pbc=[1,1,1] (표면슬랩 문제 원천제거)
   - fcc octa ↔ bcc tetra: 셀정의·E_H정의·BFGS기준 완전 동일
     "격자구조만 다르고 나머지 동일" → 확산갭=격자효과 통제
   - E_H = E(셀+H) − E(셀) − ½H2  (양 격자 동일 정의)
   - bcc=tetra 단일 확정. tetra 안정성 sanity 포함.

 ★ 정합성 잠금 (절대 고정, 변경 시 컨트롤방 사전보고):
   T=240K / timestep=0.5fs / friction=0.01
   EQUIL=10k / DIFF=100k / RECORD=50 / CHGNet v0.3.0

 격자상수:
   fcc a=3.60 (기존 octa census/v4 정합)
   bcc a=2.87 (순Fe bcc 표준; 컨트롤방 확정 시 조정)

 사용:
   from build_bulk import build_bulk_fcc, build_bulk_bcc, \
        insert_h_octa_fcc, insert_h_tetra_bcc, single_substitution
   atoms = build_bulk_fcc(rep=(4,4,4))            # 256원자
   atoms_h, h_idx = insert_h_octa_fcc(atoms)      # octa 중심 H

 sanity 단독 실행:
   python build_bulk.py --sanity     # 기하만 (CHGNet 불요)
================================================================================
"""
import numpy as np
from ase import Atom
from ase.build import bulk

# ============ 잠금 파라미터 (정합성) ============
# 격자상수: S0-0 EOS 평형값 (동일 CHGNet 0.3.0 모델, 평형 가둠 확정)
#   fcc a=3.4844 (EOS 평형 [ok], B=117.6 GPa; 첫 11점 3.528은 범위치우침 오차→정정)
#   bcc a=2.8487 (EOS 평형 [ok], B=91.2 GPa)
#   E0/atom: bcc(-8.3566) < fcc(-8.3504) → bcc 바닥상태 정상 (격자정정 후도 유지)
LATTICE_A_FCC = 3.3982      # ★MACE-omat-0 EOS 평형 (v3 §3-1)
LATTICE_A_BCC = 2.8464      # ★MACE-omat-0 EOS 평형 (v3 §3-1)
H2_REF_HALF   = -3.20752     # ★MACE-omat-0 (v3 §3-1)
FMAX_H        = 0.05         # BFGS 수렴 (octa census 정합)
BFGS_STEPS    = 300          # 충분히 크게 (안착 보장)
NN_CUTOFF     = 3.0          # 6/4배위 판정용

# MD 잠금 (S1~S3에서 import)
T_TARGET        = 298        # ★기본 298. --temp 로 400/500 지정 (v3 §3-3)
TIMESTEP_FS     = 0.5
FRICTION        = 0.01
EQUIL_STEPS     = 10_000
DIFF_STEPS      = 100_000
RECORD_INTERVAL = 50

ELEMENTS = ["Fe", "Cr", "Ni", "Mo"]


# ============================================================
# 셀 빌드 (vacuum 없음, pbc 3D)
# ============================================================
def build_bulk_fcc(a=LATTICE_A_FCC, rep=(4, 4, 4)):
    """fcc Fe periodic bulk. cubic=True conventional cell × rep.
    rep=(4,4,4) → 4*4*4*4 = 256원자 (fcc conventional=4원자)."""
    atoms = bulk("Fe", "fcc", a=a, cubic=True).repeat(rep)
    atoms.pbc = [True, True, True]   # ★ vacuum 없음
    return atoms


def build_bulk_bcc(a=LATTICE_A_BCC, rep=(4, 4, 4)):
    """bcc Fe periodic bulk. cubic=True conventional cell × rep.
    rep=(4,4,4) → 2*4*4*4 = 128원자 (bcc conventional=2원자)."""
    atoms = bulk("Fe", "bcc", a=a, cubic=True).repeat(rep)
    atoms.pbc = [True, True, True]   # ★ vacuum 없음
    return atoms


# ============================================================
# H 자리 삽입 — fcc octahedral
# ============================================================
def _octa_site_fcc(atoms, a=LATTICE_A_FCC):
    """fcc octahedral 자리를 host 좌표로부터 직접 구성.
    fcc octa = body center (1/2,1/2,1/2)*a 및 edge midpoint (1/2,0,0)*a 류.
    셀 중앙 근처에서 '6개 host가 정확히 a/√2 거리'인 자리를 데카르트로 반환.
    방법: 셀 중앙에 가장 가까운 host를 잡고, 그 host에서 +a/2 z방향으로
          이동하면 octa (fcc에서 atom 위 a/2 = octa 자리)."""
    pos = atoms.get_positions()
    cell = atoms.get_cell()
    center = np.diag(cell) / 2.0
    # 셀 중앙에 가장 가까운 host
    d = np.linalg.norm(pos - center, axis=1)
    i0 = int(np.argmin(d))
    # fcc: host에서 [a/2, 0, 0] 떨어진 곳이 octahedral 자리 (edge midpoint octa)
    site = pos[i0] + np.array([a / 2.0, 0.0, 0.0])
    return site


def insert_h_octa_fcc(atoms, a=LATTICE_A_FCC, verify=True):
    """fcc octa 중심에 H 삽입. (atoms_h, h_idx) 반환.
    verify=True면 6배위 확인."""
    h_pos = _octa_site_fcc(atoms, a)
    atoms_h = atoms.copy()
    atoms_h.append(Atom("H", position=h_pos))
    h_idx = len(atoms_h) - 1
    if verify:
        n_coord = _count_coordination(atoms_h, h_idx, cutoff=a * 0.55)
        # fcc octa: 최근접 host 6개가 a/2 = 1.8Å 거리
        if n_coord != 6:
            print(f"   [경고] fcc octa 배위수={n_coord} (기대 6). "
                  f"자리 정의 재확인 필요.")
    return atoms_h, h_idx


# ============================================================
# H 자리 삽입 — bcc tetrahedral (컨트롤방: tetra 단일 확정)
# ============================================================
def _tetra_site_bcc(atoms, a=LATTICE_A_BCC):
    """bcc tetrahedral 자리를 host 좌표로부터 직접 구성.
    bcc tetra = conventional 분율 (1/2, 1/4, 0) 류, host와 거리 √5/4·a≈0.559a.
    셀 중앙 근처 corner host를 잡고 결정학적 offset (a/2, a/4, 0) 적용.
    bcc tetra는 4개 host로 둘러싸임."""
    pos = atoms.get_positions()
    cell = atoms.get_cell()
    center = np.diag(cell) / 2.0
    # 셀 중앙에 가장 가까운 host (corner 또는 body-center 어느쪽이든)
    d = np.linalg.norm(pos - center, axis=1)
    i0 = int(np.argmin(d))
    # bcc tetra: host에서 결정학적 offset (a/2, a/4, 0)
    #   이 위치는 face 위 (1/2,1/4) 자리로 4개 host 등거리 √5/4·a
    site = pos[i0] + np.array([a / 2.0, a / 4.0, 0.0])
    return site


def insert_h_tetra_bcc(atoms, a=LATTICE_A_BCC, verify=True):
    """bcc tetra 자리에 H 삽입. (atoms_h, h_idx) 반환.
    verify=True면 4배위 확인."""
    h_pos = _tetra_site_bcc(atoms, a)
    atoms_h = atoms.copy()
    atoms_h.append(Atom("H", position=h_pos))
    h_idx = len(atoms_h) - 1
    if verify:
        # bcc tetra: 최근접 host 4개가 √5/4·a ≈ 0.559a 거리
        n_coord = _count_coordination(atoms_h, h_idx, cutoff=a * 0.65)
        if n_coord != 4:
            print(f"   [경고] bcc tetra 배위수={n_coord} (기대 4). "
                  f"자리 정의 재확인 필요.")
    return atoms_h, h_idx


# ============================================================
# 단일치환 (순Fe + Cr/Ni/Mo 한 자리 치환)
# ============================================================
def single_substitution(atoms, element, h_neighbor_idx=None, seed=0):
    """H 최근접 host 중 하나를 element로 치환.
    h_neighbor_idx 지정 시 그 자리, 아니면 H 최근접 host 치환.
    순Fe 비교용으로 element=None이면 그대로 반환."""
    if element is None or element == "Fe":
        return atoms.copy()
    atoms_sub = atoms.copy()
    if h_neighbor_idx is not None:
        atoms_sub[h_neighbor_idx].symbol = element
    return atoms_sub


# ============================================================
# 보조: 배위수/거리/repeat 추정
# ============================================================
def _count_coordination(atoms, center_idx, cutoff):
    """center_idx 원자의 cutoff 내 host(비-H) 이웃 수. MIC 적용."""
    pos = atoms.get_positions()
    cell = atoms.get_cell()
    center = pos[center_idx]
    syms = atoms.get_chemical_symbols()
    count = 0
    for i in range(len(atoms)):
        if i == center_idx or syms[i] == "H":
            continue
        d = _mic_dist(pos[i] - center, cell)
        if d < cutoff:
            count += 1
    return count


def _mic_dist(dv, cell):
    """최소이미지 거리 (3D pbc)."""
    inv = np.linalg.inv(cell.array if hasattr(cell, "array") else np.array(cell))
    f = dv @ inv
    f -= np.round(f)
    return np.linalg.norm(f @ (cell.array if hasattr(cell, "array") else np.array(cell)))


def _rep_from_cell(atoms, a):
    """셀 크기에서 repeat 횟수 역산."""
    L = np.diag(atoms.get_cell())
    return tuple(int(round(x / a)) for x in L)


def nearest_host_to_h(atoms, h_idx):
    """H 최근접 host 인덱스와 거리."""
    pos = atoms.get_positions()
    cell = atoms.get_cell()
    syms = atoms.get_chemical_symbols()
    h = pos[h_idx]
    best_i, best_d = None, 1e9
    for i in range(len(atoms)):
        if i == h_idx or syms[i] == "H":
            continue
        d = _mic_dist(pos[i] - h, cell)
        if d < best_d:
            best_d, best_i = d, i
    return best_i, best_d


# ============================================================
# E_H 계산 정의 (양 격자 동일 — 컨트롤방 잠금)
# ============================================================
def compute_E_H(E_cell_plus_H, E_cell, h2_ref_half=H2_REF_HALF):
    """E_H = E(셀+H) − E(셀) − ½H2.  fcc/bcc 완전 동일 정의."""
    return E_cell_plus_H - E_cell - h2_ref_half


# ============================================================
# SANITY (기하만 — CHGNet 불요)
# ============================================================
def sanity_geometry():
    """CHGNet 없이 기하 검증: 셀 원자수, pbc, octa/tetra 배위수."""
    print("=" * 64)
    print(" [S0 SANITY — 기하만, CHGNet 불요]")
    print("=" * 64)

    # fcc
    fcc = build_bulk_fcc(rep=(4, 4, 4))
    print(f"\n[fcc] 원자수={len(fcc)} (기대 256), pbc={list(fcc.pbc)}")
    print(f"      셀 대각={np.diag(fcc.get_cell())}")
    fcc_h, hi = insert_h_octa_fcc(fcc, verify=False)
    # fcc octa-host 최근접 거리 = a/2 = 1.8Å. 6개가 그 거리. cutoff a*0.55
    n6 = _count_coordination(fcc_h, hi, cutoff=LATTICE_A_FCC * 0.55)
    ni, di = nearest_host_to_h(fcc_h, hi)
    print(f"      octa H 배위수(cutoff {LATTICE_A_FCC*0.55:.2f}Å)={n6} (기대 6)")
    print(f"      H 최근접 host 거리={di:.3f}Å (fcc octa 기대 ≈{LATTICE_A_FCC/2:.3f})")

    # bcc
    bcc = build_bulk_bcc(rep=(4, 4, 4))
    print(f"\n[bcc] 원자수={len(bcc)} (기대 128), pbc={list(bcc.pbc)}")
    print(f"      셀 대각={np.diag(bcc.get_cell())}")
    bcc_h, hi2 = insert_h_tetra_bcc(bcc, verify=False)
    # bcc tetra-host 거리 = √5/4·a ≈ 0.559a ≈ 1.60Å. 4개. cutoff a*0.65
    n4 = _count_coordination(bcc_h, hi2, cutoff=LATTICE_A_BCC * 0.65)
    ni2, di2 = nearest_host_to_h(bcc_h, hi2)
    print(f"      tetra H 배위수(cutoff {LATTICE_A_BCC*0.65:.2f}Å)={n4} (기대 4)")
    print(f"      H 최근접 host 거리={di2:.3f}Å "
          f"(bcc tetra 기대 ≈{LATTICE_A_BCC*np.sqrt(5)/4:.3f})")

    print("\n" + "=" * 64)
    print(" 판정:")
    print(f"   fcc octa 배위 {'✓' if n6==6 else '✗ ('+str(n6)+')'}")
    print(f"   bcc tetra 배위 {'✓' if n4==4 else '✗ ('+str(n4)+')'}")
    print("   ※ vacuum_frac=0 검증은 실제 CHGNet MD에서 (실행방 PC)")
    print("   ※ 이 sanity는 자리정의·pbc·배위수 기하검증만")
    print("=" * 64)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--sanity", action="store_true", help="기하 검증만 (CHGNet 불요)")
    args = p.parse_args()
    if args.sanity:
        sanity_geometry()
    else:
        print("사용: python build_bulk.py --sanity")