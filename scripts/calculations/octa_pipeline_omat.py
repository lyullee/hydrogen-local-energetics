#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
 octa_pipeline.py — census + 정적 H이완 + 대표 MD (통합, B안)
--------------------------------------------------------------------------------
 진짜 질문: "Cr, Ni가 H trap에서 무슨 역할?" (가설 안 좁힘, 에너지 주연 금지)
 v4/v5 교차검증 신호: trap=Fe근접 / Cr·Ni쪽 가면 escape(풀림). 이건 *동역학*.
 → 정적(자리 스냅샷)만으론 "풀림"을 못 봄. 조성 통제된 자리에 MD를 붙여
   "Cr3 자리 H는 튀고 Fe6 자리 H는 박히나"를 본다. = v4/v5 신호를 통제 재현.

 3 페이즈 (한 스크립트, --phase 로 선택 또는 all):
   [0 census]  이상 fcc N배치 → 벌크 octa 전수 + 6배위 조성 라벨 (GPU 미사용, 수분)
   [1 static]  솎은 자리 전수 H 넣고 BFGS 이완, 4항목 기록 (가설평등)
                4항목: 에너지E_H / 기하(d6,왜곡,H이탈,부피) / 변형(disp6) / 조성맥락
   [2 md]      조성별 배치 골고루 대표 K개 → 짧은 MD(240K). H 머무나 튀나 +
                튀면 어디로(매시점 el_min: Fe/Cr/Ni 최근접). raw 전량.

 ★ 원칙:
   - 독립 배치 N개 (단일배치 함정 회피). 독립성은 배치 수가 줌.
   - raw 전량 저장 (BFGS·MD 궤적, 전후 좌표, el_min 시계열, 에너지 시계열).
   - 에너지는 관측량 하나일 뿐 — 분석은 4항목 동시(octa_analyze가 담당).
   - resume: 이미 한 자리 건너뜀. 머신 분배: --batch_range 로 구간 나눔.
   - 첫 자리 타이머: phase1/2 각각 첫 자리 시간 출력 → 전체 예상시간.

 사용:
   python octa_pipeline.py --phase all                  # 0→1→2 순차
   python octa_pipeline.py --phase census --n_batch 25
   python octa_pipeline.py --phase static --tag pc1 --batch_range 720000 720011
   python octa_pipeline.py --phase md --md_steps 2000 --md_per_comp 10
================================================================================
"""
import os, sys, csv, time, datetime, argparse, gc, re
from collections import Counter, defaultdict
import numpy as np

_NTHREAD = max(1, int(os.cpu_count()*0.8))
for _k in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS",
           "VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[_k] = str(_NTHREAD)
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# ============ 공통 파라미터 (v4/v5 정합) ============
LATTICE_A = 3.3982              # ★MACE-omat-0 EOS 평형 (v3 §3-1). CHGNet판은 3.60
SLAB_SIZE = (6, 6, 6)            # 216원자
VACUUM = 15.0
N_FIXED_LAYERS = 2
NN_CUTOFF = LATTICE_A * 0.75    # ★절대값 3.0 은 a<3.47 에서 2번째 껍질(0.866a)을
                                #   삼켜 배위 14 로 세어진다 -> 자리 전멸.
                                #   a=3.60 에서 96자리로 기존과 동일함을 확인.
FMAX_H = 0.05
BFGS_STEPS = 60
H2_REF_HALF = -3.20752          # ★MACE-omat-0 (v3 §3-1). CHGNet판은 -3.3338
ELEMENTS = ["Fe", "Cr", "Ni", "Mo"]
# MD (v4/v5 정합)
T_TARGET = 240
TIMESTEP = 0.5                   # fs
FRICTION = 0.01
MD_EQUIL = 1000                 # 안정화 (240K H자리 안정화 충분; 2000은 과함)

MATERIALS = {
    "sus_304":  {"Cr":38, "Ni":17, "Mo":0, "Fe":161},
    "sus_316l": {"Cr":37, "Ni":26, "Mo":2, "Fe":151},
    "sus_317":  {"Cr":41, "Ni":28, "Mo":4, "Fe":143},
}
# 주력 조성 (Cr 순도 라인 + Ni 순도 라인 + 혼합)
TARGET_LABELS = {"Fe6","Fe5Cr1","Fe4Cr2","Fe3Cr3",
                 "Fe5Ni1","Fe4Ni2","Fe3Ni3","Fe4Cr1Ni1"}


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="mace_omat",
                   choices=["mace_omat", "chgnet"],
                   help="mace_omat: 본계산. chgnet: 대조군 재현용.")
    p.add_argument("--phase", default="all",
                   choices=["all","census","static","md"])
    p.add_argument("--n_batch", type=int, default=25)
    p.add_argument("--seed0", type=int, default=720000)
    p.add_argument("--materials", nargs="+", default=list(MATERIALS.keys()))
    p.add_argument("--tag", default="run")
    p.add_argument("--batch_range", type=int, nargs=2, default=None)
    p.add_argument("--per_comp", type=int, default=3, help="static: 배치당 조성당 K개")
    p.add_argument("--all_labels", action="store_true")
    p.add_argument("--md_steps", type=int, default=2000, help="md: 본 MD step")
    p.add_argument("--md_per_comp", type=int, default=10,
                   help="md: 조성당 총 대표 자리 수 (배치 골고루, 기본 10)")
    p.add_argument("--md_record", type=int, default=20, help="md: 기록 간격")
    p.add_argument("--device", default=None)
    p.add_argument("--sites", default="octa_census_sites.npz")
    return p.parse_args()


# ============================================================
# 페이즈 0: census
# ============================================================
def build_ideal_slab(material, seed):
    from ase.build import fcc111
    spec = MATERIALS[material]
    slab = fcc111("Fe", size=SLAB_SIZE, a=LATTICE_A, vacuum=VACUUM)
    n = len(slab); assert n == 216, f"{n}!=216"
    rng = np.random.RandomState(seed)
    idx = np.arange(n); rng.shuffle(idx)
    symbols = np.array(["Fe"]*n, dtype="<U2")
    p = 0
    for el in ("Cr","Ni","Mo"):
        c = spec[el]
        if c>0: symbols[idx[p:p+c]] = el; p += c
    return slab.positions.copy(), symbols, np.array(slab.get_cell())


def _layers(positions):
    z = np.round(positions[:,2],2); uz = np.unique(z)
    return [np.where(z==zz)[0] for zz in uz]


def _mic_xy(dv, a1, a2):
    best=dv; bd=np.linalg.norm(dv)
    for i in (-1,0,1):
        for j in (-1,0,1):
            if i==0 and j==0: continue
            c=dv-(i*a1+j*a2); d=np.linalg.norm(c)
            if d<bd: bd=d; best=c
    return best


def find_octa(positions, cell, fixed_set, surface_set):
    n=len(positions); a1,a2=cell[0],cell[1]; a=LATTICE_A
    cand={}
    for i in range(n):
        for j in range(i+1,n):
            dv=_mic_xy(positions[j]-positions[i],a1,a2)
            if abs(np.linalg.norm(dv)-a)<0.5:
                mid=positions[i]+dv/2.0
                cand[tuple(np.round(mid,1))]=mid
    sites=[]
    for mid in cand.values():
        dists=np.array([np.linalg.norm(_mic_xy(positions[k]-mid,a1,a2)) for k in range(n)])
        near=np.where(dists<NN_CUTOFF)[0]
        if len(near)!=6: continue
        if any(k in fixed_set or k in surface_set for k in near): continue
        d6=dists[near]
        sites.append({"coord":mid,"near_idx":near.tolist(),
                      "d6_mean":float(d6.mean()),"d6_std":float(d6.std()),
                      "z":float(mid[2])})
    return sites


def phase_census(args):
    rows=[]; store=[]; comp_by_mat=defaultdict(lambda:defaultdict(list))
    print("="*74); print(" [페이즈0] census (GPU 미사용)"); print("="*74)
    for material in args.materials:
        per=[]; comp_acc=defaultdict(list)
        for b in range(args.n_batch):
            seed=args.seed0+b
            pos,sym,cell=build_ideal_slab(material,seed)
            L=_layers(pos)
            fixed=set(np.concatenate(L[:N_FIXED_LAYERS]).tolist())
            surf=set(L[-1].tolist())
            sites=find_octa(pos,cell,fixed,surf); per.append(len(sites))
            bc=Counter()
            for si,s in enumerate(sites):
                ns=[str(sym[k]) for k in s["near_idx"]]; c=Counter(ns)
                label="".join(f"{e}{c[e]}" for e in ELEMENTS if c.get(e,0)>0)
                bc[label]+=1
                rows.append({"material":material,"batch_seed":seed,"site_idx":si,
                    "label":label,"Fe":c.get("Fe",0),"Cr":c.get("Cr",0),
                    "Ni":c.get("Ni",0),"Mo":c.get("Mo",0),
                    "d6_mean":round(s["d6_mean"],4),"d6_std":round(s["d6_std"],4),
                    "z":round(s["z"],3)})
                store.append({"material":material,"batch_seed":seed,"site_idx":si,
                    "coord":s["coord"],"near_idx":s["near_idx"],"label":label,
                    "symbols":sym,"positions":pos,"cell":cell})
            for lb,c in bc.items(): comp_acc[lb].append(c)
        comp_by_mat[material]=comp_acc
        print(f"  {material}: 배치당 octa mean={np.mean(per):.1f}")
    with open("octa_census.csv","w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader()
        for r in rows: w.writerow(r)
    np.savez_compressed("octa_census_sites.npz",sites=np.array(store,dtype=object))
    def crk(l):
        m=re.search(r"Cr(\d+)",l); return int(m.group(1)) if m else 0
    with open("octa_census_summary.txt","w",encoding="utf-8") as f:
        for material in args.materials:
            f.write(f"== {material} ==\n")
            for lb in sorted(comp_by_mat[material],key=lambda l:(crk(l),l)):
                per=comp_by_mat[material][lb]
                f.write(f"  {lb:14} 배치평균={np.mean(per):.1f} 합계={sum(per)} 출현={len(per)}/{args.n_batch}\n")
    print(f"  저장: octa_census.csv / _sites.npz / _summary.txt (총 {len(rows)}자리)")
    return store


# ============================================================
# 공통: 자리 로드 + 필터 + 솎기
# ============================================================
def load_pick(args, for_md=False):
    data=np.load(args.sites,allow_pickle=True); sites=list(data["sites"])
    targets=None if args.all_labels else TARGET_LABELS
    if args.batch_range:
        lo,hi=args.batch_range
        sites=[s for s in sites if lo<=int(s["batch_seed"])<=hi]
    if args.materials:
        sites=[s for s in sites if s["material"] in args.materials]
    if targets:
        sites=[s for s in sites if s["label"] in targets]
    grouped=defaultdict(list)
    for s in sites:
        grouped[(s["material"],int(s["batch_seed"]),s["label"])].append(s)
    picked=[]
    if for_md:
        # 조성당 총 md_per_comp개 (배치 골고루: 배치별 1개씩 라운드로빈)
        by_comp=defaultdict(list)
        for (mat,bs,lb),lst in grouped.items():
            if lst: by_comp[(mat,lb)].append(lst[0])
        for key,lst in by_comp.items():
            picked.extend(lst[:args.md_per_comp])
    else:
        for key,lst in grouped.items():
            picked.extend(lst[:args.per_comp])
    return picked


def fixed_surface(positions):
    L=_layers(positions)
    return set(np.concatenate(L[:N_FIXED_LAYERS]).tolist()), set(L[-1].tolist())


# ============================================================
# 페이즈 1: 정적 H 이완
# ============================================================
def phase_static(args, calc):
    from ase import Atoms
    from ase.constraints import FixAtoms
    from ase.optimize import BFGS
    import torch
    picked=load_pick(args,for_md=False)
    # 배치별 정렬 (clean 캐시가 배치 단위로 작동하게 — 재이완 방지)
    picked.sort(key=lambda s:(s["material"],int(s["batch_seed"])))
    csv_path=f"octa_static_{args.tag}.csv"; ckpt=f"octa_static_{args.tag}"
    os.makedirs(ckpt,exist_ok=True)
    done=set()
    if os.path.exists(csv_path):
        for r in csv.DictReader(open(csv_path,encoding="utf-8-sig")):
            done.add((r["material"],str(r["batch_seed"]),str(r["site_idx"])))
    print("="*74); print(f" [페이즈1] 정적 H이완 — {len(picked)}자리 tag={args.tag}")
    if done: print(f"   [resume] {len(done)}개 건너뜀")
    print("="*74)
    header=["timestamp","material","batch_seed","site_idx","label","Fe","Cr","Ni","Mo",
            "E_H","E0","E_slabH","d6_mean","d6_std","d6_min","d6_max","h_offset","cage_vol",
            "disp6_mean","disp6_max","nn_dist","nn_symbol","min_Cr_dist","min_Ni_dist","bfgs_steps"]
    new=not os.path.exists(csv_path)
    clean={}; t_first=None; nd=0
    a1a2=None
    for si,s in enumerate(picked):
        mat=s["material"]; bs=int(s["batch_seed"]); sidx=int(s["site_idx"])
        if (mat,str(bs),str(sidx)) in done: continue
        pos=s["positions"]; sym=s["symbols"]; cell=s["cell"]; near=s["near_idx"]; label=s["label"]
        a1,a2=cell[0],cell[1]
        comp={e:int((np.array(sym)[near]==e).sum()) for e in ELEMENTS}
        ck=(mat,bs)
        if ck not in clean:
            clean.clear()   # 배치 바뀌면 이전 캐시 비움 (메모리 누적 방지)
            fx,_=fixed_surface(pos)
            at=Atoms(symbols=sym.tolist(),positions=pos,cell=cell,pbc=[1,1,1])
            at.set_constraint(FixAtoms(indices=sorted(fx))); at.calc=calc
            BFGS(at,logfile=None).run(fmax=FMAX_H,steps=BFGS_STEPS)
            clean[ck]=(float(at.get_potential_energy()),at.positions.copy(),fx)
        E0,rpos,fx=clean[ck]
        t0=time.time()
        h0=np.mean([rpos[k] for k in near],axis=0)
        at=Atoms(symbols=sym.tolist()+["H"],positions=np.vstack([rpos,h0]),cell=cell,pbc=[1,1,1])
        hi=len(at)-1; at.set_constraint(FixAtoms(indices=sorted(fx))); at.calc=calc
        traj=[at.positions[hi].copy()]
        opt=BFGS(at,logfile=None); opt.attach(lambda: traj.append(at.positions[hi].copy()),interval=1)
        try: opt.run(fmax=FMAX_H,steps=BFGS_STEPS)
        except Exception as e:
            print(f"   [실패] {mat} b{bs} s{sidx}: {str(e)[:50]}")
            if torch.cuda.is_available(): torch.cuda.empty_cache()
            continue
        EsH=float(at.get_potential_energy()); E_H=EsH-E0-H2_REF_HALF
        hp=at.positions[hi].copy()
        d6=np.array([np.linalg.norm(_mic_xy(at.positions[k]-hp,a1,a2)) for k in near])
        center=np.mean([at.positions[k] for k in near],axis=0)
        h_off=float(np.linalg.norm(_mic_xy(hp-center,a1,a2)))
        cage_vol=float((4/3)*np.pi*(d6.mean())**3)
        disp6=np.array([np.linalg.norm(at.positions[k]-rpos[k]) for k in near])
        hostpos=at.positions[:hi]; hostsym=np.array(sym)
        dall=np.array([np.linalg.norm(_mic_xy(hp-hostpos[k],a1,a2)) for k in range(hi)])
        nn=np.argmin(dall); crd=dall[hostsym=="Cr"]; nid=dall[hostsym=="Ni"]
        np.savez_compressed(os.path.join(ckpt,f"{mat}_b{bs}_s{sidx}.npz"),
            material=mat,batch_seed=bs,site_idx=sidx,label=label,
            h_traj=np.array(traj),h_pos_final=hp,relaxed_clean_pos=rpos,
            slabH_pos=at.positions,near_idx=np.array(near),symbols=hostsym,
            E0=E0,E_slabH=EsH,E_H=E_H,cell=cell,disp6=disp6)
        row={"timestamp":datetime.datetime.now().isoformat(timespec="seconds"),
            "material":mat,"batch_seed":bs,"site_idx":sidx,"label":label,
            "Fe":comp["Fe"],"Cr":comp["Cr"],"Ni":comp["Ni"],"Mo":comp["Mo"],
            "E_H":round(E_H,4),"E0":round(E0,4),"E_slabH":round(EsH,4),
            "d6_mean":round(float(d6.mean()),4),"d6_std":round(float(d6.std()),4),
            "d6_min":round(float(d6.min()),4),"d6_max":round(float(d6.max()),4),
            "h_offset":round(h_off,4),"cage_vol":round(cage_vol,3),
            "disp6_mean":round(float(disp6.mean()),4),"disp6_max":round(float(disp6.max()),4),
            "nn_dist":round(float(dall[nn]),4),"nn_symbol":str(hostsym[nn]),
            "min_Cr_dist":round(float(crd.min()),4) if len(crd) else -1,
            "min_Ni_dist":round(float(nid.min()),4) if len(nid) else -1,
            "bfgs_steps":opt.nsteps}
        with open(csv_path,"a",newline="",encoding="utf-8-sig") as f:
            w=csv.DictWriter(f,fieldnames=header)
            if new: w.writeheader(); new=False
            w.writerow(row); f.flush(); os.fsync(f.fileno())
        dt=time.time()-t0; nd+=1
        if t_first is None:
            t_first=dt
            print(f"   ★ 첫 자리 {dt:.1f}s → 남은 {len(picked)-si-1}개 예상 {dt*(len(picked)-si-1)/60:.0f}분")
        if nd%50==0: print(f"   [{nd}] {mat} {label} E_H={E_H:.3f} d6={d6.mean():.2f}")
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        gc.collect()
    print(f"  [페이즈1 완료] {nd}개 → {csv_path}")


# ============================================================
# 페이즈 2: 대표 MD (동역학)
# ============================================================
def phase_md(args, calc):
    from ase import Atoms
    from ase.constraints import FixAtoms
    from ase.optimize import BFGS
    from ase.md.langevin import Langevin
    from ase.md.velocitydistribution import MaxwellBoltzmannDistribution
    from ase import units
    import torch
    picked=load_pick(args,for_md=True)
    csv_path=f"octa_md_{args.tag}.csv"; ckpt=f"octa_md_{args.tag}"
    os.makedirs(ckpt,exist_ok=True)
    done=set()
    if os.path.exists(csv_path):
        for r in csv.DictReader(open(csv_path,encoding="utf-8-sig")):
            done.add((r["material"],str(r["batch_seed"]),str(r["site_idx"])))
    print("="*74); print(f" [페이즈2] 대표 MD — {len(picked)}자리 step={args.md_steps} tag={args.tag}")
    if done: print(f"   [resume] {len(done)}개 건너뜀")
    print("="*74)
    header=["timestamp","material","batch_seed","site_idx","label","Fe","Cr","Ni","Mo",
            "msd","h_disp","dwell_in_cage","vac_frac","escaped",
            "elmin_Fe_mean","elmin_Cr_mean","elmin_Ni_mean",
            "near_Fe_frac","near_Cr_frac","near_Ni_frac","class","md_steps"]
    new=not os.path.exists(csv_path); t_first=None; nd=0
    for si,s in enumerate(picked):
        mat=s["material"]; bs=int(s["batch_seed"]); sidx=int(s["site_idx"])
        if (mat,str(bs),str(sidx)) in done: continue
        pos=s["positions"]; sym=s["symbols"]; cell=s["cell"]; near=s["near_idx"]; label=s["label"]
        a1,a2=cell[0],cell[1]
        comp={e:int((np.array(sym)[near]==e).sum()) for e in ELEMENTS}
        fx,_=fixed_surface(pos)
        # clean 이완 후 H를 octa 중심에 (정적과 동일 시작점)
        at0=Atoms(symbols=sym.tolist(),positions=pos,cell=cell,pbc=[1,1,1])
        at0.set_constraint(FixAtoms(indices=sorted(fx))); at0.calc=calc
        BFGS(at0,logfile=None).run(fmax=FMAX_H,steps=BFGS_STEPS)
        rpos=at0.positions.copy()
        h0=np.mean([rpos[k] for k in near],axis=0)
        at=Atoms(symbols=sym.tolist()+["H"],positions=np.vstack([rpos,h0]),cell=cell,pbc=[1,1,1])
        hi=len(at)-1; at.set_constraint(FixAtoms(indices=sorted(fx))); at.calc=calc
        t0=time.time()
        MaxwellBoltzmannDistribution(at,temperature_K=T_TARGET)
        v=at.get_velocities()
        for f_ in fx: v[f_]=0.0
        at.set_velocities(v)
        dyn=Langevin(at,timestep=TIMESTEP*units.fs,temperature_K=T_TARGET,friction=FRICTION)
        dyn.run(MD_EQUIL)
        hostsym=np.array(sym); host_by={e:np.where(hostsym==e)[0] for e in ELEMENTS if (hostsym==e).any()}
        h_start=at.positions[hi].copy()
        htraj=[h_start.copy()]; elmin_s=[]; near_s=[]; ener_s=[]
        cage_center=np.mean([at.positions[k] for k in near],axis=0)
        top_z=float(np.max(at.positions[:hi,2]))
        # 면내 MIC용 시프트 9개 (z는 진공이라 면내만; 벡터화로 빠르게)
        _shifts=np.array([i*cell[0]+j*cell[1] for i in (-1,0,1) for j in (-1,0,1)])
        in_cage=0; total=0; vac=0
        def rec():
            nonlocal in_cage,total,vac
            hp=at.positions[hi].copy(); htraj.append(hp); total+=1
            # ★ 면내 MIC 벡터화: host-H 차벡터에 9시프트 중 최소거리.
            #   (ASE mic=True는 풀3D 이미지라 느림 → 면내 전용으로 빠르게)
            d0=at.positions[:hi]-hp                       # (Nhost,3)
            cand=d0[:,None,:]-_shifts[None,:,:]           # (Nhost,9,3)
            dist=np.sqrt((cand**2).sum(axis=2)).min(axis=1)  # (Nhost,)
            em={e:float(dist[host_by[e]].min()) for e in host_by}
            elmin_s.append(em)
            order=np.argsort(dist)[:8]
            near_s.append([str(hostsym[k]) for k in order])
            # 에너지: 매 기록마다 재계산은 비쌈 → 기록 안 함(궤적으로 사후계산 가능)
            # cage 체류 (면내 MIC)
            dcv=hp-cage_center
            dcv2=dcv[None,:]-_shifts; dmin=np.sqrt((dcv2**2).sum(axis=1)).min()
            if dmin<2.0: in_cage+=1
            if hp[2]>top_z+1.0: vac+=1
        dyn.attach(rec,interval=args.md_record)
        try: dyn.run(args.md_steps)
        except Exception as e:
            print(f"   [실패] {mat} b{bs} s{sidx}: {str(e)[:50]}")
            if torch.cuda.is_available(): torch.cuda.empty_cache()
            continue
        ha=np.array(htraj)
        # ★ msd: 면내 주기경계 넘은 변위 보정 (H escape 시 가짜 폭발 방지)
        disp=ha-ha[0]
        f=disp[:,:2]@np.linalg.inv(cell[:2,:2]); disp[:,:2]-=np.round(f)@cell[:2,:2]
        msd=float(np.mean(np.sum(disp**2,axis=1)))
        h_disp=float(np.linalg.norm(disp[-1]))
        dwell=in_cage/max(1,total); vac_frac=vac/max(1,total)
        # vacuum 탈출(LOST)과 격자내 풀림(ESCAPED)을 구분 — 전자는 노이즈, 후자가 신호
        if vac_frac>0.3:
            cls="LOST"; escaped=False
        elif dwell<0.5 or msd>10:
            cls="ESCAPED"; escaped=True
        elif msd<5:
            cls="LOCAL_BOUND"; escaped=False
        else:
            cls="INTERMEDIATE"; escaped=False
        # el_min 평균
        def emmean(e):
            vs=[d[e] for d in elmin_s if e in d]; return float(np.mean(vs)) if vs else -1
        # near 조성 비율
        flat=[x for fr in near_s for x in fr]; nc=Counter(flat); ntot=len(flat) or 1
        np.savez_compressed(os.path.join(ckpt,f"{mat}_b{bs}_s{sidx}.npz"),
            material=mat,batch_seed=bs,site_idx=sidx,label=label,
            h_traj=ha,el_min_series=np.array([[d.get(e,-1) for e in ELEMENTS] for d in elmin_s]),
            near_symbols=np.array(near_s,dtype=object),
            near_idx=np.array(near),symbols=hostsym,cell=cell,
            msd=msd,dwell=dwell,cage_center=cage_center)
        row={"timestamp":datetime.datetime.now().isoformat(timespec="seconds"),
            "material":mat,"batch_seed":bs,"site_idx":sidx,"label":label,
            "Fe":comp["Fe"],"Cr":comp["Cr"],"Ni":comp["Ni"],"Mo":comp["Mo"],
            "msd":round(msd,4),"h_disp":round(h_disp,4),
            "dwell_in_cage":round(dwell,4),"vac_frac":round(vac_frac,4),"escaped":escaped,
            "elmin_Fe_mean":round(emmean("Fe"),4),"elmin_Cr_mean":round(emmean("Cr"),4),
            "elmin_Ni_mean":round(emmean("Ni"),4),
            "near_Fe_frac":round(nc.get("Fe",0)/ntot,4),"near_Cr_frac":round(nc.get("Cr",0)/ntot,4),
            "near_Ni_frac":round(nc.get("Ni",0)/ntot,4),"class":cls,"md_steps":args.md_steps}
        with open(csv_path,"a",newline="",encoding="utf-8-sig") as f:
            w=csv.DictWriter(f,fieldnames=header)
            if new: w.writeheader(); new=False
            w.writerow(row); f.flush(); os.fsync(f.fileno())
        dt=time.time()-t0; nd+=1
        if t_first is None:
            t_first=dt
            print(f"   ★ 첫 MD자리 {dt:.1f}s → 남은 {len(picked)-si-1}개 예상 {dt*(len(picked)-si-1)/60:.0f}분")
        if nd%10==0: print(f"   [{nd}] {mat} {label} msd={msd:.2f} dwell={dwell:.2f} {cls}")
        if torch.cuda.is_available(): torch.cuda.empty_cache()
        gc.collect()
    print(f"  [페이즈2 완료] {nd}개 → {csv_path}")


def make_calc(model, device, dtype="float64"):
    """계산기 생성. 구조 최적화=float64 / MD=float32 (결정방 승인)."""
    if model == "chgnet":
        from chgnet.model.dynamics import CHGNetCalculator
        assert abs(LATTICE_A - 3.60) < 1e-6 and abs(H2_REF_HALF + 3.3338) < 1e-6, \
            "chgnet 대조군은 LATTICE_A=3.60, H2_REF_HALF=-3.3338 이어야 한다"
        return CHGNetCalculator(use_device=device)
    from mace.calculators import mace_mp
    assert abs(LATTICE_A - 3.3982) < 1e-6, "MACE-omat 은 a=3.3982 만 쓴다 (v3 §4-[5])"
    assert abs(H2_REF_HALF + 3.20752) < 1e-6, "MACE-omat 은 H2_REF_HALF=-3.20752 (v3 §4-[4])"
    return mace_mp(model="medium-omat-0", default_dtype=dtype, device=device)


def main():
    args=parse_args()
    import torch
    device=args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    print(f"device={device}")
    print(f"model={args.model}  LATTICE_A={LATTICE_A}  "
          f"NN_CUTOFF={NN_CUTOFF:.4f}  H2_REF_HALF={H2_REF_HALF}")
    if args.phase in ("all","census"):
        phase_census(args)
    if args.phase in ("all","static"):
        calc64 = make_calc(args.model, device, "float64")
        print("   [dtype] static = float64 (구조 최적화)")
        phase_static(args, calc64)
        del calc64
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
    if args.phase in ("all","md"):
        calc32 = make_calc(args.model, device, "float32")
        print("   [dtype] md = float32 (결정방 승인)")
        phase_md(args, calc32)


if __name__=="__main__":
    main()