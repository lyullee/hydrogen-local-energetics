#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
 S1_S3_diffusion.py — bulk H 확산 러너 (S1 fcc / S2 bcc / S3 316l 공용)
--------------------------------------------------------------------------------
 역할: S0_gate.py 에서 검증된 run_diffusion 엔진을 DIFF=100k 로 호출.
       게이트(10k)와 동일 엔진 → 정합 자동 보장. 격자/조성/seed만 인자로 분기.

 ★ 세션 매핑 (HANDOFF seed 영역):
   S1 fcc 순Fe   : --lattice fcc  --comp pureFe  --seeds 200000-200007
   S2 bcc 순Fe   : --lattice bcc  --comp pureFe  --seeds 210000-210007
   S3 fcc 316L   : --lattice fcc  --comp 316l    --seeds 220000-220003
   ※ seed 영역 분리로 PC 다대 병렬 안전 (출력 append, Material 컬럼 구분)

 ★ 게이트 의존:
   - S2(bcc)는 S0-3(tetra안정 PASS)+EOS확정으로 게이트 통과 상태 → 선행 가능.
   - S1/S3(fcc)는 S0-2(fcc게이트) PASS 후 착수 권장.

 ★ 정합성 잠금 (build_bulk 에서 import, 절대 고정):
   T=240K / 0.5fs / friction0.01 / EQUIL10k / DIFF100k / RECORD50 / CHGNet0.3.0모델
   격자: fcc a=3.4844 / bcc a=2.8487 (S0-0 평형 확정값)

 ★ S1 fcc 해석 주의 (총괄방):
   fcc octa trap 깊으면 H 갇혀 MSD~0, D 음수/노이즈 = 정상(주장 증거).
   판정은 D 부호 아님 → S5에서 MSD_fcc << MSD_bcc 방향으로.
   이 러너는 D를 '기록만', 통과/실패 판정 안 함.

 ★ 기록 원칙: 전량 logs/. 궤적 전점 npz + 요약 csv append + 메타.
   향후 분석(D 재계산, MSD 윈도우, 체류분석) 위해 raw 최대보존.

 출력 (logs/):
   logs/diff_bulk_DB.csv              — seed별 요약 (append)
   logs/ckpt_bulk/{material}_seed{N}.npz  — 궤적 전점
   logs/diff_bulk_meta_{material}.json    — 실행 메타 (마지막 실행)

 사용:
   # S2 bcc 순Fe, seed 1개 시범
   python S1_S3_diffusion.py --lattice bcc --comp pureFe --seeds 210000
   # S2 bcc 순Fe, seed 범위 (8개)
   python S1_S3_diffusion.py --lattice bcc --comp pureFe --seeds 210000-210007
   # S1 fcc 순Fe
   python S1_S3_diffusion.py --lattice fcc --comp pureFe --seeds 200000-200007
   # S3 fcc 316L
   python S1_S3_diffusion.py --lattice fcc --comp 316l --seeds 220000-220003

 ★ 결과 보고: logs/diff_bulk_DB.csv 던지면 진행/MSD 확인.
================================================================================
"""
import os, sys, csv, json, time, datetime, argparse, multiprocessing, warnings

_NT = max(1, int(multiprocessing.cpu_count() * 0.8))
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
           "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_k] = str(_NT)
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
warnings.filterwarnings("ignore", message=".*isolated atom.*")
warnings.filterwarnings("ignore", message=".*fixcm.*")

import numpy as np

from build_bulk_omat import (
    build_bulk_fcc, build_bulk_bcc,
    insert_h_octa_fcc, insert_h_tetra_bcc,
    nearest_host_to_h, _count_coordination, _mic_dist,
    LATTICE_A_FCC, LATTICE_A_BCC,
    T_TARGET, TIMESTEP_FS, FRICTION, EQUIL_STEPS, DIFF_STEPS, RECORD_INTERVAL,
    FMAX_H, BFGS_STEPS,
)
# ★s0_gate import 제거.
#   run_diffusion 은 이 파일에서 한 번도 호출되지 않는다(run_diffusion_resumable 사용).
#   그런데 s0_gate 가 구 build_bulk(a=3.4844, T=240)를 import 하므로
#   구 상수 모듈이 딸려 들어온다. 죽은 의존이라 끊는다.

LOG_DIR = "logs_omat"   # ★대조군 logs/ 보호
CKPT_DIR = os.path.join(LOG_DIR, "ckpt_bulk")
RESUME_DIR = os.path.join(LOG_DIR, "resume")     # MD 중간 스냅샷 (이어가기)
RESUME_EVERY = 10_000                            # N스텝마다 스냅샷 저장


# ============================================================
# ★ 체크포인트 재개 가능 확산 (run_diffusion 로직 복제 + 중간저장/복원)
#   - 엔진(run_diffusion)은 게이트 정합 위해 원본 유지. 이건 본계산 전용.
#   - MD 로직(Langevin/기록/MSD/D)은 run_diffusion과 동일하게 유지.
#   - 차이: RESUME_EVERY 마다 위치+속도+누적궤적 저장. 재실행시 거기서 재개.
#   - resume 파일 없으면 처음부터(= run_diffusion 과 동일 동작).
# ============================================================
def run_diffusion_resumable(atoms_h, h_idx, calc, diff_steps, resume_path,
                            equil_steps=EQUIL_STEPS, record_interval=RECORD_INTERVAL,
                            cage_center=None, cage_cutoff=2.0, label=""):
    """run_diffusion 과 동일 MD, 단 resume_path 에 중간 스냅샷 저장/복원.
    중간에 죽어도 resume_path 있으면 거기서 이어감."""
    from ase.md.langevin import Langevin
    from ase.md.velocitydistribution import MaxwellBoltzmannDistribution
    from ase import units

    atoms_h.pbc = [True, True, True]
    atoms_h.calc = calc
    cell = np.array(atoms_h.get_cell())
    if cage_center is None:
        cage_center = atoms_h.get_positions()[h_idx].copy()
    cage_center = np.array(cage_center)

    # ── 재개 상태 로드 (있으면) ──
    resume = None
    if os.path.exists(resume_path):
        try:
            resume = dict(np.load(resume_path, allow_pickle=True))
            print(f"   [재개] {resume_path} 발견 → "
                  f"phase={resume['phase']}, done_steps={int(resume['done_steps'])}")
        except Exception as ex:
            print(f"   [재개경고] resume 로드 실패({ex}). 처음부터.")
            resume = None

    # ── 평형화 (재개 시 건너뜀) ──
    equil_h_traj = list(resume["equil_h_traj"]) if (resume is not None and "equil_h_traj" in resume) else []
    if resume is None or str(resume["phase"]) == "equil":
        MaxwellBoltzmannDistribution(atoms_h, temperature_K=T_TARGET)
        init_velocities = atoms_h.get_velocities().copy()   # 초기속도 보존(재현용)
        dyn = Langevin(atoms_h, timestep=TIMESTEP_FS * units.fs,
                       temperature_K=T_TARGET, friction=FRICTION)
        eq_done = int(resume["done_steps"]) if resume is not None else 0
        if resume is not None:
            atoms_h.set_positions(resume["positions"])
            atoms_h.set_velocities(resume["velocities"])
            init_velocities = resume.get("init_velocities", init_velocities)
        t_eq = time.time()
        print(f"   [{label} 평형화] {equil_steps} 스텝 (시작 {eq_done})")
        remain = equil_steps - eq_done
        blk = max(1, RESUME_EVERY)
        while remain > 0:
            step = min(blk, remain)
            # 평형화도 record_interval 마다 H궤적 기록 (평형도달 확인용)
            sub = 0
            while sub < step:
                s2 = min(record_interval, step - sub)
                dyn.run(s2)
                sub += s2
                equil_h_traj.append(atoms_h.positions[h_idx].copy())
            eq_done += step
            remain -= step
            _save_resume(resume_path, "equil", eq_done, atoms_h,
                         h_traj=None, cage_center=cage_center,
                         equil_h_traj=equil_h_traj, init_velocities=init_velocities)
        print(f"      평형화 완료 {time.time()-t_eq:.0f}s, H_z={atoms_h.positions[h_idx,2]:.2f}")
        h0 = atoms_h.positions[h_idx].copy()
        h_traj = [h0.copy()]
        # 확산 시계열 수집 버퍼 (신규)
        temp_series = []; epot_series = []; msd_series = []
        host_elem_series = []; host_dist_series = []; wallclock_series = []
        snap_steps = []; snap_positions = []   # 주기 전체구조 스냅샷
        diff_done = 0
    else:
        MaxwellBoltzmannDistribution(atoms_h, temperature_K=T_TARGET)
        dyn = Langevin(atoms_h, timestep=TIMESTEP_FS * units.fs,
                       temperature_K=T_TARGET, friction=FRICTION)
        atoms_h.set_positions(resume["positions"])
        atoms_h.set_velocities(resume["velocities"])
        init_velocities = resume.get("init_velocities", None)
        h_traj = [np.array(x) for x in resume["h_traj"]]
        temp_series = list(resume.get("temp_series", []))
        epot_series = list(resume.get("epot_series", []))
        msd_series = list(resume.get("msd_series", []))
        host_elem_series = list(resume.get("host_elem_series", []))
        host_dist_series = list(resume.get("host_dist_series", []))
        wallclock_series = list(resume.get("wallclock_series", []))
        snap_steps = list(resume.get("snap_steps", []))
        snap_positions = list(resume.get("snap_positions", []))
        diff_done = int(resume["done_steps"])
        print(f"   [{label} 확산재개] {diff_steps} 중 {diff_done} 완료됨")

    # ── 확산 MD (재개 지점부터) ──
    syms_all = atoms_h.get_chemical_symbols()
    h_start = h_traj[0]
    t_md = time.time()
    print(f"   [{label} 확산 MD] {diff_steps} 스텝 (시작 {diff_done})")
    remain = diff_steps - diff_done
    blk = RESUME_EVERY
    while remain > 0:
        step = min(blk, remain)
        sub = 0
        while sub < step:
            s2 = min(record_interval, step - sub)
            dyn.run(s2)
            sub += s2
            hp = atoms_h.positions[h_idx].copy()
            h_traj.append(hp)
            # ── 시계열 수집 (record_interval 마다) ──
            temp_series.append(float(atoms_h.get_temperature()))
            try:
                epot_series.append(float(atoms_h.get_potential_energy()))
            except Exception:
                epot_series.append(np.nan)
            # MSD (시작점 대비, MIC)
            dv = hp - h_start
            fv = dv @ np.linalg.inv(cell); dv = (fv - np.round(fv)) @ cell
            msd_series.append(float(np.sum(dv**2)))
            # H 최근접 host 원소/거리
            ni_, nd_ = nearest_host_to_h(atoms_h, h_idx)
            host_elem_series.append(syms_all[ni_])
            host_dist_series.append(float(nd_))
            wallclock_series.append(time.time() - t_md)
        diff_done += step
        remain -= step
        # 주기 전체구조 스냅샷 (10k 마다, host 변형 분석용 — 용량 절충)
        snap_steps.append(diff_done)
        snap_positions.append(atoms_h.get_positions().copy())
        _save_resume(resume_path, "diff", diff_done, atoms_h,
                     h_traj=h_traj, cage_center=cage_center,
                     equil_h_traj=equil_h_traj, init_velocities=init_velocities,
                     temp_series=temp_series, epot_series=epot_series,
                     msd_series=msd_series, host_elem_series=host_elem_series,
                     host_dist_series=host_dist_series, wallclock_series=wallclock_series,
                     snap_steps=snap_steps, snap_positions=snap_positions)
        pct = 100 * diff_done / diff_steps
        Tmean = np.mean(temp_series[-len(range(step//record_interval)) or -1:]) if temp_series else 0
        print(f"      MD {pct:5.1f}% H_z={atoms_h.positions[h_idx,2]:.2f} "
              f"T={temp_series[-1]:.0f}K | {time.time()-t_md:.0f}s (저장됨)")

    # ── MSD/D (run_diffusion 과 동일) ──
    ha = np.array(h_traj)
    disp = ha - ha[0]
    inv = np.linalg.inv(cell)
    f = disp @ inv
    disp = (f - np.round(f)) @ cell
    msd = float(np.mean(np.sum(disp**2, axis=1)))
    t_steps = np.arange(len(ha)) * record_interval * TIMESTEP_FS * 1e-15
    D = None
    if len(ha) > 10:
        msd_t = np.sum(disp**2, axis=1)
        half = len(msd_t) // 2
        if half > 3:
            slope, _ = np.polyfit(t_steps[half:], msd_t[half:], 1)
            D = slope / 6.0 * 1e-20

    # cage_frac 재계산 (전체 궤적)
    dvs = ha - cage_center
    fcg = dvs @ inv
    dmic = np.linalg.norm((fcg - np.round(fcg)) @ cell, axis=1)
    cage_frac = float(np.mean(dmic < cage_cutoff))
    total_disp = float(np.linalg.norm(disp[-1]))

    return {
        "msd_Ang2": msd, "D_m2s": D, "cage_frac": cage_frac,
        "total_disp_Ang": total_disp, "n_recorded": len(ha),
        "h_traj": ha, "h_z_series": ha[:, 2].copy(),
        "cage_center": cage_center,
        "final_positions": atoms_h.get_positions().copy(),
        "cell": cell, "symbols": np.array(atoms_h.get_chemical_symbols()),
        # ── 신규 시계열 (분석/검증용 raw 보존) ──
        "temp_series": np.array(temp_series),
        "epot_series": np.array(epot_series),
        "msd_series": np.array(msd_series),
        "host_elem_series": np.array(host_elem_series),
        "host_dist_series": np.array(host_dist_series),
        "wallclock_series": np.array(wallclock_series),
        "equil_h_traj": np.array(equil_h_traj) if len(equil_h_traj) else np.zeros((0, 3)),
        "init_velocities": (np.array(init_velocities) if init_velocities is not None else np.zeros((0, 3))),
        "snap_steps": np.array(snap_steps),
        "snap_positions": np.array(snap_positions) if len(snap_positions) else np.zeros((0, len(syms_all), 3)),
    }


def _save_resume(path, phase, done_steps, atoms, h_traj, cage_center, **extra):
    """MD 중간 스냅샷 원자적 저장 (임시→rename, 쓰다 죽어도 안전).
    extra: 시계열들(temp/epot/msd/host/snap 등)도 함께 저장 → 재개시 누적복원.
    path 는 .npz 로 끝남. np.savez 가 .npz 자동붙이므로 base 로 다룸."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    base = path[:-4] if path.endswith(".npz") else path   # .npz 제거한 base
    tmp_base = base + "_tmp"
    data = dict(phase=phase, done_steps=done_steps,
                positions=atoms.get_positions(), velocities=atoms.get_velocities(),
                cage_center=cage_center)
    data["h_traj"] = np.array(h_traj) if h_traj is not None else np.zeros((0, 3))
    for k, v in extra.items():
        if v is None:
            continue
        data[k] = np.array(v, dtype=object) if k == "host_elem_series" else np.array(v)
    np.savez(tmp_base, **data)                # → tmp_base.npz 생성
    os.replace(tmp_base + ".npz", path)       # 원자적 교체

# 316L 조성 (HANDOFF: 216원자 슬랩 기준 → 256원자 bulk 비율 환산)
#   sus_316l: Cr37 Ni26 Mo2 / 216  → 비율 Cr0.171 Ni0.120 Mo0.0093
COMP_316L = {"Cr": 0.171, "Ni": 0.120, "Mo": 0.0093}


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--lattice", choices=["fcc", "bcc"], required=True)
    p.add_argument("--comp", choices=["pureFe", "316l"], default="pureFe")
    p.add_argument("--seeds", required=True,
                   help="seed 또는 범위. 예: 210000 또는 210000-210007")
    p.add_argument("--diff_steps", type=int, default=DIFF_STEPS)
    p.add_argument("--rep", type=int, default=4, help="셀 반복 (기본 4 → fcc256/bcc128)")
    p.add_argument("--temp", type=float, default=298.0,
                   help="목표 온도 K. 298 / 400 / 500 (v3 §3-3)")
    p.add_argument("--dtype", default="float32",
                   help="MD 는 float32 (결정방 승인). 구조 최적화는 float64")
    p.add_argument("--device", default=None)
    return p.parse_args()


def parse_seeds(s):
    if "-" in s:
        lo, hi = s.split("-")
        return list(range(int(lo), int(hi) + 1))
    return [int(s)]


def material_name(lattice, comp):
    """★온도 태그 필수. 없으면 298/400/500 K 산출물이 서로 덮어쓴다.
    (v3 함정 [2]: 240K/298K 가 seed 번호를 공유해 구분 불가했던 사고)"""
    base = f"{lattice}_{'pureFe' if comp=='pureFe' else '316l'}"
    return f"{base}_T{int(round(T_TARGET))}"


def apply_composition(atoms, comp, seed):
    """순Fe면 그대로. 316l이면 비율대로 host를 Cr/Ni/Mo 무작위 치환.
    seed 고정으로 재현성 보장. H는 아직 없음(host만)."""
    if comp == "pureFe":
        return atoms.copy()
    rng = np.random.default_rng(seed)
    at = atoms.copy()
    n = len(at)
    idx = np.arange(n)
    rng.shuffle(idx)
    n_cr = int(round(COMP_316L["Cr"] * n))
    n_ni = int(round(COMP_316L["Ni"] * n))
    n_mo = int(round(COMP_316L["Mo"] * n))
    pos = 0
    for el, cnt in (("Cr", n_cr), ("Ni", n_ni), ("Mo", n_mo)):
        for j in idx[pos:pos + cnt]:
            at[int(j)].symbol = el
        pos += cnt
    return at


def build_system(lattice, comp, seed, rep):
    """격자+조성 host 빌드 → H 자리 삽입. (atoms_h, h_idx, info)."""
    if lattice == "fcc":
        host = build_bulk_fcc(rep=(rep, rep, rep))
        host = apply_composition(host, comp, seed)
        atoms_h, h_idx = insert_h_octa_fcc(host, verify=False)
        a = LATTICE_A_FCC
        site = "octa"
    else:
        host = build_bulk_bcc(rep=(rep, rep, rep))
        host = apply_composition(host, comp, seed)
        atoms_h, h_idx = insert_h_tetra_bcc(host, verify=False)
        a = LATTICE_A_BCC
        site = "tetra"
    # 조성 카운트 기록
    syms = atoms_h.get_chemical_symbols()
    comp_count = {el: syms.count(el) for el in ("Fe", "Cr", "Ni", "Mo")}
    return atoms_h, h_idx, {"a": a, "site": site, "comp_count": comp_count,
                            "natom": len(atoms_h)}


def run_one_seed(lattice, comp, seed, calc, diff_steps, rep):
    from ase.optimize import BFGS
    material = material_name(lattice, comp)
    print("\n" + "=" * 70)
    print(f" [{material}] seed={seed}  diff_steps={diff_steps}")
    print("=" * 70)

    atoms_h, h_idx, info = build_system(lattice, comp, seed, rep)
    print(f"   격자 a={info['a']}  site={info['site']}  natom={info['natom']}  "
          f"comp={info['comp_count']}")

    # BFGS 이완 (H 안착) — 시작자리 기록
    site_center0 = atoms_h.get_positions()[h_idx].copy()
    atoms_h.calc = calc
    BFGS(atoms_h, logfile=None).run(fmax=FMAX_H, steps=BFGS_STEPS)
    h_after_bfgs = atoms_h.get_positions()[h_idx].copy()
    bfgs_shift = float(_mic_dist(h_after_bfgs - site_center0, atoms_h.get_cell()))
    ni, nn_d = nearest_host_to_h(atoms_h, h_idx)
    print(f"   BFGS: H이동={bfgs_shift:.3f}Å, 최근접host={nn_d:.3f}Å({atoms_h.get_chemical_symbols()[ni]})")

    # ★ 재개 가능 엔진 호출 (resume 파일로 중간복원, MD로직은 게이트와 동일)
    resume_path = os.path.join(RESUME_DIR, f"{material}_seed{seed}_resume.npz")
    t0 = time.time()
    r = run_diffusion_resumable(atoms_h, h_idx, calc, diff_steps, resume_path,
                                equil_steps=EQUIL_STEPS, record_interval=RECORD_INTERVAL,
                                cage_center=h_after_bfgs, cage_cutoff=2.0,
                                label=f"{material}_s{seed}")
    elapsed = time.time() - t0
    # 완료 → resume 파일 삭제 (최종 ckpt만 남김)
    if os.path.exists(resume_path):
        try:
            os.remove(resume_path)
        except Exception:
            pass

    # bulk라 vacuum 원리상 0 — H z 셀내부 확인값
    z = r["h_z_series"]; Lz = r["cell"][2, 2]
    z_in_cell = bool(np.all((z > -2) & (z < Lz + 2)))
    vacuum_frac = 0.0 if z_in_cell else float(np.mean((z < -2) | (z > Lz + 2)))

    print(f"   결과: MSD={r['msd_Ang2']:.3f}Å²  D={r['D_m2s']}  "
          f"cage_frac={r['cage_frac']:.2f}  vacuum_frac={vacuum_frac:.3f}")
    print(f"   소요 {elapsed:.0f}s")

    # ── 궤적 전점 저장 (raw 최대보존) ──
    os.makedirs(CKPT_DIR, exist_ok=True)
    ckpt = os.path.join(CKPT_DIR, f"{material}_seed{seed}.npz")
    np.savez(ckpt,
             material=material, lattice=lattice, comp=comp, seed=seed,
             a=info["a"], site=info["site"], natom=info["natom"],
             comp_count=json.dumps(info["comp_count"]),
             h_traj=r["h_traj"], h_z_series=r["h_z_series"],
             cage_center=r["cage_center"], final_positions=r["final_positions"],
             cell=r["cell"], symbols=r["symbols"],
             site_center0=site_center0, h_after_bfgs=h_after_bfgs,
             bfgs_shift=bfgs_shift, nn_dist=nn_d,
             msd_Ang2=r["msd_Ang2"], D_m2s=(r["D_m2s"] if r["D_m2s"] is not None else np.nan),
             cage_frac=r["cage_frac"], total_disp_Ang=r["total_disp_Ang"],
             vacuum_frac=vacuum_frac, diff_steps=diff_steps,
             n_recorded=r["n_recorded"], elapsed_s=elapsed,
             # ── 시계열 전량 (검증/분석/재현용) ──
             temp_series=r["temp_series"],            # T(t) — 폭주감지
             epot_series=r["epot_series"],            # E_pot(t) — 발산감지
             msd_series=r["msd_series"],              # MSD(t) — diffusive구간 확인 (S5핵심)
             host_elem_series=r["host_elem_series"],  # H 최근접 host 원소(t) — trap분석
             host_dist_series=r["host_dist_series"],  # H-host 거리(t)
             wallclock_series=r["wallclock_series"],  # 벽시계(t) — 성능기록
             equil_h_traj=r["equil_h_traj"],          # 평형화 H궤적 — 평형도달확인
             init_velocities=r["init_velocities"],    # 초기속도 — 재현용
             snap_steps=r["snap_steps"],              # 전체구조 스냅샷 스텝
             snap_positions=r["snap_positions"],      # 전체구조 스냅샷(10k마다) — host변형
             record_interval=RECORD_INTERVAL, equil_steps=EQUIL_STEPS,
             timestep_fs=TIMESTEP_FS, friction=FRICTION, T_target=T_TARGET)

    # 요약 통계 (CSV 빠른확인용 — raw는 npz에)
    T_mean = float(np.mean(r["temp_series"])) if len(r["temp_series"]) else np.nan
    T_std = float(np.std(r["temp_series"])) if len(r["temp_series"]) else np.nan
    E_mean = float(np.nanmean(r["epot_series"])) if len(r["epot_series"]) else np.nan
    # host 체류 비율 (어느 원소 근처 가장 오래)
    host_frac = {}
    if len(r["host_elem_series"]):
        vals, cnts = np.unique(r["host_elem_series"], return_counts=True)
        host_frac = {str(v): int(c) for v, c in zip(vals, cnts)}

    row = {
        "Timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "Lattice": lattice, "Material": material, "Comp": comp, "Seed": seed,
        "H_site": info["site"], "Steps": diff_steps,
        "MSD_Ang2": round(r["msd_Ang2"], 5),
        "D_m2s": (r["D_m2s"] if r["D_m2s"] is not None else ""),
        "Vacuum_frac": round(vacuum_frac, 4),
        "cage_frac": round(r["cage_frac"], 4),
        "Total_disp_Ang": round(r["total_disp_Ang"], 4),
        "bfgs_shift_Ang": round(bfgs_shift, 4),
        "nn_dist_Ang": round(nn_d, 4),
        "T_mean_K": round(T_mean, 2), "T_std_K": round(T_std, 2),
        "Epot_mean_eV": round(E_mean, 4),
        "host_residence": json.dumps(host_frac),
        "N_recorded": r["n_recorded"],
        "natom": info["natom"],
        "ckpt": os.path.relpath(ckpt),
    }
    return row, info


DB_HEADER = ["Timestamp", "Lattice", "Material", "Comp", "Seed", "H_site",
             "Steps", "MSD_Ang2", "D_m2s", "Vacuum_frac", "cage_frac",
             "Total_disp_Ang", "bfgs_shift_Ang", "nn_dist_Ang",
             "T_mean_K", "T_std_K", "Epot_mean_eV", "host_residence",
             "N_recorded", "natom", "ckpt"]


def append_db(row):
    os.makedirs(LOG_DIR, exist_ok=True)
    path = os.path.join(LOG_DIR, "diff_bulk_DB_omat.csv")
    exists = os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=DB_HEADER)
        if not exists:
            w.writeheader()
        w.writerow(row)


def main():
    args = parse_args()
    os.makedirs(LOG_DIR, exist_ok=True)
    seeds = parse_seeds(args.seeds)

    # ★★온도 전역 반영은 material_name() 호출보다 반드시 먼저.
    #   순서가 뒤바뀌면 material 이 항상 기본 온도(T298)로 붙어
    #   400/500 K 가 "이미 완료"로 스킵되거나, 더 나쁘게는
    #   400 K 결과가 T298 이름으로 기록된다.
    globals()["T_TARGET"] = float(args.temp)
    material = material_name(args.lattice, args.comp)

    import torch
    if args.device:
        device = args.device
    elif torch.xpu.is_available():
        device = "xpu"
    elif torch.cuda.is_available():
        device = "cuda"
    else:
        device = "cpu"
    from mace.calculators import mace_mp
    assert abs(LATTICE_A_FCC - 3.3982) < 1e-6, "fcc a=3.3982 (v3 §4-[5])"
    assert abs(LATTICE_A_BCC - 2.8464) < 1e-6, "bcc a=2.8464"
    calc = mace_mp(model="medium-omat-0", default_dtype=args.dtype, device=device)
    ver = f"mace-omat-0/{args.dtype}"

    print("=" * 70)
    print(f" [확산 러너] {material}  seeds={seeds}")
    print(f"   device={device} model={ver}  a_fcc={LATTICE_A_FCC} a_bcc={LATTICE_A_BCC}")
    print(f"   T_TARGET={T_TARGET} K  timestep={TIMESTEP_FS} fs  "
          f"equil={EQUIL_STEPS} diff={args.diff_steps}")
    print(f"   diff_steps={args.diff_steps} (게이트 동일 엔진)")
    print("=" * 70)

    # 이미 완료된 seed 확인 (diff_bulk_DB.csv 에 있으면 스킵)
    done_seeds = set()
    db_path = os.path.join(LOG_DIR, "diff_bulk_DB_omat.csv")
    if os.path.exists(db_path):
        try:
            with open(db_path, "r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    if row.get("Material") == material:
                        done_seeds.add(int(row["Seed"]))
        except Exception:
            pass

    done = []
    for sd in seeds:
        if sd in done_seeds:
            print(f"\n   [스킵] {material} seed{sd} 이미 완료 (diff_bulk_DB.csv)")
            continue
        row, info = run_one_seed(args.lattice, args.comp, sd, calc, args.diff_steps, args.rep)
        append_db(row)
        done.append(row)

    meta = {
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "material": material, "lattice": args.lattice, "comp": args.comp,
        "seeds": seeds, "diff_steps": args.diff_steps,
        "chgnet_pkg": ver, "device": device,
        "a_fcc": LATTICE_A_FCC, "a_bcc": LATTICE_A_BCC,
        "locks": {"T": T_TARGET, "timestep_fs": TIMESTEP_FS, "friction": FRICTION,
                  "equil": EQUIL_STEPS, "record": RECORD_INTERVAL},
        "rows": done,
    }
    with open(os.path.join(LOG_DIR, f"diff_bulk_meta_{material}.json"), "w",
              encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2, default=str)

    print("\n" + "=" * 70)
    print(f" [완료] {material} {len(done)} seed")
    for r in done:
        print(f"   seed{r['Seed']}: MSD={r['MSD_Ang2']} D={r['D_m2s']} "
              f"cage={r['cage_frac']} vac={r['Vacuum_frac']}")
    print(f"   출력: {LOG_DIR}/diff_bulk_DB_omat.csv (append)")
    print(f"         {CKPT_DIR}/{material}_seed*.npz")
    print("=" * 70)


if __name__ == "__main__":
    main()