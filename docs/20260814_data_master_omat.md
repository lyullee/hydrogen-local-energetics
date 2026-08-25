# 데이터 정리 마스터 — MACE-omat-0 재계산 전량

- 발신: MLIP 재계산 실행방
- 일자: 2026-08-14
- 성격: **데이터 원장.** 값 검토·플롯 작성 시 이 문서를 기준으로 할 것.
- 범위: 2026-08-07 ~ 08-14 MACE-omat-0 재계산 전량

---

# 0. 이 문서를 쓰는 이유

진행 중 데이터 혼동이 반복 발생했다. 실제 사례:

```
[1] octa_census.csv 가 두 PC 에 다른 내용으로 존재 (7200행 vs 960행)
[2] hydrogen_penetration_DB_omat.csv 가 PC-A 752행 / PC-B 133행 (중단본)
[3] macro_extend_penetration_DB_omat.csv 를 미완(1002행) 상태로 검토
[4] octa_census_sites.npz 가 a=3.60 구파일. 신파일과 같은 이름
[5] d6_mean = 6.55 를 계산 오류로 오독 (정상값이었다)
```

**공통 원인: 파일명이 같고 내용이 다르다.** 이 문서는 그것을 닫는다.

---

# 1. 산출물 원장 — 전 14개 파일

md5 는 2026-08-14 프로젝트 폴더 사본 기준 앞 8자리.

| 파일 | 행 | 대조군 | 판정 | md5 | 계산 PC |
|---|---|---|---|---|---|
| `octa_static_omat.csv` | 1562 | 1562 | 일치 | `9c46dddf` | PC-A |
| `octa_relax_reanalysis_omat.csv` | 1562 | 1562 | 일치 | `7cc42942` | PC-A(후처리) |
| `octa_dispfield_omat.csv` | 1562 | 1562 | 일치 | `1c3c0c09` | PC-A(후처리) |
| `octa_md_omat.csv` | 72 | 83 | ★설계차 | `21e82737` | PC-A |
| `neb_omat.csv` | 3 | — | 신규 | — | PC-A |
| `diff_bulk_DB_omat.csv` | 24 | 8 | ★설계차 | `cd18780a` | PC-A |
| `macro_new29_block_DB_omat.csv` | 1720 | 1720 | 일치 | `c8e540f4` | PC-B |
| `macro_new29_penetration_DB_omat.csv` | 3440 | 3440 | 일치 | `88067c07` | PC-B |
| `macro_extend_block_DB_omat.csv` | 585 | 585 | 일치 | `69df0a4b` | PC-B |
| `macro_extend_penetration_DB_omat.csv` | 1170 | 1170 | 일치 | `bd2b0e67` | PC-B |
| `macro_9steels_reeval_block_DB_omat.csv` | 495 | 495 | 일치 | `5929085c` | PC-B |
| `macro_9steels_reeval_penetration_DB_omat.csv` | 990 | 990 | 일치 | `1edbc72a` | PC-B |
| `hydrogen_block_DB_omat.csv` | 816 | 940 | ★논문미사용 | `799abc93` | PC-A |
| `hydrogen_penetration_DB_omat.csv` | 752 | 732 | ★논문미사용 | `00e55798` | PC-A |

## 1-1. ★행수 불일치 3건 — 전부 설명됨. 오류 아님

```
octa_md_omat  72 vs 83
  대조군은 md_per_comp 를 10 -> 3 으로 바꾼 흔적 (22조합×3 + 10 + 7 = 83).
  omat 은 전 조합 균일 3개 = 24조합 × 3 = 72.
  ★omat 쪽이 더 균일하다. 결함 아님.

diff_bulk_DB_omat  24 vs 8
  대조군은 240 K 단일 온도 8건.
  omat 은 298/400/500 K × 2격자 × 4 seed = 24건.
  ★설계가 확장된 것.

hydrogen_* 816/752 vs 940/732
  seed 루프 종료 조건이 확률적이라 시도 횟수가 다르다.
  ★논문 미사용 계산 (결정방 회신 08-07). 기록만.
```

---

# 2. 계산 조건 — 고정 상수

## 2-1. 모델·격자

```
모델        MACE-omat-0  (mace-omat-0-medium.model, OMat24 학습, ASL 라이선스)
½E(H2)      -3.20752 eV      ★두 PC 실측 5자리 일치
격자 fcc    3.3982 Å          MACE-omat EOS 평형
격자 bcc    2.8464 Å
dtype       구조 최적화 float64 / MD float32 (결정방 승인 08-07)

대조군 CHGNet v0.3.0
½E(H2)      -3.33383 eV
격자 fcc    3.60 Å (census 슬랩) / 3.4891 (EOS) / 3.4844 (bulk)
격자 bcc    2.867 (슬랩) / 2.8487 (bulk)
```

## 2-2. ★★격자 비대칭 — 모든 해석에 영향

```
fcc   3.60   -> 3.3982    -5.61%
bcc   2.867  -> 2.8464    -0.72%
                            ★7.8배 차이
```

**계열 간 비교(fcc vs bcc)에는 이 비대칭이 섞인다.**
계열 내 비교(fcc끼리, bcc끼리)에는 안 섞인다.

격자 민감도 참고값: **−0.122 eV/%** (census 슬랩 실측).
단 이 값은 fcc111 6×6×6 슬랩에서 얻은 것이며 4×4×5 슬랩에 그대로
적용되는지는 미검증이다.

## 2-3. 계산 환경 (두 PC 동일 확인)

```
                PC-A                      PC-B
GPU             RTX A4000                 GTX 1660 SUPER
폴더            md_dft_mlilp_03           md_dft_nlip_03
torch           2.5.1+cu121               2.5.1+cu121
ase             3.29.0                    3.29.0
e3nn            0.4.4 (고정)              0.4.4 (고정)
½E(H2) 실측     -3.20752                  -3.20752   ★일치
속도 float64    0.9533 s/step             1.5081 s/step
속도 float32    0.1675 s/step (10k)       미측정
cuequivariance  미설치 (Windows 불가)     미설치
```

★ **Fig 4.5 의 48강종은 전량 PC-B 단일 기계.** 강종 간 순위 비교이므로 기계를 섞지 않았다.
★ 폴더명 `mlilp` / `nlip` 은 `mlip` 오타. 그대로 두되 어느 PC 인지 이 표로 판별할 것.

---

# 3. 파일별 상세

## 3-1. `octa_static_omat.csv` — 논문 4.1 / 4.2a 본체

```
계산    octa_pipeline_omat.py --phase static --tag omat
셀      fcc111 (6,6,6) = 216원자 + H,  진공 15 Å, 하단 2층 고정
자리    1,562 (TARGET_LABELS 8종 × 배치당 3 × 25배치 × 3재료)
조건    FMAX_H 0.05,  BFGS_STEPS 60,  float64
시간    2.4 h  (첫 자리 5.6 s)
이상    배위 이상 0,  BFGS 60스텝 한계 도달 0
```

### ★★ `d6_mean` 컬럼을 논문에 쓰지 말 것

```
증상   1,562행 중 약 43% 에서 d6_mean ≈ 6.55 (정상은 a/2 = 1.699)
원인   이완 "전" 6배위 인덱스로 계산되며 MIC 가 빠져 있다
확인   CHGNet 대조군도 동일 (674/1562 에서 6.968)
       값이 격자에 비례:  6.55/6.97 = 0.940  vs  격자비 3.3982/3.60 = 0.944
조치   ★후처리 octa_relax_reanalysis_omat.csv 의 d6_mean_real 을 쓸 것
       원본 d6_mean>5 인 674행 -> d6_mean_real 중앙 1.837, 전량 정상 복구
정상   nn_dist (중앙 = a/2 정확), h_offset (중앙 0.037) 은 처음부터 정상
```

## 3-2. `octa_relax_reanalysis_omat.csv` — 후처리 1

```
계산    octa_relax_analysis.py  (npz 재분석. GPU 불요)
입력    octa_static_omat/*.npz  1,562개
수정    SEARCH_DIRS -> .\octa_static_omat
        OUT_CSV -> _omat 접미사
        OCTA_NN_CUTOFF 2.6 -> LATTICE_A * 0.72   (a=3.60 에서 2.592, 기존과 동일)
결과    is_octa True  1562 / 1562 (100%)
        d6_mean_real 중앙 1.7676   (이상격자 a/2 = 1.6991,  cage 팽창 +4.0%)
        E_H 음수 175 / 양수 1387
```

### ★스크립트 출력 ④ 의 해석은 틀렸다

```
출력   "초기라벨 ≠ relax후 조성: 681/1562 (43.6%)
        -> relax 중 원소가 이동해 6배위 조성이 바뀐 자리"

정정   CHGNet 대조군도 681/1562 = 43.6% 로 자릿수까지 동일.
       두 모델은 힘도 격자도 다르다. 원소 이동이면 달라야 한다.
       실제 원인: find_octa 는 이완 전 컷오프 안의 6개로 라벨을 붙이고,
       재분석은 이완 후 최근접 6개를 센다. 6·7번째 이웃이 거의 같은 거리일 때
       순서가 뒤바뀐다. 기하로 결정되므로 모델과 무관하다.
유지   재분석 조성(Cr6r/Ni6r/Mo6r)을 쓴다는 결론은 맞다.
```

## 3-3. `octa_dispfield_omat.csv` — 후처리 2

```
계산    octa_displacement_field.py
수정    SEARCH_DIRS, OUT_CSV, SHELL_EDGES × (LATTICE_A/3.60)

껍질별 평균 변위 (Å)      MACE-omat     CHGNet
  1NN                      0.04676       0.05478
  2NN                      0.00860       0.00877
  3NN                      0.00684       0.00814
  4NN                      0.00299       0.00400
  far                      0.00199       0.00258
  국소화 비 (중앙)          25.3          22.3
  1NN radial               +0.04598      (양수 = 국부 팽창)

껍질별 원자 수 (중앙)      6/8/24/30     6/8/24/30   ★일치
```

★ 껍질 원자 수가 동일하므로 국소화 비의 모델 간 비교가 성립한다.
★ "H 가 주변을 민다"는 H 침입형 공통 거동. 원소별 차이를 인과로 단정하지 말 것.

## 3-4. `octa_md_omat.csv` — census MD

```
계산    octa_pipeline_omat.py --phase md --tag omat --md_per_comp 3
자리    72 (재료 3 × 라벨 8 = 24조합 × 3)
조건    240 K, 0.5 fs, Langevin friction 0.01, 평형 1,000 + 본 2,000 = 1.5 ps
dtype   float32
시간    7.1 h (첫 자리 354.1 s)

결과              MACE-omat        CHGNet 대조군
class             LOCAL_BOUND 72   LOCAL_BOUND 82 / ESCAPED 1
msd 중앙           0.0315           0.1340
msd 최대           0.1076           2.6580
dwell 최소         1.0              0.44
vac_frac 최대      0.0              0.0
```

★ **msd 절대값을 모델 간 비교에 쓰지 말 것.** 격자가 5.6% 다르다. class/dwell 만 비교 가능.
★ **A1c 를 장벽 검증 근거로 쓸 수 없다.** 1.5 ps / 240 K 는 어느 모델에서도 도약이 안 나온다.
  (B4 는 50 ps / 298 K)
★ 페이즈2 의 원래 가설("Cr3 자리 H 는 튀고 Fe6 은 박힌다")은 두 모델 다 재현 안 됨.

## 3-5. `neb_omat.csv` — 논문 4.4 확산

```
계산    neb_omat.py --system all   (실행방 신규 작성)
시간    합계 약 1시간 25분

              셀     이미지  시작배위 끝배위 안장점배위  d_hop   이상값   E_fin-E_ini  fmax    수렴  시간
fcc_half   256원자     9      6      4       3      1.4715  1.4715   +0.4701   0.0399  True   717s
bcc        128원자     9      4      4       3      1.0064  1.0064   -0.0000   0.0360  True   294s
fcc_full   256원자    11      6      6       3      2.4029  2.4029   -0.0000   0.0425  True  3890s

host 힘 (평형 확인)  3.86e-14 / 1.99e-14 / 3.72e-14
장벽                 0.7073 / 0.0927 / 0.7070
```

### 원본 `mlip_cross_compare_v2.py` 대비 변경

```
[1] bcc NEB 추가          ★원본에 없었다
[2] 격자 3.4855 -> 3.3982 / 2.8464
[3] fcc 반쪽 경로 추가     전체 경로는 봉우리 2개라 CI-NEB 가 하나만 오른다
[4] 끝점을 순수 host 에서 각각 독립 생성  (원본은 이완된 시작점 복사 후 H 이동)
[5] 이미지별 배위·분율좌표·최근접8 출력  (원본은 안장점 하나만)
```

★ **v3 §3-4 의 d_hop 기준은 fcc 전용.**  fcc a/√2 = 0.7071a / bcc a/(2√2) = 0.3536a
★ **bcc 안장점 배위 3 이 정상** (두 tetra 의 공유 삼각면). fcc 는 tetra 를 지나 4 가 될 수 있다.

### fcc_full 상대에너지 (이중 봉우리)

```
img       0      1      2      3      4      5      6      7      8      9     10
e_rel  0.0000 0.0767 0.3017 0.6066 0.6672 0.4668 0.7070 0.6054 0.3017 0.0767 0.0000
배위      6      6      3      3      3      4      3      3      3      6      6
                                          ↑골(tetra)   ↑안장점
```

tetra 자리 에너지 — **서로 독립인 4경로**
```
0.4670   7-image NEB image3   (이전 세션, mlip_cross_compare_v2)
0.4668   11-image NEB image5  (neb_omat fcc_full)
0.4684   라인스캔 끝점         (octa_tetra_linescan, fmax 0.01)
0.4701   fcc_half NEB 끝점    (neb_omat, 완전 이완)
범위 3.3 meV
```

## 3-6. `diff_bulk_DB_omat.csv` — 논문 4.4 긴 MD

```
계산    run_44md.bat -> s1_s3_diffusion_omat.py
케이스  24 = 4 seed × 2 격자 × 3 온도
조건    평형 10,000 + 생산 100,000 스텝 × 0.5 fs = 50 ps
        Langevin, float32
        fcc 257원자 (seed 200000-200003) / bcc 129원자 (seed 210000-210003)
시간    298 K: fcc 20.6 h + bcc 9.6 h.  전체 약 92 h (중간 재부팅 1회)

           T      MSD 중앙       MSD 범위        cage 중앙   vac 최대   T_mean
fcc      298      0.0711    [0.046, 0.096]      1.00       0.00    297.8~302.5
fcc      400      0.0699    [0.042, 0.090]      1.00       0.00    399.6~403.6
fcc      500      0.0909    [0.061, 0.128]      1.00       0.00    496.8~504.0
bcc      298     22.1683   [14.269, 28.398]     0.04       0.22    292.8~305.1
bcc      400     35.2249   [22.297, 42.591]     0.01       0.33    397.0~403.3
bcc      500     30.4912   [25.706, 35.942]     0.05       0.45    495.3~506.2

fcc/bcc MSD 비 (중앙값)   298K 1:312   400K 1:504   500K 1:335
```

### ★★쓸 수 있는 것 / 없는 것

```
[쓸 수 있음]
  cage_frac   fcc 1.00 (12/12) vs bcc ≤0.05.  세 온도 전부.  ★무차원
  MSD 비      300~500배  ★자릿수 주장
  fcc 온도 무반응 (0.071/0.070/0.091)  ★가둠의 직접 증거

[★쓸 수 없음]
  D 절대값       fcc 12개 중 8개, bcc 12개 중 7개가 음수.
                 도약이 없으면 MSD 기울기가 잡음이라 부호가 무의미하다.
  활성화 에너지   bcc 가 비단조 (298→400 증가, 400→500 감소).
                 seed 4개 산포(22~43 vs 26~36) 안에 묻힌다. Arrhenius 불가.
  Vacuum_frac    ★벌크 셀에서 물리적 의미 없음. 보고하지 말 것.
                 host_residence = {"Fe": 2000} 로 2,000 기록점 전부 Fe 내부.
                 수소 이탈 없음. 이 지표는 슬랩용(z 높이 기준)이 벌크에 잘못 적용된 것.
```

### 착수 전 잡은 결함 2건

```
[1] ★온도별 파일 충돌 — v3 함정 [2] 재발 직전
    material_name() 이 'fcc_pureFe' 만 반환. 온도가 파일명에 없었다.
    298/400/500 K 가 서로 덮어쓰고 "이미 완료"로 스킵된다.
    수정: 'fcc_pureFe_T298' 로 온도 태그 추가.

[2] 구 상수 모듈 유입
    from s0_gate import run_diffusion 이 build_bulk(a=3.4844, T=240)를 끌고 온다.
    run_diffusion 은 한 번도 호출되지 않는 죽은 import. 제거.

[3] ★순서 버그 (1차 실행 실패 원인)
    material_name() 호출이 T_TARGET 설정보다 먼저 있었다.
    -> 400/500 K 가 5초 만에 종료 (전부 스킵).
    -> 두 줄 순서 교체로 수정. 재실행으로 24건 완주.
```

## 3-7. `macro_*_omat.csv` 6개 — 논문 4.5 (48강종)

```
계산    run_45.bat -> macro_new29 / macro_extend10 / macro_9steels_reeval _omat.py
PC      전량 PC-B 단일 기계
시간    합계 약 38 h (08-11 23:19 ~ 08-13 13:00, 중단·재개 포함)

배치                  강종   block   penetration
macro_new29            29    1720      3440
macro_extend           10     585      1170
macro_9steels_reeval    9     495       990
                      ────  ─────     ─────
                       48    2800      5600      합계 8400
```

### 부품 모듈

```
hydrogenpenetration_ferr_omat.py    build_austenitic / build_ferritic / build_ferritic_ss
hydrogenblock_ferr_omat.py          동일
```

★ **import fallback 을 제거했다.** 원본 `_import_first([...])` 는 `_omat` 모듈을 못 찾으면
  조용히 구 모듈(a=3.60)을 잡는다. 로그에 이상이 안 뜬다.
  패치본은 직접 import + assert. 없으면 ImportError 로 즉시 중단.
  실행 로그 첫 줄로 확인:
```
[모듈] PEN=hydrogenpenetration_ferr_omat BLK=hydrogenblock_ferr_omat a_fcc=3.3982 a_bcc=2.8464
```

### 슬랩 (검증 완료)

```
build_austenitic    fcc111 (4,4,5) = 80원자    셀x 9.6116 = 4×3.3982/√2  (구 10.1823)
build_ferritic      bcc(110) 8층×4×4 = 256원자  셀x 16.1017 = 4×2.8464×√2 (구 16.2182)
build_ferritic_ss   동일 256원자                 셀x 16.1017  ★고Cr 페라이트계용
```

### 격자 유래 상수 (penetration 만)

```
H_DEPTH_SUB_FCC  -0.5  ->  -0.4720   × (3.3982/3.60)
H_DEPTH_SUB_BCC  -0.7  ->  -0.6950   × (2.8464/2.867)
```
★ `H_HEIGHT`, `Z_OK_MAX_H`, `Z_SURF_MAX`, `Z_SUB_MAX` 는 결합거리 기준이라 절대값 유지.
★ `half_h2_energy(calc)` 는 런타임 계산. 상수를 넣으면 오히려 어긋난다.

## 3-8. `hydrogen_*_omat.csv` — ★논문 미사용

```
결정방 회신 (08-07): "hydrogenBlockV2 계열은 논문1 본문에 쓰이지 않는다.
                     Mo n=4 도 분류 기준 문제도 논문에 영향 없다. 기록만."
```

기록용 수치는 §7 부록 참조.

---

# 4. 확정 결과 — 논문에 쓸 수 있는 것

## 4-1. ★강건 (모델 무관) — 3건

### [R1] fcc/bcc 확산 장벽 비

```
                fcc 장벽   bcc 장벽   비
MACE-omat-0     0.7073     0.0927    7.63     [neb_omat.csv]
CHGNet          0.2434     0.030     8.11     [mlip_cross_compare_v2, 이전 세션]

절대값 차이     fcc 2.91배 / bcc 3.09배
비의 차이       (7.63-8.11)/8.11 = -6.0%
```
★ **절대값은 3배 다른데 비는 6% 안에서 일치.** 격자가 다른데도 같다.

### [R2] cage_frac 완전 분리

```
fcc  1.00  (12/12 케이스, 298/400/500 K 전부)
bcc  ≤0.05 (12/12)
```
★ 무차원 지표라 격자 편향에 안 흔들린다.

### [R3] Cr 기울기 — 계열 내

```
trap 기울기 (meV/%Cr)     CHGNet    MACE-omat
  fcc 계열 (n=21)         -13.62     -22.62
  bcc 계열 (n=27)         -14.27     -11.39
```
★ **계열 안에서는 모든 강종이 같은 격자를 쓰므로 격자 편향이 없다.**
  네 추정이 전부 −11 ~ −23 meV/%Cr. 부호·자릿수 일치.
★ CHGNet 에서 fcc −13.62 / bcc −14.27 로 거의 동일 → "구조 무관 단일 기울기"

### [R4] census 순도라인 부호 구조 (신규 SE 확정)

```
Cr 순도라인 (relax 후 실제 6배위)    n      E_H       ΔE       SE      유의
  Fe6 기준                          200   +0.0423     —     0.0025     —
  Cr n=1                            261   +0.0575  +0.0153  0.0022    유의
  Cr n=2                            238   +0.0463  +0.0040  0.0023    미유의
  Cr n=3                            133   -0.0050  -0.0473  0.0044   ★유의

Ni 순도라인
  Ni n=1                            209   +0.0423  -0.0000  0.0020    미유의
  Ni n=2                             99   +0.0598  +0.0175  0.0027    유의
  Ni n=3                             26   +0.0843  +0.0420  0.0049    유의

DFT 벌크 (32원자, cis/fac)  Cr +0.146/+0.074/+0.021/-0.043
                            Ni +0.146/+0.128/+0.073/+0.112
```
★ **Cr n=3 부호 전환이 유의하다** (ΔE −0.0473, SE 0.0044, 10.7σ). 보고서 `[?]` 해소.
★ DFT 와 부호 구조 일치: Cr 은 n=3 에서 전환, Ni 는 전 구간 양수.

### ★★그러나 반드시 함께 기록할 것

```
[1] census 의 n 과 DFT 의 n 은 같은 양이 아니다
    DFT     32원자 벌크. H 6배위에만 Cr n 개, 나머지 순Fe.
    census  fcc111 슬랩 랜덤합금. "Cr n=1" 자리도 슬랩 전체에 Cr 18% 가 있다.
    -> 부호와 전환 위치만 비교 가능. 크기 비교 불가 (실제 3~4배 차이).

[2] n=1 방향이 어긋난다
    DFT     +0.1460 -> +0.0740 (감소)
    census  +0.0423 -> +0.0575 (증가)
    -> "부호 전환 위치가 일치한다" 까지만. "곡선이 재현된다" 는 성립 안 함.
```

## 4-2. ★모델 의존 (논문 주장으로 쓸 수 없음) — 3건

### [D1] Cr-trap 상관계수

```
              전체 48      기울기        FCC      FERR     CARB
CHGNet        -0.9754   -15.66 meV/%   -0.7363  -0.8826  -0.0109
MACE-omat     -0.6082   -17.61 meV/%   -0.3711  -0.3486  +0.1200
```
★ **r 이 -0.975 -> -0.608 로 떨어진다.** 기울기는 유지되나 상관 강도는 아니다.
★ CHGNet 에서도 탄소강(CARB) 그룹은 상관이 0 이었다 (r = -0.011). 모델 무관.
★ 그룹 평균 4점만으로 계산하면 CHGNet r = -0.9941 / MACE r = -0.9416.
  **r = -0.975 의 대부분이 그룹 간 효과다.**

### [D2] 침투(sub) fcc/bcc — ★부호 반전

```
              fcc 평균          bcc 평균          차이       분리도
CHGNet        -0.0880 ±0.0308   +0.0415 ±0.0254  -0.1295    4.58σ   bcc 가 높다
MACE-omat     +0.4162 ±0.0135   +0.3367 ±0.0376  +0.0794    2.81σ   fcc 가 높다
```
★ **두 모델이 정반대.** "fcc 가 침투가 어렵다"는 주장 불가.
★ 격자만으로도 설명 안 됨:
```
격자 예측 (-0.122 eV/%)   fcc +0.684 / bcc +0.088  ->  차 +0.597
실제 이동                 fcc +0.504 / bcc +0.295  ->  차 +0.209  (예측의 35%)
```
★ fcc 표준편차 0.0308 -> 0.0135 (2.3배 축소). fcc 만 5.6% 압축된 것과 방향 일치.

### [D3] 표면 흡착(surf) 이봉 분포 — ★집계 방식 의존

```
BCC 표면에 흡착 자리가 두 종류. 에너지 차 0.65 eV.

낮은 자리   Z < 1.3   E ≈ -0.773 ~ -0.788   ★강종 무관 (범위 15 meV)
높은 자리   Z ≥ 1.3   E ≈ -0.130 ~ -0.134   ★강종 무관 (범위  4 meV)

강종      낮은자리 비율   중앙값 E
442         54.4%        -0.7534   ← 과반 넘어 낮은 자리
440A        44.8%        -0.2339
431         43.5%        -0.2298
405/416/420 36.8%        -0.1784 등  ★Cr 동일(13%) → 비율·에너지 소수점까지 동일
403         34.5%        -0.1528
429         33.9%        -0.1830
```
★ **9.6%p 차이로 중앙값이 0.52 eV 뛴다.** 조성이 아니라 집계가 만든 산포.
★ **FCC 도 동일** (301 Z중앙 1.520 E -0.2525 / 302 Z중앙 1.190 E -0.6351, Cr 17 vs 18%).
★ 405/416/420 이 소수점까지 동일 → **계산 재현성은 완벽하다. 계산 오류 아님.**

### 집계 방식별 상관 (참고 — ★어느 것도 채택하지 말 것)

```
집계       MACE r     CHGNet r
median    -0.6082    -0.9754
min       -0.5493    -0.7938
q10       -0.5097    -0.8277
deep      +0.6924    -0.5856   ★부호 반전
```
★ **집계를 바꿔 r 을 높이는 것은 금지.** 데이터에 맞춰 방법을 고르는 것이다.
★ CHGNet 도 집계에 따라 -0.975 -> -0.79 로 변한다. **그 값 자체가 방법 의존적이다.**

---

# 5. 검토·기각한 가설 (재검토 방지)

```
[기각] 격자 효과가 침투 부호 반전을 만들었다
       방향 검정: fcc/bcc 이동량 비가 0.66:1 (격자 예측은 7.8:1).  ★역방향
       크기 검정: fcc trap 예측 +0.684 vs 실제 +0.120.  5.7배 과대예측

[기각] 조성(Cr/Ni) 차이가 FERR 분열을 만들었다
       403(Cr 12.0%) vs 410(Cr 12.5%) 이 trap 0.60 eV 차이

[기각] 빌더(build_ferritic vs _ss vs 자체) 차이
       같은 빌더 안에서도 갈린다 (442 -0.75 vs 440A -0.23, 둘 다 'bcc self (29)')

[★확정] 표면 흡착 이봉분포에 중앙값을 적용한 것이 원인  (§4-2 [D3])

[기각] bcc 진공 이탈이 500 K MSD 비단조를 만들었다
       host_residence = {"Fe": 2000}.  2,000 기록점 전부 Fe 내부. 이탈 없음.
       Vacuum_frac 은 슬랩용 지표가 벌크에 잘못 적용된 것.

[철회] "배위 판정에 MIC 가 빠져 있다"  (실행방 이전 진단)
       mlip_cross_compare_v2.py 의 coord_of_h 에 MIC 가 들어 있다.
       셀이 직각이라 d -= np.round(d/L)*L 이 정확하다.
       -> v3 §3-5 / 함정[5] / 부록 5번 / 회신 §1-1[철회5] / §5-3 전량 정정 필요

[철회] "CHGNet 도 그룹 안에서 상관이 없었다"  (실행방 이전 진단)
       실제: FCC -0.7363, FERR -0.8826 으로 강했다. CARB 만 -0.0109.

[철회] "Ni = 자성 축"  (프로젝트 기존 철회 항목. 유지)
```

---

# 6. 미해결 / 확인 필요

```
[U1] 격자 민감도 -0.122 eV/% 의 적용 범위
     census 슬랩(fcc111 6×6×6)에서 얻은 값.
     48강종 슬랩(4×4×5)에 그대로 적용 가능한지 미검증.

[U2] FERR 그룹 Cr-침투 상관만 두 모델에서 부호 유지
     CHGNet -0.5937 / MACE -0.8458.  48종 중 유일하게 강건.
     bcc 격자 변화가 -0.72% 뿐이라 편향이 작은 것이 이유일 수 있다. 미확정.

[U3] 표면 두 자리의 결정학적 정체
     Z ≈ 1.0 (E -0.78) / Z ≈ 1.5~1.7 (E -0.13)
     hollow / bridge / top 중 무엇인지 미확인. 좌표 분석 필요.

[U4] A203 (Cr 0.3%, Ni 3.5%) 이 MACE 에서 trap -0.7465 로 48종 중 최상위권
     CHGNet 에서는 -0.3647 로 평범했다. [D3] 이봉 문제로 설명될 가능성이 높으나
     Ni 3.5% 라는 조성 특이성과 분리되지 않았다.
```

---

# 7. 부록 — 논문 미사용 계산 기록

## 7-1. `hydrogen_block_DB_omat.csv` (ΔE_block, O-modified 표면)

```
Element  pairs   E_clean   E_omod   ΔE_block ± sd
Fe         40    -0.2889  -0.3758   -0.0869 ± 0.2940
Mn         40    -0.0928  -0.1879   -0.0952 ± 0.2347
Ni         40    -0.5276  -0.9942   -0.4666 ± 1.2773
Cr         40    -0.4496  -0.9297   -0.4800 ± 1.4396
Mo       ★ 4    -0.6384  -1.5642   -0.9258 ± 1.8249
```
★ **사전등록 판정 기준(±0.1 eV)이 측정 오차보다 작다.** 5개 원소 중 하나도 유의하지 않다.
★ **대조군 CHGNet 에서도 동일** — 모델 문제가 아니라 프로토콜 문제.
```
CHGNet 95% CI   Fe [-0.196,-0.072] / Mn [-0.094,+0.163] / Ni [-0.132,+0.004]
                Cr [-0.135,-0.050] / Mo [-0.131,-0.062]    전부 ±0.1 가로지름
```

## 7-2. `hydrogen_penetration_DB_omat.csv` (ΔE_pen)

```
Element  n_surf   E_surf ± sd       n_sub   E_sub    ΔE_pen
Fe         40    -0.3161 ± 0.2367     38   +0.4062   0.7223
Cr         40    -0.4708 ± 0.3607     27   +0.3716   0.8424
Ni         40    -0.5698 ± 0.2129     44   +0.3718   0.9416
Mo       ★ 2    -0.6203 ± 0.0282    198   +0.2708   0.8912
Mn         40    -0.2620 ± 0.3291     43   +0.2997   0.5618
```
★ block 대비 흩어짐 3~5배 작음.
★ **Mo 표면 표본 2개** — Mo 는 316L(2/216)/317(4/216) 뿐이라 표면 최상층에 잘 안 나온다.
★ **48강종에서는 이 문제가 재현되지 않았다** (강종별 루프라 조성이 보장됨):
```
sus_316    surf 77 / sub 77     대조군과 동일
aisi_4140  surf 40 / sub 40     대조군과 동일
```
  -> Fig 4.5 의 Mo 해석은 안전. 우려 해소.

---

# 8. 스크립트 원장

| 스크립트 | 원본 | 주요 수정 |
|---|---|---|
| `octa_pipeline_omat.py` | `octa_pipeline.py` (462줄) | LATTICE_A, **NN_CUTOFF 상대화**, H2_REF, make_calc, dtype 분리 |
| `octa_relax_analysis.py` | 동일 | SEARCH_DIRS, OUT_CSV, OCTA_NN_CUTOFF 상대화 |
| `octa_displacement_field.py` | 동일 | SEARCH_DIRS, OUT_CSV, SHELL_EDGES 비례 |
| `neb_omat.py` | `mlip_cross_compare_v2.py` 참조, 신규 | bcc 추가, 반쪽 경로, 끝점 독립생성, 이미지별 출력 |
| `s1_s3_diffusion_omat.py` | `s1_s3_diffusion.py` | **온도 태그**, s0_gate 제거, 계산기, LOG_DIR |
| `build_bulk_omat.py` | `build_bulk.py` | 격자, H2_REF, T_TARGET 298 |
| `hydrogenpenetration_ferr_omat.py` | `hydrogenpenetration_ferr.py` | fcc/bcc 격자 3곳, 깊이상수, CSV명, make_calc |
| `hydrogenblock_ferr_omat.py` | `hydrogenblock_ferr.py` | 동일 |
| `macro_*_omat.py` (3개) | 동일 | **import fallback 제거**, bcc 격자, CSV명, 계산기 |
| `octa_tetra_linescan.py` | 신규 | octa/tetra 직접 측정 |
| `md_speed_bench.py` | 신규 | 속도 측정 |
| `run_45.bat` / `check_45.py` / `summary_45.py` | 신규 | 4.5 배치 |
| `run_44md.bat` / `check_44.py` | 신규 | 4.4 MD 배치 |

## ★8-1. 발견하고 수정한 치명 결함

```
[C1] octa_pipeline.py:48  NN_CUTOFF = 3.0 (절대값)
     a=3.3982 에서 census 자리가 0개가 된다.
     octa 이웃 껍질:  a=3.60  1껍질 1.800 / 2껍질 3.118  -> 컷오프가 사이. 정상
                     a=3.3982 1껍질 1.699 / 2껍질 2.943  -> 컷오프가 2껍질을 삼킴
     실측 배위 분포 (a=3.3982, 컷오프 3.0): {13:96, 14:144} -> 자리 0개
     수정: NN_CUTOFF = LATTICE_A * 0.75
     검증: a=3.60 에서 96자리 {6:240} — 기존과 완전 동일 (대조군 재현성 유지)

     ★동일 결함이 두 곳 더 있다. 해당 계산 시 반드시 수정:
       octa_census.py:53        NN_CUTOFF_FCC = 3.0
       Mo_virtual_census.py:60  NN_CUTOFF_FCC = 3.0

[C2] macro_*.py  _import_first fallback
     _omat 모듈을 못 찾으면 조용히 구 모듈(a=3.60)을 잡는다. 로그에 이상 없음.
     수정: 직접 import + assert + 모듈명 출력

[C3] s1_s3_diffusion.py  material_name 에 온도 없음
     298/400/500 K 산출물이 서로 덮어쓴다. v3 함정 [2] 재발 직전.

[C4] s1_s3_diffusion.py  죽은 import 가 구 상수 모듈 유입
```

## 8-2. 안전장치

```
make_calc() assert     LATTICE_A / H2_REF_HALF 불일치 시 계산 전 중단
check_45.py            e3nn 0.4.4, CUDA, 파일 5개, 격자, CHGNet 잔존 검사
check_44.py            위 + material_name 온도 태그 존재 확인
macro 모듈 assert      PEN/BLK 격자 검증 + 모듈명 콘솔 출력
```

---

# 9. 플롯 작성 시 지켜야 할 것 — 요약

```
[금지] octa_static_omat.csv 의 d6_mean          -> d6_mean_real 사용
[금지] diff_bulk_DB_omat.csv 의 D 절대값        -> 부호 뒤섞임
[금지] diff_bulk_DB_omat.csv 의 Vacuum_frac     -> 벌크에서 무의미
[금지] macro 의 surf 중앙값을 강종 지표로        -> 이봉. §4-2 [D3]
[금지] octa_md_omat 의 msd 를 모델 간 비교       -> 격자 5.6% 차이
[금지] 계열 간(fcc vs bcc) 절대값 비교           -> 격자 비대칭 7.8배

[권장] 비율·무차원·계열 내 기울기
[권장] 모델 두 개를 나란히. 강건/의존을 시각적으로 구분
[권장] 격자 비대칭을 Methods 와 캡션에 명시
```
