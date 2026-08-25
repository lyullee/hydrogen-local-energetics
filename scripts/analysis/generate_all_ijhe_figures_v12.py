"""
International Journal of Hydrogen Energy 투고용 Figure 일괄 생성 코드 (v12)
======================================

이 파일 하나로 Graphical Abstract와 Fig. 1-4를 PNG와 SVG로 생성합니다.
IJHE/Elsevier의 전폭 Figure 권장 폭 190 mm를 기준으로 만들며, 원고 안에서는
페이지 폭에 맞게 축소되더라도 최종 글자가 약 7 pt 아래로 내려가지 않도록 설계했습니다.
v12에서는 평면 원 모식도를 실제 계산 좌표 기반의 3D 원자구조로 교체했습니다.
Fig. 1은 계산 흐름을 두 개의 물리적 질문(국소 화학/격자 이동성)으로 정리하고,
Fig. 2는 IJHE의 유사 수소 확산 논문에서 익숙한 확률밀도-누적분포-조건부 분포 흐름,
Fig. 3은 방법별 순수 Fe 기준을 뺀 용질 유도 에너지 변화, Fig. 4는 NEB와
시간분해 MSD를 직접 연결합니다. 장식용 설명 상자는 줄이고 실제 데이터가
논리를 진행하도록 구성했습니다. Fig. 1의 합금 구조와 완화 O-site는 실제 316L
Cr-rich 계산 구조를 사용합니다. Mo의 제한적인 세 계산점은 표에만 남겨
비교합니다. 원자는 깊이순으로 정렬하고, 벡터 구에 명암과 하이라이트를 겹쳐
논문 인쇄에서도 입체감이 유지되도록 했습니다.

출력 기준
---------
- 두 칼럼 전체 폭: 13.5 cm
- 최종 글자 크기: 8-10 pt, Arial
- PNG: 1200 dpi
- SVG: 글자가 편집 가능한 벡터 형식
- 흰 배경, 얇은 축선, 무테두리 범례
"""

# =============================================================================
# 0. 처음 수정할 때 읽는 안내
# =============================================================================
#
# 이 코드는 크게 네 층으로 나뉩니다.
#
#   ① 전역 설정
#      FONT_*, LINE_*, MARKER_SIZE, COLORS처럼 모든 그림에 공통인 값을 정합니다.
#      전체 그림의 글자가 작거나 선이 너무 굵다면 개별 Figure를 찾기 전에
#      먼저 이 부분을 수정하는 것이 가장 빠릅니다.
#
#   ② 공통 도구
#      configure_matplotlib(), style_axis(), panel_title(), save_figure()가
#      서체·축 모양·패널 제목·저장 방식을 모든 Figure에 동일하게 적용합니다.
#
#   ③ Figure별 함수
#      make_graphical_abstract(), make_figure_1() ... make_figure_4() 안에서
#      패널 배치, 데이터, 축 범위, 범례와 주석 위치를 개별적으로 정합니다.
#
#   ④ main()
#      데이터 파일을 한 번 읽은 뒤 모든 Figure를 차례로 생성합니다.
#      한 그림만 시험하고 싶으면 main() 아래 호출 중 나머지를 임시로 주석 처리하거나,
#      파일 맨 아래의 '한 Figure만 시험하는 방법'을 참고하면 됩니다.
#
#
# [가장 자주 수정하는 항목과 검색할 코드]
#
# - 그림 전체 폭·높이
#   figsize=(cm_to_inch(FULL_WIDTH_CM), cm_to_inch(10.2))
#   첫 값은 폭, 둘째 값은 높이입니다. 폭은 IJHE 전폭 그림 기준인 19.0 cm를 사용하고,
#   글자가 답답하면 보통 높이만 10.2 → 11.0 cm처럼 늘리는 것이 안전합니다.
#
# - 바깥 여백
#   left, right, bottom, top
#   모두 Figure 전체를 0-1로 본 상대좌표입니다.
#   예: left=0.12이면 전체 폭의 왼쪽 12%를 y축 제목과 눈금용으로 비웁니다.
#   y축 제목이 잘리면 left를 키우고, 오른쪽 글자가 잘리면 right를 줄입니다.
#   bottom을 키우면 x축 제목 아래 공간이 늘고, top을 줄이면 위쪽 공간이 늘어납니다.
#
# - 패널 사이 간격
#   wspace는 좌우 패널 사이, hspace는 위아래 패널 사이 간격입니다.
#   긴 x축 제목끼리 가까우면 hspace를 키우고, 두 y축 제목이 답답하면 wspace를 키웁니다.
#   이 값은 cm가 아니라 패널 크기에 대한 상대 비율이므로 0.05씩 천천히 조절하십시오.
#
# - 패널의 상대 크기
#   width_ratios=[...], height_ratios=[...]
#   예: [1, 2]이면 두 번째 패널이 첫 번째보다 두 배 넓습니다.
#   현재 같은 행에서 직접 비교하는 패널은 같은 비율로 고정했습니다.
#
# - 축 범위
#   ax.set_xlim(최솟값, 최댓값), ax.set_ylim(최솟값, 최댓값)
#   데이터나 직접표기 숫자가 잘리면 범위를 넓힙니다.
#   로그축은 ax.set_yscale("log") 뒤에도 0 이하 값을 사용할 수 없습니다.
#
# - 눈금 위치와 글자
#   ax.set_xticks([위치...], [표시문자...])
#   위치 목록과 표시문자 목록의 길이는 같아야 합니다.
#   두 번째 목록을 생략하면 위치의 숫자가 그대로 표시됩니다.
#
# - 축 제목과 단위
#   ax.set_xlabel(...), ax.set_ylabel(...)
#   수식은 r"$E_{\mathrm{H}}$"처럼 raw string 안의 달러기호로 감쌉니다.
#   단위는 물리량 뒤에 괄호로 적습니다. 예: Energy (eV), Temperature (K).
#
# - 선 모양
#   linewidth는 굵기(pt), linestyle은 "-", "--", ":", "-." 중 하나입니다.
#   zorder가 클수록 다른 요소보다 위에 그려집니다.
#   데이터는 보통 zorder=3, 격자는 zorder=0으로 유지하는 것이 좋습니다.
#
# - 마커 모양과 크기
#   marker="o"는 원, "s"는 사각형, "D"는 마름모입니다.
#   plot/errorbar의 markersize는 pt 단위지만 scatter의 s는 pt² 단위입니다.
#   따라서 scatter의 s=30은 plot의 markersize=30과 같은 크기가 아닙니다.
#   열린 마커는 markerfacecolor="white" 또는 facecolors="white"로 만듭니다.
#
# - 범례 위치
#   loc은 범례 자체의 어느 모서리를 기준점에 맞출지 정합니다.
#   bbox_to_anchor=(x, y)는 축 또는 Figure의 0-1 상대좌표입니다.
#   예: loc="lower right", bbox_to_anchor=(1.0, 1.02)는
#   범례 오른쪽 아래를 축 오른쪽 위보다 2% 높은 곳에 둡니다.
#   ncol=2는 항목을 두 열로 배치합니다.
#
# - 글자와 주석 위치
#   transform=ax.transAxes가 있으면 x, y는 축 내부 0-1 상대좌표입니다.
#   transform이 없으면 x, y는 실제 데이터 단위입니다.
#   ha는 수평 정렬(left/center/right), va는 수직 정렬(top/center/bottom)입니다.
#   같은 줄을 맞추려면 y값과 va를 동일하게 유지하십시오.
#
# - 패널 기호
#   panel_title(ax, "(a)") 또는 panel_title(ax, "(a)", "짧은 제목")
#   패널 기호는 데이터 영역 밖의 전용 제목 줄에 정렬됩니다.
#   제목과 그래프 사이 간격은 panel_title() 안의 pad로 한 번에 조절합니다.
#
# - 저장 형식
#   PNG_DPI는 PNG 해상도입니다. 1200은 최종 제출용이고,
#   수정 중 빠른 확인만 할 때는 300으로 낮춘 뒤 최종 실행 전에 1200으로 되돌립니다.
#   SVG 글자를 편집하려면 svg.fonttype = "none"을 그대로 유지해야 합니다.
#
# - 겹침 검사
#   저장 전에 check_text_overlaps()가 축 제목, 눈금, 범례와 직접표기를 비교합니다.
#   경고가 나오면 글자 크기를 먼저 줄이기보다
#   ① 불필요한 주석 삭제 → ② 위치 이동 → ③ 패널 간격/높이 확대 순서로 수정하십시오.
#   글자를 7 pt 아래로 줄여 억지로 맞추는 방법은 최종 인쇄 가독성이 나빠집니다.
#
# [안전한 수정 순서]
#
#   1. PNG_DPI를 임시로 300으로 낮춥니다.
#   2. 수정하려는 Figure 함수의 figsize와 GridSpec 여백을 조절합니다.
#   3. 축 범위, 범례, 직접표기 위치를 조절합니다.
#   4. 코드를 실행하고 PNG를 실제 13.5 cm 폭에 놓아 확인합니다.
#   5. 자동 겹침 경고가 0인지 확인합니다.
#   6. PNG_DPI를 1200으로 되돌리고 최종 PNG/SVG를 생성합니다.
#
# =============================================================================

from __future__ import annotations

# 파일 경로를 안전하게 다루는 표준 모듈입니다.
from pathlib import Path
# 글자 경계 상자의 모든 쌍을 비교하는 표준 도구입니다.
from itertools import combinations

# 수치 배열과 통계 계산에 사용합니다.
import numpy as np
# CSV 입력과 조건별 집계에 사용합니다.
import pandas as pd

# 화면이 없는 환경에서 파일을 생성하도록 백엔드를 먼저 지정합니다.
import matplotlib
matplotlib.use("Agg")

# 실제 Figure, 축, 선과 글자를 그리는 인터페이스입니다.
import matplotlib.pyplot as plt
# 원자구의 기본색을 밝게/어둡게 바꾸어 벡터 명암을 만드는 데 사용합니다.
from matplotlib import colors as mcolors
# 원자 모식도와 화살표에 사용하는 도형입니다.
from matplotlib.patches import Circle, FancyArrowPatch
# 공통 범례용 가상 선을 만드는 객체입니다.
from matplotlib.lines import Line2D


# =============================================================================
# 1. 사용자가 자주 바꾸는 전역 설정
# =============================================================================

# 계산 결과 CSV가 있는 프로젝트 폴더입니다.
# 다른 컴퓨터에서 실행할 때 가장 먼저 바꿔야 하는 경로입니다.
# 이 폴더 바로 아래에 octa_relax_reanalysis_omat.csv와 neb_omat.csv가 있어야 하고,
# MD 요약은 DATA_DIR / "logs_omat" / "diff_bulk_DB_omat.csv"에 있어야 합니다.
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
# 새 Figure를 저장할 폴더입니다. 폴더가 없어도 save_figure()가 자동 생성합니다.
# Path(__file__).resolve().parent는 이 Python 파일이 실제로 놓인 폴더를 뜻합니다.
# 따라서 코드를 다른 폴더로 옮겨도 그 옆의 IJHE_figures_v12 폴더에 자동 저장됩니다.
# 완전히 다른 위치에 저장하고 싶으면 아래 한 줄 전체를 Path(r"원하는 절대경로")로 바꾸십시오.
# 동일한 파일명이 있으면 새 결과로 덮어쓰므로, 이전 판본을 보존하려면 폴더명을 바꾸십시오.
OUTPUT_DIR = Path(__file__).resolve().parent / "IJHE_figures_v12"

# Fig. 1에서 사용할 실제 완화 구조입니다. 316L 무작위 합금에서 H의 완화된
# 최근접 껍질이 Fe3Cr3이고 E_H=-0.1084 eV인 대표 Cr-rich 자리입니다.
# 다른 자리를 보고 싶으면 파일명만 같은 규칙(material_bseed_sindex.npz)으로 바꾸십시오.
REPRESENTATIVE_STRUCTURE_FILE = (
    DATA_DIR / "mace_omat" / "relaxed_structures" / "sus_316l_b720021_s21.npz"
)

# Elsevier 전폭(two-column) Figure의 공식 목표 폭은 190 mm입니다.
# IJHE 최종 조판에서 전폭으로 사용할 Fig. 1-4는 모두 이 폭으로 생성합니다.
# Word 원고에서는 페이지 여백 때문에 약 165 mm로 축소되지만, 제출하는 원본 SVG/PNG는
# 190 mm를 유지해야 편집부가 다시 배치해도 선과 글자가 흐려지지 않습니다.
FULL_WIDTH_CM = 19.0
# PNG 선화의 출력 해상도입니다.
# 1200 dpi는 최종 제출용입니다. 반복 수정 중에는 300으로 낮추면 저장 시간이 줄어듭니다.
PNG_DPI = 1200

# 눈금 숫자와 일반 본문의 기본 크기(pt)입니다.
# 이 값을 바꾸면 모든 축 눈금과 지정하지 않은 글자가 함께 바뀝니다.
FONT_BASE = 8.2
# x축·y축 제목 크기(pt)입니다. 물리량 이름과 단위가 여기에 해당합니다.
FONT_AXIS = 8.7
# 범례 글자 크기(pt)입니다. 최종 폭에서 7 pt보다 작게 내리지 않는 것을 권합니다.
FONT_LEGEND = 7.8
# (a), (b)와 패널 짧은 제목의 크기(pt)입니다.
FONT_PANEL = 9.2
# 데이터 점 옆 숫자, 모식도 설명과 회색 보조문구 크기(pt)입니다.
FONT_NOTE = 7.5

# 주 데이터 선의 굵기입니다. 0.85 pt는 약 0.3 mm입니다.
# plot, errorbar, hlines의 주요 데이터 선을 한꺼번에 굵게/얇게 할 때 수정합니다.
LINE_MAIN = 0.85
# 축선, 격자, 기준선, 연결선과 오차막대의 굵기입니다.
# LINE_MAIN보다 작게 유지해야 데이터가 구조선보다 먼저 보입니다.
LINE_AUX = 0.43
# plot/errorbar에서 사용하는 데이터 마커 지름(pt)입니다.
# scatter는 별도로 s=값을 쓰므로 이 상수의 영향을 받지 않는 곳도 있습니다.
MARKER_SIZE = 4.0

# 색과 마커를 함께 구분하므로 흑백 출력에서도 계열을 식별할 수 있습니다.
# 오른쪽의 "#RRGGBB" 값을 바꾸면 해당 이름을 사용하는 모든 Figure가 함께 바뀝니다.
# blue=fcc/DFT/Ni, vermillion=bcc/Cr, green=제2 uMLIP/317,
# orange=316L, purple=Mo 또는 census 계층, gray=보조정보로 역할을 고정했습니다.
COLORS = {
    "blue": "#0072B2",       # fcc, DFT, Ni처럼 주요 비교계열에 쓰는 파랑입니다.
    "vermillion": "#D55E00", # bcc와 Cr 계열에 쓰는 주홍색입니다.
    "green": "#009E73",      # 317 또는 보조 모델에 쓰는 청록색입니다.
    "orange": "#E69F00",     # 316L 분포에 쓰는 주황색입니다.
    "purple": "#7B61A8",     # Mo 위치 및 증거계층에 쓰는 보라색입니다.
    "gray": "#666666",       # 보조 설명, 기준 정보와 비강조 계열입니다.
    "light_gray": "#D9D9D9", # 격자와 연결선처럼 뒤에 놓이는 구조색입니다.
    "black": "#111111",      # 축선, 기준선과 본문 글자에 쓰는 거의 검정색입니다.
}

# SVG 안의 글자를 윤곽선이 아닌 편집 가능한 텍스트로 남깁니다.
matplotlib.rcParams["svg.fonttype"] = "none"


# =============================================================================
# 2. 공통 도구
# =============================================================================

def cm_to_inch(value_cm: float) -> float:
    """센티미터를 Matplotlib의 inch 단위로 바꿉니다.

    Matplotlib의 figsize는 inch만 받기 때문에 모든 Figure의 폭과 높이를
    cm로 읽기 쉽게 작성한 뒤 이 함수로 변환합니다. 이 함수 자체는 수정하지 않습니다.
    """
    return value_cm / 2.54


def configure_matplotlib() -> None:
    """모든 Figure에 같은 서체, 눈금과 저장 설정을 적용합니다.

    아래 사전은 전역 기본값입니다. 개별 ax.plot()이나 ax.text()에 같은 항목을
    직접 지정하면 개별 지정값이 우선합니다.
    """
    plt.rcParams.update(
        {
            "font.family": "Arial",          # IJHE/Elsevier 권장 서체 중 하나인 Arial입니다.
            "font.size": FONT_BASE,          # 별도 크기를 지정하지 않은 모든 글자의 기본값입니다.
            "axes.labelsize": FONT_AXIS,     # x/y축 제목의 기본 크기입니다.
            "axes.titlesize": FONT_PANEL,    # 패널 기호와 패널 제목의 기본 크기입니다.
            "legend.fontsize": FONT_LEGEND,  # 범례 항목의 기본 크기입니다.
            "xtick.labelsize": FONT_BASE,    # x축 눈금 숫자의 크기입니다.
            "ytick.labelsize": FONT_BASE,    # y축 눈금 숫자의 크기입니다.
            "axes.linewidth": LINE_AUX,      # 왼쪽·아래쪽 축 테두리의 기본 굵기입니다.
            "xtick.major.width": LINE_AUX,   # x축 큰 눈금선의 굵기입니다.
            "ytick.major.width": LINE_AUX,   # y축 큰 눈금선의 굵기입니다.
            "xtick.major.size": 2.5,         # x축 큰 눈금선의 길이(pt)입니다.
            "ytick.major.size": 2.5,         # y축 큰 눈금선의 길이(pt)입니다.
            "xtick.direction": "out",        # x축 눈금을 데이터 밖으로 향하게 합니다.
            "ytick.direction": "out",        # y축 눈금을 데이터 밖으로 향하게 합니다.
            "figure.facecolor": "white",     # Figure 전체 배경색입니다.
            "axes.facecolor": "white",       # 각 그래프 데이터 영역의 배경색입니다.
            "savefig.facecolor": "white",    # PNG/SVG 저장 시 배경색입니다.
            "mathtext.rm": "Arial",          # 수식 안의 로마체 서체입니다.
            "mathtext.it": "Arial:italic",   # 수식 변수의 이탤릭체 서체입니다.
            "mathtext.bf": "Arial:bold",     # 수식 안 굵은 글자의 서체입니다.
        }
    )


def load_representative_atomic_environment() -> dict[str, np.ndarray]:
    """Fig. 1용 실제 완화 원자구조를 읽고 H 중심의 주기경계 좌표로 바꿉니다.

    NPZ에 저장된 좌표는 셀의 절대 Cartesian 좌표입니다. H가 셀 경계 가까이에 있으면
    이웃 원자가 반대편에 보일 수 있으므로 x-y 방향에 minimum-image convention을
    적용합니다. slab의 z축에는 진공층이 있으므로 z방향은 접지 않습니다.

    반환값의 ``relative_positions``는 H를 원점으로 본 216개 금속 좌표이고,
    ``near_indices``는 실제 완화 뒤 최근접 금속 6개의 원래 인덱스입니다.
    """
    if not REPRESENTATIVE_STRUCTURE_FILE.exists():
        raise FileNotFoundError(
            f"3D 대표 구조 파일이 없습니다: {REPRESENTATIVE_STRUCTURE_FILE}"
        )
    with np.load(REPRESENTATIVE_STRUCTURE_FILE, allow_pickle=True) as data:
        # slabH_pos의 마지막 행은 H이지만, 금속 좌표와 H 좌표를 명시적으로 분리해
        # symbols(216개)와 길이가 정확히 맞도록 합니다.
        metal_positions = np.asarray(data["slabH_pos"][:-1], dtype=float)
        h_position = np.asarray(data["h_pos_final"], dtype=float)
        cell = np.asarray(data["cell"], dtype=float)
        symbols = np.asarray(data["symbols"], dtype=str)
        near_indices = np.asarray(data["near_idx"], dtype=int)

    relative = metal_positions - h_position
    # 행벡터 convention에서 Cartesian = fractional @ cell이므로 역행렬을 오른쪽에 곱합니다.
    fractional = relative @ np.linalg.inv(cell)
    fractional[:, :2] -= np.round(fractional[:, :2])
    relative = fractional @ cell
    return {
        "relative_positions": relative,
        "symbols": symbols,
        "near_indices": near_indices,
    }


def _mix_color(color: str, target: str, fraction: float) -> tuple[float, float, float]:
    """원자구의 기본색을 흰색 또는 검정과 섞어 명암 RGB를 만듭니다.

    ``fraction=0``이면 원래 색, ``fraction=1``이면 target 색입니다. 원자구 외곽은
    검정 쪽으로 25%, 하이라이트는 흰색 쪽으로 70% 섞어 한 개의 평면 원을 구처럼
    보이게 합니다. 반환값은 Matplotlib이 바로 사용할 수 있는 0-1 RGB 튜플입니다.
    """
    base_rgb = np.asarray(mcolors.to_rgb(color), dtype=float)
    target_rgb = np.asarray(mcolors.to_rgb(target), dtype=float)
    return tuple((1.0 - fraction) * base_rgb + fraction * target_rgb)


def _project_3d(
    positions: np.ndarray,
    azimuth_deg: float,
    elevation_deg: float,
) -> np.ndarray:
    """3D 좌표를 고정 카메라의 직교투영 좌표(x, y, depth)로 변환합니다.

    azimuth는 z축 둘레의 회전, elevation은 화면 수평선 위 카메라 높이입니다.
    세 구조를 비교할 때 두 값을 같게 유지해야 원자 위치 차이가 카메라 차이로
    오해되지 않습니다. 원근투영 대신 직교투영을 사용해 원자 간 거리비가 유지됩니다.
    """
    azimuth = np.deg2rad(azimuth_deg)
    elevation = np.deg2rad(elevation_deg)
    rotate_z = np.array(
        [
            [np.cos(azimuth), -np.sin(azimuth), 0.0],
            [np.sin(azimuth), np.cos(azimuth), 0.0],
            [0.0, 0.0, 1.0],
        ]
    )
    rotate_x = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, np.cos(elevation), -np.sin(elevation)],
            [0.0, np.sin(elevation), np.cos(elevation)],
        ]
    )
    return np.asarray(positions, dtype=float) @ (rotate_x @ rotate_z).T


def draw_projected_structure(
    ax,
    positions: np.ndarray,
    symbols: np.ndarray,
    *,
    center: tuple[float, float],
    size: float,
    atom_radius: float,
    bonds: list[tuple[int, int]] | None = None,
    azimuth_deg: float = -42.0,
    elevation_deg: float = 24.0,
    alpha: np.ndarray | None = None,
    label_h: bool = True,
) -> None:
    """3D 원자좌표를 명암이 있는 벡터 ball-and-stick 그림으로 그립니다.

    수정 요령
    ---------
    - ``center=(x, y)``: 해당 축 좌표에서 구조 전체의 중심 위치입니다.
    - ``size``: 투영된 구조의 최대 폭 또는 높이입니다. 원자 크기는 바꾸지 않습니다.
    - ``atom_radius``: 구의 반지름입니다. 작은 구조는 크게, 많은 원자는 작게 둡니다.
    - ``azimuth_deg``/``elevation_deg``: 카메라 방향입니다. 비교 패널은 동일하게 유지합니다.
    - ``bonds``: 연결할 원자 인덱스 쌍입니다. 실제 화학결합을 뜻하기보다 H의 배위와
      이동경로를 읽기 위한 시각적 연결선이므로, 필요한 연결만 선택합니다.
    - ``alpha``: 원자별 불투명도입니다. 먼 배경 원자를 0.35-0.55로 낮추면 중심환경이
      먼저 보입니다. 지정하지 않으면 모든 원자가 완전 불투명합니다.
    """
    positions = np.asarray(positions, dtype=float)
    symbols = np.asarray(symbols, dtype=str)
    projected = _project_3d(positions, azimuth_deg, elevation_deg)
    # 구조 중심을 원점으로 맞춘 뒤 x-y 범위 중 큰 쪽이 정확히 size가 되도록 정규화합니다.
    projected[:, :2] -= 0.5 * (
        projected[:, :2].max(axis=0) + projected[:, :2].min(axis=0)
    )
    span = max(float(np.ptp(projected[:, 0])), float(np.ptp(projected[:, 1])), 1e-9)
    projected[:, :2] *= size / span
    projected[:, 0] += center[0]
    projected[:, 1] += center[1]
    if alpha is None:
        alpha = np.ones(len(symbols), dtype=float)
    else:
        alpha = np.asarray(alpha, dtype=float)

    element_colors = {
        "Fe": "#B7B7B7",
        "Cr": COLORS["vermillion"],
        "Ni": COLORS["blue"],
        "Mo": COLORS["purple"],
        "H": "#F7F7F7",
    }

    # 연결선은 구보다 먼저 그려 구 안으로 자연스럽게 들어가게 합니다.
    if bonds:
        depth_min = float(projected[:, 2].min())
        depth_span = max(float(np.ptp(projected[:, 2])), 1e-9)
        for first, second in bonds:
            bond_depth = 0.5 * (projected[first, 2] + projected[second, 2])
            bond_tone = 0.55 + 0.30 * (bond_depth - depth_min) / depth_span
            ax.plot(
                projected[[first, second], 0],
                projected[[first, second], 1],
                color=(bond_tone, bond_tone, bond_tone),
                linewidth=0.72,
                solid_capstyle="round",
                zorder=1,
            )

    # 뒤쪽 원자부터 그리면 앞쪽 구가 뒤쪽 구와 연결선을 올바르게 가립니다.
    order = np.argsort(projected[:, 2])
    depth_min = float(projected[:, 2].min())
    depth_span = max(float(np.ptp(projected[:, 2])), 1e-9)
    for draw_order, atom_index in enumerate(order):
        x_value, y_value, depth = projected[atom_index]
        symbol = symbols[atom_index]
        base_color = element_colors.get(symbol, COLORS["gray"])
        depth_fraction = (depth - depth_min) / depth_span
        # 앞쪽 원자를 최대 10% 크게 그려 겹침 순서와 깊이를 동시에 읽게 합니다.
        radius = atom_radius * (0.92 + 0.16 * depth_fraction)
        opacity = float(alpha[atom_index])
        zorder = 3 + draw_order
        # 부드러운 바닥 그림자입니다. 구 중심에서 오른쪽 아래로 0.16r 이동합니다.
        ax.add_patch(
            Circle(
                (x_value + 0.16 * radius, y_value - 0.16 * radius),
                1.02 * radius,
                facecolor="#777777",
                edgecolor="none",
                alpha=0.16 * opacity,
                zorder=zorder,
            )
        )
        # 어두운 외곽 원과 조금 작은 본색 원을 겹쳐 얇은 입체 테두리를 만듭니다.
        ax.add_patch(
            Circle(
                (x_value, y_value),
                radius,
                facecolor=_mix_color(base_color, "#000000", 0.24),
                edgecolor="none",
                alpha=opacity,
                zorder=zorder + 0.1,
            )
        )
        ax.add_patch(
            Circle(
                (x_value - 0.05 * radius, y_value + 0.05 * radius),
                0.88 * radius,
                facecolor=base_color,
                edgecolor="none",
                alpha=opacity,
                zorder=zorder + 0.2,
            )
        )
        # 왼쪽 위의 작은 밝은 원이 광원의 방향을 통일합니다. SVG에서도 벡터로 남습니다.
        ax.add_patch(
            Circle(
                (x_value - 0.30 * radius, y_value + 0.32 * radius),
                0.24 * radius,
                facecolor=_mix_color(base_color, "#FFFFFF", 0.82),
                edgecolor="none",
                alpha=0.78 * opacity,
                zorder=zorder + 0.3,
            )
        )
        if symbol == "H" and label_h and radius >= 0.065:
            ax.text(
                x_value,
                y_value,
                "H",
                ha="center",
                va="center",
                fontsize=5.4,
                color=COLORS["black"],
                zorder=zorder + 0.5,
            )


def style_axis(ax, grid_axis: str | None = None) -> None:
    """위·오른쪽 축선을 지우고 필요한 방향에만 옅은 격자를 넣습니다.

    grid_axis=None이면 격자가 없고, "x"이면 세로 격자, "y"이면 가로 격자입니다.
    두 방향 격자가 모두 필요하면 호출부에서 ax.grid()를 별도로 사용하십시오.
    """
    # 상단과 오른쪽 축선은 지워서 IJHE의 재료계산 논문에서 흔한 열린 축 형태를 만듭니다.
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    # 왼쪽과 아래쪽 축선만 검정에 가까운 색과 보조 굵기로 통일합니다.
    for side in ("left", "bottom"):
        ax.spines[side].set_color(COLORS["black"])
        ax.spines[side].set_linewidth(LINE_AUX)
    # pad는 눈금선과 눈금 숫자 사이 거리(pt)입니다. 숫자가 축에 붙으면 키우십시오.
    ax.tick_params(pad=3.0)
    if grid_axis is not None:
        ax.grid(
            axis=grid_axis,                  # "x"는 세로, "y"는 가로 격자를 뜻합니다.
            color=COLORS["light_gray"],      # 데이터보다 연한 중성 회색입니다.
            linewidth=LINE_AUX,              # 축선과 같은 얇은 굵기입니다.
            linestyle="-",                   # 격자는 산만하지 않은 실선입니다.
            alpha=0.65,                      # 0은 투명, 1은 불투명입니다.
            zorder=0,                        # 데이터보다 뒤에 그립니다.
        )
        # 명시적으로 격자를 데이터 뒤쪽에 고정합니다.
        ax.set_axisbelow(True)


def clustered_bootstrap_se(
    frame: pd.DataFrame,
    value_column: str = "E_H",
    bootstrap_count: int = 20000,
    seed: int = 20260824,
) -> float:
    """랜덤 합금 셀을 군집으로 재표집해 평균의 표준오차를 계산합니다.

    같은 ``material``-``batch_seed`` 셀에서 나온 여러 H 자리는 서로 독립이 아닐 수
    있습니다. 따라서 자리를 한 개씩 재표집하지 않고, 한 셀에 속한 자리 묶음을 통째로
    뽑습니다. ``bootstrap_count``를 키우면 값은 더 안정되지만 Figure 생성 시간이
    늘어납니다. ``seed``를 바꾸면 부트스트랩 표본만 바뀌며 원자료는 바뀌지 않습니다.
    """
    if frame.empty:
        return float("nan")
    groups = [
        part[value_column].to_numpy(dtype=float)
        for _, part in frame.groupby(["material", "batch_seed"], sort=True)
    ]
    if len(groups) < 2:
        return float(pd.Series(frame[value_column]).sem())
    rng = np.random.default_rng(seed)
    means = np.empty(bootstrap_count, dtype=float)
    group_count = len(groups)
    for index in range(bootstrap_count):
        selected = rng.integers(0, group_count, group_count)
        means[index] = np.concatenate([groups[item] for item in selected]).mean()
    return float(means.std(ddof=1))


def panel_title(ax, label: str, heading: str | None = None) -> None:
    """패널 기호를 데이터 안이 아닌 축 위 전용 제목 줄에 정렬합니다.

    label에는 "(a)"처럼 패널 기호를, heading에는 필요한 경우에만 짧은 제목을 넣습니다.
    loc="left"를 유지하면 같은 행의 패널 기호가 각 축 왼쪽 경계에 맞춰집니다.
    pad를 키우면 제목과 데이터 영역 사이가 벌어지고, 줄이면 가까워집니다.
    """
    text = label if heading is None else f"{label}  {heading}"
    ax.set_title(
        text,
        loc="left",                  # 제목을 각 패널의 왼쪽 축선에 맞춥니다.
        pad=7.0,                     # 제목과 데이터 영역 사이 거리(pt)입니다.
        fontsize=FONT_PANEL,         # 전역 패널 글자 크기를 사용합니다.
        fontweight="bold",           # 패널 기호가 본문 축 글자보다 분명하게 보이게 합니다.
        color=COLORS["black"],       # 데이터 계열색과 경쟁하지 않는 중성색입니다.
    )


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """자리 census, NEB와 MD 자료를 읽고 필수 열을 확인합니다.

    수정 요령
    ---------
    - CSV 파일명이나 폴더가 바뀌면 바로 아래의 site_file, neb_file, md_file만 고칩니다.
    - 그래프에 새 변수를 추가하면 requirements의 필수 열 목록에도 그 열 이름을 넣습니다.
      그러면 잘못된 CSV를 사용했을 때 빈 그림 대신 명확한 오류가 먼저 발생합니다.
    - 반환 순서는 sites, neb, md입니다. 이 순서를 바꾸면 main()의 변수 순서도 같이 바꿔야 합니다.
    """
    # 각 경로는 위에서 지정한 DATA_DIR를 기준으로 만듭니다. 절대경로를 여기 반복하지 않습니다.
    site_file = DATA_DIR / "mace_omat" / "census" / "octa_relax_reanalysis_omat.csv"
    neb_file = DATA_DIR / "mace_omat" / "neb" / "neb_omat.csv"
    md_file = DATA_DIR / "md" / "summary" / "diff_bulk_DB_omat.csv"
    # 실제 읽기 전에 세 파일이 모두 있는지 검사합니다. 없으면 어느 파일인지 즉시 표시합니다.
    for path in (site_file, neb_file, md_file):
        if not path.exists():
            raise FileNotFoundError(f"필수 데이터 파일이 없습니다: {path}")

    # pandas DataFrame으로 읽습니다. CSV의 첫 행은 반드시 열 이름이어야 합니다.
    sites = pd.read_csv(site_file)
    neb = pd.read_csv(neb_file)
    md = pd.read_csv(md_file)
    # Material 문자열 안의 T298, T400 같은 표기에서 숫자만 뽑아 정수 온도 열 T를 만듭니다.
    # 파일에 이미 T 열이 있어도 이 문장이 Material 표기를 기준으로 다시 생성합니다.
    md["T"] = md["Material"].str.extract(r"T(\d+)")[0].astype(int)

    # 각 그림이 실제로 사용하는 열입니다. 새 축이나 새 통계를 넣을 때 해당 열을 추가하십시오.
    requirements = (
        ("site census", sites, {"material", "batch_seed", "E_H", "Cr6r", "Ni6r", "Mo6r"}),
        ("NEB", neb, {"system", "e_rel", "barrier"}),
        ("MD", md, {"Lattice", "T", "Seed", "MSD_Ang2", "cage_frac"}),
    )
    for name, frame, required in requirements:
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"{name} CSV에서 열이 누락되었습니다: {sorted(missing)}")
    return sites, neb, md


def parse_energy_path(neb: pd.DataFrame, system: str) -> np.ndarray:
    """NEB CSV의 세로막대 구분 문자열을 실수 배열로 바꿉니다.

    예를 들어 ``0.0|0.1|0.2``를 [0.0, 0.1, 0.2]로 바꿉니다.
    system에는 CSV의 system 열에 실제로 존재하는 값(fcc_full, bcc 등)을 넣어야 합니다.
    NEB 이미지 수가 달라도 뒤의 반응좌표는 0-1로 자동 정규화되므로 이 함수는 그대로 둡니다.
    """
    # 조건과 일치하는 행에서 e_rel 문자열 하나를 가져옵니다.
    encoded = str(neb.loc[neb["system"] == system, "e_rel"].iloc[0])
    # 세로막대로 나눈 각각을 float로 바꾼 뒤 NumPy 배열로 반환합니다.
    return np.asarray([float(value) for value in encoded.split("|")])


def load_md_time_series() -> pd.DataFrame:
    """24개 MD 체크포인트에서 시간분해 MSD를 긴 형식 표로 읽습니다.

    Figure 4(c)는 최종 MSD 한 점만 비교하지 않고, 각 seed의 0-50 ps 궤적을
    직접 보여줍니다. 체크포인트마다 ``msd_series`` 길이, 기록 간격과 시간 간격이
    함께 저장되어 있으므로 아래 계산은 파일명이 아니라 메타데이터를 사용합니다.

    반환 열
    -------
    lattice : ``fcc`` 또는 ``bcc``
    T       : 목표 온도(K)
    seed    : 독립 초기속도 seed
    time_ps : 생산 MD 시작 뒤 경과시간(ps)
    msd     : 초기 H 위치 기준 제곱변위(Å²)

    수정 요령
    ---------
    - 체크포인트 폴더를 옮기면 ``checkpoint_dir`` 한 줄만 수정하십시오.
    - 출력 간격을 바꾸어 새 계산을 해도 ``record_interval``과 ``timestep_fs``를
      파일에서 읽기 때문에 시간축은 자동으로 맞습니다.
    - 특정 seed를 제외해야 한다면 rows에 추가하기 전 ``if`` 조건을 넣으십시오.
    """
    # 24개 pure-Fe bulk MD 체크포인트가 저장된 폴더입니다.
    checkpoint_dir = DATA_DIR / "md" / "time_series"
    if not checkpoint_dir.exists():
        raise FileNotFoundError(f"MD 체크포인트 폴더가 없습니다: {checkpoint_dir}")

    # 각 npz를 한 행씩 확장해 이어 붙일 목록입니다. 반복문 안에서 DataFrame을
    # 계속 concat하는 것보다 목록을 한 번에 합치는 편이 빠르고 단순합니다.
    rows: list[pd.DataFrame] = []
    for checkpoint in sorted(checkpoint_dir.glob("*.npz")):
        # allow_pickle=True는 저장된 문자열 스칼라를 안전하게 읽기 위해 필요합니다.
        with np.load(checkpoint, allow_pickle=True) as data:
            lattice = str(data["lattice"].item())
            temperature = int(round(float(data["T_target"].item())))
            seed = int(data["seed"].item())
            msd = np.asarray(data["msd_series"], dtype=float)
            record_interval = int(data["record_interval"].item())
            timestep_fs = float(data["timestep_fs"].item())

        # 첫 MSD 기록은 record_interval step 뒤의 값이므로 1부터 시작합니다.
        # fs를 ps로 바꾸기 위해 1000으로 나눕니다.
        time_ps = (
            np.arange(1, len(msd) + 1, dtype=float)
            * record_interval
            * timestep_fs
            / 1000.0
        )
        rows.append(
            pd.DataFrame(
                {
                    "lattice": lattice,
                    "T": temperature,
                    "seed": seed,
                    "time_ps": time_ps,
                    "msd": msd,
                }
            )
        )

    if not rows:
        raise FileNotFoundError(f"MD 체크포인트 npz가 없습니다: {checkpoint_dir}")
    return pd.concat(rows, ignore_index=True)


def _overlap_fraction(box_a, box_b) -> float:
    """두 글자 경계 상자의 겹친 비율을 계산합니다.

    작은 글자 상자를 분모로 사용하므로, 짧은 레이블이 긴 레이블 안에 묻히는 경우를
    민감하게 잡을 수 있습니다. 반환값 0은 겹치지 않음, 1은 작은 상자가 완전히 덮임입니다.
    """
    # 두 상자의 교집합 왼쪽·아래·오른쪽·위 좌표를 화면 픽셀 단위로 구합니다.
    x0 = max(box_a.x0, box_b.x0)
    y0 = max(box_a.y0, box_b.y0)
    x1 = min(box_a.x1, box_b.x1)
    y1 = min(box_a.y1, box_b.y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    intersection = (x1 - x0) * (y1 - y0)
    smaller = min(box_a.width * box_a.height, box_b.width * box_b.height)
    return intersection / smaller if smaller > 0 else 0.0


def check_text_overlaps(fig, figure_name: str, threshold: float = 0.22) -> list[str]:
    """축·눈금·범례·주석을 패널 사이까지 포함해 자동 검사합니다.

    threshold=0.22는 작은 글자 상자의 22% 이상이 다른 글자와 겹치면 경고한다는 뜻입니다.
    값을 낮추면 더 엄격해져 사소한 접촉도 경고하고, 높이면 큰 겹침만 경고합니다.
    데이터 선·점과 직접표기의 겹침은 ``check_text_data_overlaps()``가 별도로 검사합니다.
    자동검사는 보조 수단이므로 최종 PNG도 반드시 눈으로 확인하십시오.
    """
    # Matplotlib은 실제로 한 번 그린 뒤에야 글자 크기와 위치를 알 수 있습니다.
    fig.canvas.draw()
    # renderer는 글자 경계상자를 계산하고, figure_box는 저장될 전체 그림 경계입니다.
    renderer = fig.canvas.get_renderer()
    figure_box = fig.bbox
    warnings_found: list[str] = []
    artists = []
    # Text 객체가 어느 패널에 속하는지 명시적으로 기록합니다. Matplotlib 버전에
    # 따라 눈금 Text의 ``artist.axes``가 None인 경우가 있어 속성만 믿지 않습니다.
    owner_by_id: dict[int, object | None] = {}
    # 눈금 글자는 축 끝에서 약간 돌출되는 것이 정상이라 경계 이탈 판정에서는 제외합니다.
    tick_artist_ids: set[int] = set()
    # 축 제목과 자기 축의 눈금은 Matplotlib이 정해진 간격으로 배치합니다. 두 경계상자는
    # 회전된 y축 제목의 모서리에서 일부 포개질 수 있지만 실제 글자 획은 겹치지 않으므로,
    # 이 정상 조합을 일반 주석 충돌과 구분하기 위해 ID를 따로 기록합니다.
    axis_label_ids: set[int] = set()

    # Figure 전체 글자와 Figure-level 범례를 수집합니다.
    figure_texts = [text for text in fig.texts if text.get_visible() and text.get_text().strip()]
    artists.extend(figure_texts)
    owner_by_id.update({id(text): None for text in figure_texts})
    for legend in fig.legends:
        legend_texts = list(legend.get_texts())
        artists.extend(legend_texts)
        owner_by_id.update({id(text): None for text in legend_texts})

    # 모든 축의 제목, 레이블, 눈금, 주석과 범례를 수집합니다.
    for ax in fig.axes:
        x_tick_labels = list(ax.get_xticklabels())
        y_tick_labels = list(ax.get_yticklabels())
        tick_artist_ids.update(id(artist) for artist in x_tick_labels + y_tick_labels)
        axis_label_ids.update((id(ax.xaxis.label), id(ax.yaxis.label)))
        candidates = [
            ax.title,
            getattr(ax, "_left_title", None),
            getattr(ax, "_right_title", None),
            ax.xaxis.label,
            ax.yaxis.label,
            *x_tick_labels,
            *y_tick_labels,
            *ax.texts,
        ]
        legend = ax.get_legend()
        if legend is not None:
            candidates.extend(legend.get_texts())
        for artist in candidates:
            if artist is None:
                continue
            if artist.get_visible() and artist.get_text().strip():
                artists.append(artist)
                owner_by_id[id(artist)] = ax

    # 같은 Artist가 여러 목록에 들어간 경우 한 번만 검사합니다.
    unique_artists = list(dict.fromkeys(artists))
    boxed = []
    for artist in unique_artists:
        # expanded의 1.015와 1.04는 각각 가로·세로 안전 여백입니다.
        # 글자가 거의 닿는 경우까지 잡고 싶으면 이 값을 조금 키우십시오.
        box = artist.get_window_extent(renderer=renderer).expanded(1.015, 1.04)
        # artist.axes는 이 글자가 속한 데이터 축입니다. Figure-level 문자는 None입니다.
        # 이 소유 정보를 보관하면 서로 다른 패널의 먼 눈금이 수치상 겹친 것으로
        # 오인되는 경우와 같은 패널 내부의 실제 겹침을 다른 기준으로 검사할 수 있습니다.
        boxed.append(
            (artist, artist.get_text().replace("\n", " / "), box, owner_by_id.get(id(artist)))
        )
        # 저장 영역 밖으로 잘린 글자도 별도 경고합니다.
        if id(artist) not in tick_artist_ids and (
            box.x0 < figure_box.x0 - 1
            or box.y0 < figure_box.y0 - 1
            or box.x1 > figure_box.x1 + 1
            or box.y1 > figure_box.y1 + 1
        ):
            warnings_found.append(f"{figure_name}: '{artist.get_text()}'가 Figure 경계를 벗어남")

    # 서로 다른 패널을 포함해 모든 글자 쌍을 비교합니다.
    for (artist_a, text_a, box_a, owner_a), (artist_b, text_b, box_b, owner_b) in combinations(boxed, 2):
        # 자기 축 제목과 자기 축 눈금의 경계상자 접촉은 정상적인 축 조판입니다. 반면
        # 다른 패널의 눈금이나 사용자가 넣은 직접주석은 아래의 일반 충돌 검사에 남깁니다.
        if owner_a is owner_b and owner_a is not None and (
            (id(artist_a) in axis_label_ids and id(artist_b) in tick_artist_ids)
            or (id(artist_b) in axis_label_ids and id(artist_a) in tick_artist_ids)
        ):
            continue
        fraction = _overlap_fraction(box_a, box_b)
        # 같은 패널 내부는 22% 기준을 유지합니다. 서로 다른 패널의 축 제목/끝눈금은
        # bounding box가 약간 포개져도 실제로는 흰 패널 간격으로 분리되어 보이는 경우가
        # 많으므로 80% 이상인 심각한 충돌만 경고합니다. Figure-level 문자는 원래 기준입니다.
        pair_threshold = (
            0.80
            if owner_a is not None and owner_b is not None and owner_a is not owner_b
            else threshold
        )
        if fraction >= pair_threshold:
            warnings_found.append(
                f"{figure_name}: '{text_a}' / '{text_b}' 겹침 {fraction:.0%}"
            )
    return warnings_found


def check_text_data_overlaps(fig, figure_name: str) -> list[str]:
    """그래프 내부의 직접표기·범례가 데이터 선이나 점을 덮는지 검사합니다.

    축 제목·눈금·패널 제목은 데이터 영역 밖에 있으므로 검사 대상에서 제외합니다.
    ``ax.text()``, ``ax.annotate()``와 축 내부 범례만 확인합니다. 선은 Matplotlib Path의
    실제 화면 좌표로, scatter 점은 화면상의 중심 좌표로 비교하므로 로그축도 처리됩니다.
    Figure 1과 Figure 3(c)처럼 축을 끈 모식도는 의도적으로 제외합니다.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    warnings_found: list[str] = []

    for ax in fig.axes:
        if not ax.axison:
            continue
        axis_box = ax.get_window_extent(renderer=renderer)
        direct_texts = [text for text in ax.texts if text.get_visible() and text.get_text().strip()]
        legend = ax.get_legend()
        if legend is not None:
            direct_texts.extend(legend.get_texts())

        for text_artist in dict.fromkeys(direct_texts):
            text_box = text_artist.get_window_extent(renderer=renderer).expanded(1.04, 1.12)
            # 축 바깥 전용 범례는 데이터와 만날 수 없으므로 바로 건너뜁니다.
            if _overlap_fraction(text_box, axis_box) == 0:
                continue

            hit = False
            # Line2D의 변환된 Path가 글자 상자를 통과하는지 검사합니다.
            for line in ax.lines:
                if not line.get_visible() or line.get_linestyle() in ("None", "none", ""):
                    continue
                display_path = line.get_path().transformed(line.get_transform())
                if display_path.intersects_bbox(text_box, filled=False):
                    hit = True
                    break

            # scatter와 errorbar marker의 중심이 글자 상자 안에 있는지도 검사합니다.
            if not hit:
                for collection in ax.collections:
                    offsets = collection.get_offsets()
                    if offsets is None or len(offsets) == 0:
                        continue
                    display_offsets = collection.get_offset_transform().transform(offsets)
                    if any(text_box.contains(float(x), float(y)) for x, y in display_offsets):
                        hit = True
                        break

            if hit:
                clean_text = text_artist.get_text().replace("\n", " / ")
                warnings_found.append(
                    f"{figure_name}: 그래프 내부 글자 '{clean_text}'가 데이터 선/점과 겹침"
                )
    return warnings_found


def save_figure(fig, stem: str) -> list[str]:
    """같은 Figure를 고해상도 PNG와 편집 가능한 SVG로 저장합니다.

    stem은 확장자를 제외한 파일명입니다. 예: stem="FIG2_site_census"이면
    FIG2_site_census.png와 FIG2_site_census.svg가 함께 생성됩니다.
    bbox_inches=None은 처음 지정한 13.5 cm 폭을 정확히 유지하기 위한 핵심 설정입니다.
    bbox_inches="tight"로 바꾸면 잘림은 줄 수 있지만 최종 폭과 패널 비율이 달라질 수 있습니다.
    """
    # 출력 폴더가 없으면 만들고, 있어도 오류 없이 그대로 사용합니다.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # 파일을 저장하기 직전에 글자끼리의 겹침뿐 아니라 직접표기와 데이터의 충돌도 검사합니다.
    warnings_found = check_text_overlaps(fig, stem)
    warnings_found.extend(check_text_data_overlaps(fig, stem))
    # PNG: Word 원고나 빠른 확인용 래스터 그림입니다.
    fig.savefig(
        OUTPUT_DIR / f"{stem}.png",
        dpi=PNG_DPI,           # 해상도(dpi)는 파일 위쪽 PNG_DPI에서 한꺼번에 바꿉니다.
        format="png",         # 파일 확장자와 저장 형식을 PNG로 고정합니다.
        facecolor="white",    # 투명 배경 대신 인쇄에 안전한 흰 배경을 사용합니다.
        edgecolor="none",     # Figure 바깥 테두리는 만들지 않습니다.
        bbox_inches=None,      # 지정한 Figure 크기를 유지합니다. exact-width 제출에 중요합니다.
        pad_inches=0,          # Figure 바깥쪽에 추가 여백을 붙이지 않습니다.
    )
    # SVG: Illustrator, Inkscape 또는 PowerPoint에서 개별 요소를 수정할 벡터 그림입니다.
    fig.savefig(
        OUTPUT_DIR / f"{stem}.svg",
        format="svg",         # 선과 글자를 확대해도 깨지지 않는 벡터 형식입니다.
        facecolor="white",    # 편집 프로그램마다 투명 배경 처리가 달라 흰색으로 고정합니다.
        edgecolor="none",     # 외곽 테두리는 저장하지 않습니다.
        bbox_inches=None,      # PNG와 정확히 같은 캔버스 크기와 패널 비율을 유지합니다.
        pad_inches=0,          # 바깥 추가 여백 없음. 여백은 GridSpec에서만 조절합니다.
        metadata={"Title": stem},  # SVG 파일 내부 제목 메타데이터입니다.
    )
    # 많은 그림을 연속 생성할 때 메모리가 쌓이지 않도록 현재 Figure를 닫습니다.
    plt.close(fig)
    return warnings_found


# =============================================================================
# 3. Graphical Abstract
# =============================================================================

def make_graphical_abstract(sites: pd.DataFrame, neb: pd.DataFrame) -> list[str]:
    """두 핵심 결론을 한눈에 읽히는 좌우 두 블록으로 정리합니다.

    왼쪽은 전체 용해에너지 스펙트럼에서 Cr-rich 환경이 저에너지 꼬리를
    형성한다는 결과, 오른쪽은 fcc/bcc 최소에너지 경로의 장벽 차이를 보여줍니다.
    별도의 'Interpretation' 문단은 두지 않고 데이터와 한 줄 결론만 남겼습니다.

    편집 지도
    ---------
    - 저널 최소 크기보다 여유 있게 13.5 × 5.8 cm로 고정했습니다.
    - 두 블록 폭은 ``width_ratios=[1.12, 0.88]``에서 바꿉니다.
    - 아래 한 줄 결론 위치는 ``fig.text(..., y=0.035)``의 y값입니다.
    - 왼쪽 Cr-rich 채움 농도는 ``alpha=0.55``, 오른쪽 경로 마커 크기는
      ``markersize=3.2``에서 직접 수정할 수 있습니다.
    """
    # Graphical Abstract의 최종 출력 크기입니다. 폭·높이를 동시에 지정해야
    # 저장 후에도 Word나 제출 시스템이 그림을 임의로 눌러 찌그러뜨리지 않습니다.
    # v12는 실제 Cr-rich O-site 구조를 가운데 독립 블록으로 배치합니다.
    # 폭은 IJHE/Elsevier 전폭 19.0 cm로 두고, 요소 사이에 충분한 여백을 확보합니다.
    fig = plt.figure(figsize=(cm_to_inch(FULL_WIDTH_CM), cm_to_inch(6.2)))
    gs = fig.add_gridspec(
        1,
        3,
        left=0.095,       # 왼쪽 y축 제목이 들어갈 공간입니다.
        right=0.985,      # 오른쪽 경계입니다. 1.0보다 작게 두어 마지막 눈금을 보호합니다.
        bottom=0.285,     # 두 x축 제목과 아래 결론 문장을 위한 공간입니다.
        top=0.665,        # 제목·범례를 데이터 영역과 분리하기 위해 위쪽을 넉넉히 비웁니다.
        wspace=0.44,      # 세 블록 사이의 글자와 y축 제목이 닿지 않도록 합니다.
        width_ratios=[1.10, 0.60, 0.95],
    )
    ax_energy = fig.add_subplot(gs[0, 0])
    ax_structure = fig.add_subplot(gs[0, 1])
    ax_neb = fig.add_subplot(gs[0, 2])

    # ------------------------------------------------------------------
    # 왼쪽: 전체 스펙트럼과 그 안에서 Cr-rich 자리의 실제 기여량
    # ------------------------------------------------------------------
    # 34개 경계는 33개 bin을 만듭니다. 모든 자리와 Cr-rich 자리에 같은 경계를
    # 써야 채워진 면적을 전체 분포의 일부로 정확히 읽을 수 있습니다.
    bin_edges = np.linspace(sites["E_H"].min(), sites["E_H"].max(), 34)
    bin_width = np.diff(bin_edges)
    bin_centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    all_counts, _ = np.histogram(sites["E_H"], bins=bin_edges)
    cr_rich_counts, _ = np.histogram(
        sites.loc[sites["Cr6r"] >= 3, "E_H"], bins=bin_edges
    )
    # 두 곡선을 모두 '전체 1,562개 자리'로 나누므로 Cr-rich 면적의 적분은
    # 전체 중 Cr-rich 자리의 비율(10.8%)이 됩니다. subset 자체를 density=True로
    # 정규화하면 작은 subset이 전체와 같은 면적으로 보이는 오류가 생깁니다.
    all_density = all_counts / (len(sites) * bin_width)
    cr_rich_contribution = cr_rich_counts / (len(sites) * bin_width)
    ax_energy.plot(
        bin_centers,
        all_density,
        color=COLORS["black"],
        linewidth=LINE_MAIN,
        label="All O sites",
    )
    ax_energy.fill_between(
        bin_centers,
        0,
        cr_rich_contribution,
        step="mid",
        color=COLORS["vermillion"],
        alpha=0.55,
        linewidth=0,
        label=r"Cr-rich ($N_{\mathrm{Cr}}^{\mathrm{1NN}}\geq3$)",
    )
    ax_energy.axvline(
        0,
        color=COLORS["gray"],
        linewidth=LINE_AUX,
        linestyle=(0, (3, 2)),
    )
    ax_energy.set_xlabel(r"Hydrogen solution energy, $E_{\mathrm{H}}$ (eV)")
    ax_energy.set_ylabel(r"Probability density (eV$^{-1}$)")
    # 패널 제목과 범례는 그래프 위 전용 공간으로 올립니다. 데이터 위에 글자를 얹지 않습니다.
    fig.text(
        0.095,
        0.930,
        "Local chemical environment",
        ha="left",
        va="top",
        fontsize=FONT_PANEL,
        fontweight="bold",
    )
    ax_energy.legend(
        loc="lower left",
        bbox_to_anchor=(0.0, 1.025),
        frameon=False,
        handlelength=1.5,
        borderaxespad=0.0,
        labelspacing=0.45,
    )
    style_axis(ax_energy)

    # ------------------------------------------------------------------
    # 가운데: 실제 Fe3Cr3 relaxed O-site의 3D 국소구조
    # ------------------------------------------------------------------
    atomic_environment = load_representative_atomic_environment()
    relative_positions = atomic_environment["relative_positions"]
    structure_symbols = atomic_environment["symbols"]
    near_indices = atomic_environment["near_indices"]
    shell_positions = np.vstack([relative_positions[near_indices], np.zeros((1, 3))])
    shell_symbols = np.concatenate([structure_symbols[near_indices], np.array(["H"])])
    h_index = len(shell_symbols) - 1
    ax_structure.set_xlim(0, 1)
    ax_structure.set_ylim(0, 1)
    ax_structure.axis("off")
    draw_projected_structure(
        ax_structure,
        shell_positions,
        shell_symbols,
        # 구조를 위로 조금 올리고 크기를 줄여 아래 설명문과 원자가 겹치지 않게 합니다.
        center=(0.50, 0.56),
        size=0.70,
        atom_radius=0.085,
        bonds=[(h_index, index) for index in range(6)],
        azimuth_deg=-42,
        elevation_deg=24,
    )
    fig.text(
        0.505,
        0.930,
        "Cr-rich O site",
        ha="center",
        va="top",
        fontsize=FONT_PANEL,
        fontweight="bold",
    )
    ax_structure.text(
        0.50,
        0.02,
        r"relaxed Fe$_3$Cr$_3$ shell",
        ha="center",
        va="bottom",
        fontsize=FONT_NOTE,
        color=COLORS["gray"],
        transform=ax_structure.transAxes,
    )

    # ------------------------------------------------------------------
    # 오른쪽: fcc O-T-O와 bcc T-T 최소에너지 경로
    # ------------------------------------------------------------------
    fcc_energy = parse_energy_path(neb, "fcc_full")
    bcc_energy = parse_energy_path(neb, "bcc")
    fcc_x = np.linspace(0, 1, len(fcc_energy))
    bcc_x = np.linspace(0, 1, len(bcc_energy))
    ax_neb.plot(
        fcc_x,
        fcc_energy,
        color=COLORS["blue"],
        marker="o",
        markersize=3.2,
        linewidth=LINE_MAIN,
        label="fcc O-T-O",
    )
    ax_neb.plot(
        bcc_x,
        bcc_energy,
        color=COLORS["vermillion"],
        marker="s",
        markerfacecolor="white",
        markersize=3.2,
        linestyle="--",
        linewidth=LINE_MAIN,
        label="bcc T-T",
    )
    # Graphical Abstract는 본문 Figure보다 한 패널의 폭이 좁으므로 의미를 유지하는
    # 짧은 축 제목을 사용합니다. 본문 Figure 4(a)는 정식 표현을 그대로 유지합니다.
    ax_neb.set_xlabel("Reaction coordinate")
    ax_neb.set_ylabel(r"Relative energy, $\Delta E$ (eV)")
    fig.text(
        0.700,
        0.930,
        "Interstitial topology",
        ha="left",
        va="top",
        fontsize=FONT_PANEL,
        fontweight="bold",
    )
    ax_neb.legend(
        loc="lower left",
        bbox_to_anchor=(0.0, 1.025),
        frameon=False,
        handlelength=1.5,
        borderaxespad=0.0,
        labelspacing=0.45,
    )
    # 현재 MACE-OMat-0 장벽 비를 계산해 하드코딩과 데이터 불일치를 피합니다.
    barrier_ratio = float(fcc_energy.max() / bcc_energy.max())
    style_axis(ax_neb, grid_axis="y")

    # 전체 Figure 아래의 단 한 줄 메시지입니다. y=0.045를 올리면 x축 제목과
    # 가까워지고 내리면 그림 경계에 가까워집니다.
    fig.text(
        0.50,
        0.035,
        rf"Cr-rich sites dominate the low-$E_{{\mathrm{{H}}}}$ tail (59.4%); "
        rf"the fcc migration barrier is {barrier_ratio:.1f}$\times$ the bcc value.",
        ha="center",
        va="bottom",
        fontsize=FONT_NOTE,
        fontweight="bold",
        color=COLORS["black"],
    )
    return save_figure(fig, "Graphical_Abstract")


# =============================================================================
# 4. Figure 1: 연구 설계
# =============================================================================

def make_figure_1(sites: pd.DataFrame) -> list[str]:
    """연구 설계를 '국소 화학'과 '격자 이동성'의 두 평행 흐름으로 표시합니다.

    각 행에서 입력 구조 → 계산 → 보고량이 왼쪽에서 오른쪽으로 이어집니다.
    상단의 합금 구조와 O-site 배위는 임의 원 배열이 아니라 실제 완화 NPZ 좌표를
    동일 카메라로 투영합니다. 왼쪽은 H 주변 4 Å의 합금 환경, 가운데는 그 구조의
    실제 최근접 금속 6개와 H만 남겨 전체-국소 관계를 보여줍니다.

    편집 지도
    ---------
    - 전체 높이는 ``9.2 cm``입니다. 글자를 늘릴 때는 폭을 바꾸지 말고 높이만 늘리십시오.
    - 각 행의 세 단계 중심은 ``stage_x=[1.7, 6.0, 10.3]``입니다.
    - 화살표 시작/끝은 ``arrow_pairs``에서 수정합니다.
    - 실제 합금 구조의 범위는 ``local_radius``, 구 크기는 두 ``atom_radius`` 값입니다.
    - 3D 카메라는 ``draw_projected_structure`` 호출의 azimuth/elevation에서 수정합니다.
    - 텍스트는 각 단계 중심과 같은 x값을 사용해 같은 열에서 들쭉날쭉하지 않게 했습니다.
    """
    # v7의 8.0 cm 높이에서는 두 행의 제목, 부제, 모식도와 방법 설명이 한눈에
    # 붙어 보였습니다. 폭은 저널 전폭 13.5 cm를 유지하고 높이만 9.2 cm로 늘려
    # 글자 크기를 줄이지 않은 채 자연스러운 위아래 여백을 확보합니다.
    fig = plt.figure(figsize=(cm_to_inch(FULL_WIDTH_CM), cm_to_inch(9.2)))
    gs = fig.add_gridspec(
        2,
        1,
        left=0.045,
        right=0.985,
        bottom=0.060,
        top=0.920,
        hspace=0.76,
        height_ratios=[1, 1],
    )
    ax_chem = fig.add_subplot(gs[0, 0])
    ax_lattice = fig.add_subplot(gs[1, 0])

    # 두 행 모두 같은 0-12 × 0-3 좌표계를 써서 세 단계가 수직으로 정확히 정렬됩니다.
    for ax in (ax_chem, ax_lattice):
        ax.set_xlim(0, 12)
        ax.set_ylim(0, 3)
        ax.axis("off")
    panel_title(ax_chem, "(a)", "Local-chemistry branch")
    panel_title(ax_lattice, "(b)", "Lattice-mobility branch")

    # 세 열 중심과 두 화살표 구간입니다. 같은 행의 문자는 반드시 stage_x를 사용합니다.
    stage_x = np.array([1.70, 6.00, 10.30])
    # 화살표 끝을 중앙 설명 블록에서 더 멀리 떼어, 화살표 머리가 글자 영역을
    # 침범하지 않게 합니다. 네 숫자는 각각 왼쪽/오른쪽 화살표의 시작과 끝입니다.
    arrow_pairs = [(3.10, 4.28), (7.72, 8.90)]
    # 위 행의 화살표는 모식도 중심 높이에, 아래 행의 화살표는 CI-NEB 설명과
    # 50 ps MD 설명 사이의 완전히 빈 띠에 둡니다.
    arrow_y_by_axis = {ax_chem: 1.22, ax_lattice: 1.12}
    for ax in (ax_chem, ax_lattice):
        for x0, x1 in arrow_pairs:
            ax.add_patch(
                FancyArrowPatch(
                    (x0, arrow_y_by_axis[ax]),
                    (x1, arrow_y_by_axis[ax]),
                    arrowstyle="-|>",
                    mutation_scale=8,
                    linewidth=LINE_MAIN,
                    color="#9A9A9A",
                )
            )

    # 실제 완화 구조를 한 번 읽어 왼쪽 전체환경과 가운데 최근접환경에 함께 사용합니다.
    atomic_environment = load_representative_atomic_environment()
    relative_positions = atomic_environment["relative_positions"]
    structure_symbols = atomic_environment["symbols"]
    near_indices = atomic_environment["near_indices"]

    # ==================================================================
    # (a) 국소 화학: 무작위 합금 → 완화된 O-site 1NN → 에너지 스펙트럼
    # ==================================================================
    # 왼쪽에는 H 주변 4 Å 안의 실제 합금 원자 38개를 표시합니다. H는 아직 숨겨
    # '무작위 합금 구조'를 먼저 읽게 하고, 가까운 1NN 원자는 불투명하게 유지합니다.
    local_radius = 4.0
    distances = np.linalg.norm(relative_positions, axis=1)
    local_indices = np.flatnonzero(distances <= local_radius)
    local_alpha = np.full(len(local_indices), 0.52)
    local_alpha[np.isin(local_indices, near_indices)] = 1.0
    draw_projected_structure(
        ax_chem,
        relative_positions[local_indices],
        structure_symbols[local_indices],
        # 위쪽 설명문과 겹치지 않도록 원자군을 약간 아래로 내리고 폭도 줄입니다.
        # center의 두 번째 값은 세로 위치, size는 투영 구조 전체의 상대 크기입니다.
        center=(stage_x[0], 0.82),
        size=1.75,
        atom_radius=0.082,
        azimuth_deg=-42,
        elevation_deg=24,
        alpha=local_alpha,
        label_h=False,
    )
    ax_chem.text(stage_x[0], 2.56, "Random fcc alloys", ha="center", va="center", fontweight="bold")
    ax_chem.text(
        stage_x[0],
        2.08,
        "Representative relaxed 316L site",
        ha="center",
        va="center",
        fontsize=FONT_NOTE,
        color=COLORS["gray"],
    )

    # 가운데는 같은 구조에서 실제 relaxed 1NN 6개와 H만 추출합니다. H를 마지막
    # 인덱스로 붙인 뒤 여섯 H-metal 연결선을 지정합니다. Fe3Cr3 배위가 실제 색으로 보입니다.
    shell_positions = np.vstack([relative_positions[near_indices], np.zeros((1, 3))])
    shell_symbols = np.concatenate([structure_symbols[near_indices], np.array(["H"])])
    h_index = len(shell_symbols) - 1
    shell_bonds = [(h_index, index) for index in range(6)]
    draw_projected_structure(
        ax_chem,
        shell_positions,
        shell_symbols,
        center=(stage_x[1], 1.03),
        size=1.62,
        atom_radius=0.155,
        bonds=shell_bonds,
        azimuth_deg=-42,
        elevation_deg=24,
    )
    ax_chem.text(stage_x[1], 2.56, "Relaxed O-site census", ha="center", va="center", fontweight="bold")
    ax_chem.text(
        stage_x[1],
        2.08,
        "1,562 octahedral H sites",
        ha="center",
        va="center",
        fontsize=FONT_NOTE,
        color=COLORS["gray"],
    )

    # 오른쪽 셀은 정량 보고량인 E_H 분포를 작은 축 형태로 그립니다.
    # 이 곡선은 실제 1,562개 값의 정규화 히스토그램이며 장식용 임의 곡선이 아닙니다.
    bins = np.linspace(sites["E_H"].min(), sites["E_H"].max(), 27)
    density, edges = np.histogram(sites["E_H"], bins=bins, density=True)
    centers = 0.5 * (edges[:-1] + edges[1:])
    # min-max로 0.3-1.6의 그림 좌표로 옮겨 작은 축 안에서만 사용합니다.
    density_scaled = 0.34 + 1.10 * density / density.max()
    x_scaled = stage_x[2] - 1.20 + 2.40 * (centers - centers.min()) / np.ptp(centers)
    ax_chem.plot(x_scaled, density_scaled, color=COLORS["black"], linewidth=LINE_MAIN)
    # 0 eV 위치를 실제 에너지 범위에 맞춰 계산하여 붉은 저에너지 꼬리의 경계를 표시합니다.
    zero_x = stage_x[2] - 1.20 + 2.40 * (0 - centers.min()) / np.ptp(centers)
    ax_chem.axvline(
        zero_x,
        ymin=0.13,
        ymax=0.57,
        color=COLORS["gray"],
        linewidth=LINE_AUX,
        linestyle=(0, (3, 2)),
    )
    ax_chem.fill_between(
        x_scaled,
        0.34,
        density_scaled,
        where=centers < 0,
        color=COLORS["vermillion"],
        alpha=0.45,
        linewidth=0,
    )
    ax_chem.text(stage_x[2], 2.56, "Solution-energy spectrum", ha="center", va="center", fontweight="bold")
    ax_chem.text(
        stage_x[2],
        2.08,
        r"$E_{\mathrm{H}}$, $N_X^{\mathrm{1NN}}$ and local geometry",
        ha="center",
        va="center",
        fontsize=FONT_NOTE,
        color=COLORS["gray"],
    )

    # ==================================================================
    # (b) 격자 이동성: 순수 Fe 구조 → NEB/MD → 장벽·MSD·체류율
    # ==================================================================
    # 왼쪽 셀은 fcc O-T-O와 bcc T-T 경로의 위상 차이를 동일한 기준선에 표시합니다.
    for x_value in [stage_x[0] - 0.95, stage_x[0] - 0.55, stage_x[0] + 0.55, stage_x[0] + 0.95]:
        ax_lattice.add_patch(
            Circle((x_value, 1.34), 0.10, facecolor="#B7B7B7", edgecolor="white", linewidth=0.3)
        )
    ax_lattice.scatter(
        [stage_x[0] - 0.28, stage_x[0], stage_x[0] + 0.28],
        [1.34, 1.34, 1.34],
        s=[24, 20, 24],
        facecolors=[COLORS["blue"], "white", COLORS["blue"]],
        edgecolors=COLORS["blue"],
        linewidths=LINE_MAIN,
        zorder=3,
    )
    ax_lattice.text(stage_x[0] - 1.30, 1.34, "fcc", ha="right", va="center", fontweight="bold")
    ax_lattice.text(stage_x[0] + 1.20, 1.34, "O-T-O", ha="left", va="center", fontsize=FONT_NOTE)
    ax_lattice.scatter(
        [stage_x[0] - 0.22, stage_x[0] + 0.22],
        [0.62, 0.62],
        s=24,
        marker="s",
        facecolors="white",
        edgecolors=COLORS["vermillion"],
        linewidths=LINE_MAIN,
        zorder=3,
    )
    ax_lattice.plot(
        [stage_x[0] - 0.17, stage_x[0] + 0.17],
        [0.62, 0.62],
        color=COLORS["vermillion"],
        linewidth=LINE_MAIN,
    )
    ax_lattice.text(stage_x[0] - 1.30, 0.62, "bcc", ha="right", va="center", fontweight="bold")
    ax_lattice.text(stage_x[0] + 0.50, 0.62, "T-T", ha="left", va="center", fontsize=FONT_NOTE)
    ax_lattice.text(stage_x[0], 2.56, "Pure-Fe lattices", ha="center", va="center", fontweight="bold")
    ax_lattice.text(
        stage_x[0],
        2.08,
        "Independent fcc and bcc cells",
        ha="center",
        va="center",
        fontsize=FONT_NOTE,
        color=COLORS["gray"],
    )

    # 가운데 셀은 정적 경로와 유한온도 궤적을 위/아래 두 블록으로 나눕니다.
    # 각 블록의 제목-설명 간격은 0.39, 두 블록 사이 빈 띠는 0.70 이상입니다.
    # 화살표는 그 빈 띠의 y=1.12를 지나므로 어느 글자도 가로지르지 않습니다.
    ax_lattice.text(stage_x[1], 1.92, "CI-NEB", ha="center", va="center", fontweight="bold")
    ax_lattice.text(
        stage_x[1],
        1.53,
        "MACE-OMat-0 and CHGNet",
        ha="center",
        va="center",
        fontsize=FONT_NOTE,
        color=COLORS["gray"],
    )
    # 두 방법 사이에는 선을 넣지 않고, 충분한 공백만으로 독립 계산임을 구분합니다.
    ax_lattice.text(stage_x[1], 0.70, "50 ps MD", ha="center", va="center", fontweight="bold")
    ax_lattice.text(
        stage_x[1],
        0.27,
        "298, 400 and 500 K; four seeds",
        ha="center",
        va="center",
        fontsize=FONT_NOTE,
        color=COLORS["gray"],
    )
    ax_lattice.text(stage_x[1], 2.56, "Migration calculations", ha="center", va="center", fontweight="bold")

    # 오른쪽 셀은 뒤 Figure에서 직접 제시할 세 관측량을 같은 x 중심에 정렬합니다.
    # 세 보고량은 0.56 간격의 한 열로 배치해 윗 부제 및 아래 경계와 모두 분리합니다.
    metric_y = [1.74, 1.18, 0.62]
    metric_labels = [r"$E_{\mathrm{m}}$", r"MSD$(t)$", r"$f_{\mathrm{res}}$"]
    metric_colors = [COLORS["blue"], COLORS["green"], COLORS["vermillion"]]
    for y, label, color in zip(metric_y, metric_labels, metric_colors):
        ax_lattice.scatter(
            [stage_x[2] - 1.12],
            [y],
            s=24,
            facecolors="white",
            edgecolors=color,
            linewidths=LINE_MAIN,
        )
        ax_lattice.text(
            stage_x[2] - 0.88,
            y,
            label,
            ha="left",
            va="center",
            fontsize=FONT_NOTE,
        )
    ax_lattice.text(stage_x[2], 2.56, "Phase-level mobility", ha="center", va="center", fontweight="bold")
    ax_lattice.text(
        stage_x[2],
        2.08,
        "Static + finite-T evidence",
        ha="center",
        va="center",
        fontsize=FONT_NOTE,
        color=COLORS["gray"],
    )
    return save_figure(fig, "FIG1_computational_workflow")


# =============================================================================
# 5. Figure 2: 자리 에너지 분포와 Cr-rich 꼬리
# =============================================================================

def make_figure_2(sites: pd.DataFrame) -> list[str]:
    """에너지 스펙트럼에서 Cr-rich 저에너지 꼬리까지 네 단계로 읽게 합니다.

    IJHE의 수소 확산·트래핑 논문에서 자주 사용하는 '확률밀도 → 누적확률'
    흐름을 첫 행에 두고, 둘째 행에서 원인 후보인 Cr 배위수와 조건부 꼬리
    농축을 제시합니다. 따라서 Fig. 2 하나만 읽어도 '강종 평균은 겹치지만
    Cr-rich 국소환경은 저에너지 꼬리에 농축된다'는 결론이 이어집니다.

    편집 지도
    ---------
    - 네 패널은 같은 2×2 셀을 사용하므로 좌우 크기와 비율이 자동으로 같습니다.
    - 전체 높이는 ``12.0 cm``이며, 패널 사이 간격은 ``hspace=0.72``입니다.
    - 분포의 bin 개수는 ``bin_edges``의 마지막 숫자 38에서 바꿉니다.
    - violin 폭은 ``widths=0.72``, 투명도는 ``alpha=0.30``입니다.
    - 조건부 곡선은 표본 20개 이상인 임계값만 그립니다. 이 기준은 ``counts >= 20``입니다.
    - 패널 (c)의 표본수는 각 violin 위쪽의 ``sample_label_y``에서 수정합니다.
    - 분포 비교용 에너지 범위는 ``energy_limits``이며, 패널 (c)는 표본수 한 줄만큼
      위쪽 여백을 추가한 ``conditional_energy_limits``를 사용합니다.
    """
    # 원래 10.2 cm 높이는 패널 제목·축 제목·두 줄 눈금을 한 화면에 압축했습니다.
    # v12는 IJHE 전폭 19.0 cm를 사용해 네 패널의 가로 여백을 확보합니다.
    fig = plt.figure(figsize=(cm_to_inch(FULL_WIDTH_CM), cm_to_inch(12.0)))
    gs = fig.add_gridspec(
        2,
        2,
        left=0.130,
        right=0.975,
        # 두 줄 표본수 눈금과 긴 panel (c) x축 제목을 위한 아래 여백입니다.
        bottom=0.145,
        top=0.890,
        wspace=0.42,
        hspace=0.72,
        height_ratios=[1.0, 1.0],
    )
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1], sharex=ax_a)
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])

    # 모든 에너지 축의 범위를 고정합니다. 값이 추가되어 범위를 벗어나면 이 두 숫자만
    # 바꾸면 (a), (b), (c), (d)의 가로/세로 비교 범위가 함께 유지됩니다.
    energy_limits = (-0.15, 0.24)
    bin_edges = np.linspace(energy_limits[0], energy_limits[1], 38)
    # 재료 키: CSV 값 / 표시명 / 색 / 선 모양입니다.
    grade_styles = {
        "sus_304": ("304", COLORS["blue"], "-"),
        "sus_316l": ("316L", COLORS["orange"], "--"),
        "sus_317": ("317", COLORS["green"], ":"),
    }

    # 세 강종 범례는 panel (a)의 데이터 위에서 제거하고 Figure 위쪽 전용 줄에 둡니다.
    # 색과 선 모양을 함께 표시하므로 흑백 출력에서도 구분할 수 있습니다.
    grade_handles = [
        Line2D([0], [0], color=color, linestyle=linestyle, linewidth=LINE_MAIN, label=label)
        for label, color, linestyle in grade_styles.values()
    ]
    fig.legend(
        handles=grade_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.985),
        ncol=3,
        frameon=False,
        handlelength=2.0,
        columnspacing=1.6,
    )

    # ------------------------------------------------------------------
    # (a) 강종별 확률밀도 분포
    # ------------------------------------------------------------------
    ax = ax_a
    for material, (label, color, linestyle) in grade_styles.items():
        values = sites.loc[sites["material"] == material, "E_H"]
        ax.hist(
            values,
            bins=bin_edges,
            density=True,
            histtype="step",
            linewidth=LINE_MAIN,
            color=color,
            linestyle=linestyle,
            label=label,
        )
    ax.axvline(0, color=COLORS["gray"], linewidth=LINE_AUX, linestyle=(0, (3, 2)))
    ax.set_xlim(*energy_limits)
    ax.set_xlabel(r"H solution energy, $E_{\mathrm{H}}$ (eV)")
    ax.set_ylabel(r"Probability density (eV$^{-1}$)")
    panel_title(ax, "(a)")
    style_axis(ax)

    # ------------------------------------------------------------------
    # (b) 같은 자료의 누적확률 분포
    # ------------------------------------------------------------------
    # 확률밀도와 누적확률을 같은 x범위로 두면 평균의 작은 차이보다 곡선 전체의
    # 겹침이 훨씬 직접적으로 보입니다. 오른쪽 패널은 왼쪽 범례의 색·선 규칙을 공유합니다.
    ax = ax_b
    for material, (label, color, linestyle) in grade_styles.items():
        values = np.sort(sites.loc[sites["material"] == material, "E_H"].to_numpy())
        cumulative_probability = np.arange(1, len(values) + 1) / len(values)
        ax.plot(
            values,
            cumulative_probability,
            color=color,
            linestyle=linestyle,
            linewidth=LINE_MAIN,
        )
    ax.axvline(0, color=COLORS["gray"], linewidth=LINE_AUX, linestyle=(0, (3, 2)))
    ax.set_xlim(*energy_limits)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel(r"H solution energy, $E_{\mathrm{H}}$ (eV)")
    ax.set_ylabel("Cumulative probability")
    panel_title(ax, "(b)")
    style_axis(ax, grid_axis="y")

    # ------------------------------------------------------------------
    # (c) Cr 배위수별 조건부 분포
    # ------------------------------------------------------------------
    ax = ax_c
    cr_counts = np.arange(5)
    cr_groups = []
    cr_means = []
    cr_sems = []
    cr_ns = []
    # Ni와 Mo가 0인 환경만 남겨 Cr 개수의 효과를 분리합니다.
    for count in cr_counts:
        group = sites.loc[
            (sites["Cr6r"] == count)
            & (sites["Ni6r"] == 0)
            & (sites["Mo6r"] == 0)
        ]
        values = group["E_H"].to_numpy()
        cr_groups.append(values)
        cr_means.append(float(np.mean(values)))
        # 같은 합금 셀 안 자리들의 상관을 보존하는 셀-군집 부트스트랩 표준오차입니다.
        cr_sems.append(clustered_bootstrap_se(group, seed=20260824 + int(count)))
        cr_ns.append(len(values))
    violins = ax.violinplot(
        cr_groups,
        positions=cr_counts,
        widths=0.72,
        showmeans=False,
        showmedians=False,
        showextrema=False,
    )
    for body in violins["bodies"]:
        body.set_facecolor(COLORS["vermillion"])
        body.set_edgecolor(COLORS["vermillion"])
        body.set_alpha(0.30)
        body.set_linewidth(LINE_AUX)
    # 검은 점과 오차막대는 조건별 평균 ± 셀-군집 부트스트랩 1 s.e.입니다.
    ax.errorbar(
        cr_counts,
        cr_means,
        yerr=cr_sems,
        fmt="o",
        color=COLORS["black"],
        markerfacecolor="white",
        markersize=MARKER_SIZE,
        markeredgewidth=LINE_MAIN,
        elinewidth=LINE_AUX,
        capsize=2,
        zorder=4,
    )
    ax.axhline(0, color=COLORS["gray"], linewidth=LINE_AUX, linestyle=(0, (3, 2)))
    # 표본수 한 줄을 데이터 위에 분리해 놓기 위해 이 패널의 상한만 0.26 eV로 늘립니다.
    # violin과 평균점의 데이터 범위는 바뀌지 않으며, 다른 에너지 축의 해석도 그대로입니다.
    conditional_energy_limits = (energy_limits[0], 0.26)
    ax.set_ylim(*conditional_energy_limits)
    # x축 눈금에는 배위수만 남깁니다. 이렇게 하면 panel (d)의 한 줄 눈금 및 x축 제목과
    # panel (c)의 기준선이 정확히 같은 높이에 놓입니다.
    ax.set_xticks(cr_counts, [str(count) for count in cr_counts])
    # 표본수는 플롯 안쪽 최상단의 일정한 행에 둡니다. sample_label_y를 낮추면 violin에
    # 가까워지고 높이면 위 경계에 가까워집니다. va='top'은 글자의 윗변을 맞춥니다.
    sample_label_y = conditional_energy_limits[1] - 0.012
    for count, n_value in zip(cr_counts, cr_ns):
        ax.text(
            count,
            sample_label_y,
            rf"$n$={n_value}",
            ha="center",
            va="top",
            fontsize=FONT_NOTE,
            color=COLORS["gray"],
            zorder=5,
        )
    ax.set_xlabel(r"First-neighbor Cr count, $N_{\mathrm{Cr}}^{\mathrm{1NN}}$")
    ax.set_ylabel(r"H solution energy, $E_{\mathrm{H}}$ (eV)")
    panel_title(ax, "(c)")
    style_axis(ax, grid_axis="y")

    # ------------------------------------------------------------------
    # (d) 에너지 임계값에 따른 Cr-rich 조건부 분율
    # ------------------------------------------------------------------
    ax = ax_d
    energy_thresholds = np.linspace(energy_limits[0], energy_limits[1], 220)
    conditional_fraction = []
    subset_counts = []
    for threshold in energy_thresholds:
        subset = sites[sites["E_H"] <= threshold]
        subset_counts.append(len(subset))
        conditional_fraction.append(
            100.0 * float((subset["Cr6r"] >= 3).mean()) if len(subset) else np.nan
        )
    conditional_fraction = np.asarray(conditional_fraction)
    subset_counts = np.asarray(subset_counts)
    reliable = subset_counts >= 20
    ax.plot(
        energy_thresholds[reliable],
        conditional_fraction[reliable],
        color=COLORS["vermillion"],
        linewidth=LINE_MAIN,
    )
    # 전체 자료의 Cr-rich 비율은 조건부 곡선이 오른쪽 끝에서 수렴할 기준선입니다.
    overall_fraction = 100.0 * float((sites["Cr6r"] >= 3).mean())
    ax.axhline(
        overall_fraction,
        color=COLORS["gray"],
        linewidth=LINE_AUX,
        linestyle=(0, (3, 2)),
    )
    # E_H=0에서의 조건부 값(59.4%)을 정확한 원자료로 다시 계산합니다.
    nonpositive = sites[sites["E_H"] < 0]
    zero_fraction = 100.0 * float((nonpositive["Cr6r"] >= 3).mean())
    ax.scatter(
        [0],
        [zero_fraction],
        s=28,
        color=COLORS["vermillion"],
        edgecolors="white",
        linewidths=0.4,
        zorder=4,
    )
    ax.axvline(0, color=COLORS["gray"], linewidth=LINE_AUX, linestyle=(0, (3, 2)))
    ax.set_xlim(*energy_limits)
    ax.set_ylim(0, 100)
    ax.set_xlabel(r"Energy threshold, $E$ (eV)")
    ax.set_ylabel(r"Cr-rich fraction for $E_{\mathrm{H}}\leq E$ (%)")
    panel_title(ax, "(d)")
    style_axis(ax, grid_axis="y")
    return save_figure(fig, "FIG2_site_census")


# =============================================================================
# 6. Figure 3: 원소별 결론 강도
# =============================================================================

def make_figure_3(sites: pd.DataFrame) -> list[str]:
    """Cr과 Ni의 방법 간 일관성 차이를 두 패널로 직접 비교합니다.

    IJHE 본문 Figure는 가장 강한 증거만 남기는 것이 좋습니다. 따라서 수렴이 제한된
    Mo 세 배치는 본문 Figure에서 제외하고 표와 제한사항에서만 탐색적으로 보고합니다.
    이 Figure의 읽는 순서는 단순합니다. 왼쪽은 두 방법이 모두 지지하는 Cr-rich
    안정화이고, 오른쪽은 두 방법의 부호가 달라 합금 설계 결론을 내릴 수 없는 Ni입니다.

    편집 지도
    ---------
    - Figure 전체 폭은 ``FULL_WIDTH_CM``이며 IJHE 전폭 190 mm 기준입니다.
    - 높이는 ``6.9 cm``입니다. 더 여유롭게 보이게 하려면 이 값만 키우십시오.
    - 두 패널은 같은 y축 범위 ``shift_limits``를 공유하여 기울기와 부호를 즉시 비교합니다.
    - MACE 색/마커와 DFT 색/마커는 ``common_handles``와 두 ``errorbar`` 호출에서 바꿉니다.
    - DFT 배치 범위는 ``cr_dft_absolute``와 ``ni_dft_low/high``에 보존되어 있습니다.
    - 회색 0선은 각 방법의 순수 fcc Fe 기준이며 절대 고용에너지 0이 아닙니다.
    """
    fig = plt.figure(figsize=(cm_to_inch(FULL_WIDTH_CM), cm_to_inch(6.9)))
    gs = fig.add_gridspec(
        1,
        2,
        left=0.090,
        right=0.985,
        bottom=0.205,
        top=0.790,
        wspace=0.24,
    )
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1], sharey=ax_a)

    # 범례를 데이터 영역 밖의 위쪽 전용 행에 둡니다. 두 패널에서 같은 방법 표현을
    # 반복하지 않기 때문에 그래프 안쪽이 비고 선과 오차막대가 더 잘 보입니다.
    common_handles = [
        Line2D(
            [0], [0], color=COLORS["vermillion"], marker="o",
            markerfacecolor="white", markeredgewidth=LINE_MAIN,
            linewidth=LINE_MAIN, label="MACE-OMat-0 census",
        ),
        Line2D(
            [0], [0], color=COLORS["blue"], linestyle="--", marker="s",
            markerfacecolor="white", markeredgewidth=LINE_MAIN,
            linewidth=LINE_MAIN, label="spin-polarized DFT",
        ),
    ]
    fig.legend(
        handles=common_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.975),
        ncol=2,
        frameon=False,
        handlelength=2.0,
        columnspacing=1.8,
    )

    # 두 방법은 절대 기준이 다르므로 각 방법의 순수 fcc Fe 값을 먼저 뺍니다.
    # 이 변환 뒤 0은 '순수 Fe와 같은 값', 음수는 '순수 Fe보다 유리한 고용'을 뜻합니다.
    mace_reference_group = sites[
        (sites["Cr6r"] == 0) & (sites["Ni6r"] == 0) & (sites["Mo6r"] == 0)
    ]
    mace_fe_reference = float(mace_reference_group["E_H"].mean())
    dft_fe_reference = 0.1465
    shift_limits = (-0.215, 0.075)

    # ------------------------------------------------------------------
    # (a) Cr 배위수: 두 방법이 공유하는 고-Cr 안정화
    # ------------------------------------------------------------------
    ax = ax_a
    cr_counts, cr_mean, cr_sem = [], [], []
    for count in range(5):
        group = sites[
            (sites["Cr6r"] == count)
            & (sites["Ni6r"] == 0)
            & (sites["Mo6r"] == 0)
        ]
        if len(group):
            cr_counts.append(count)
            cr_mean.append(float(group["E_H"].mean() - mace_fe_reference))
            cr_sem.append(clustered_bootstrap_se(group, seed=20260900 + count))
    ax.errorbar(
        cr_counts, cr_mean, yerr=cr_sem,
        color=COLORS["vermillion"], linestyle="-", marker="o",
        markerfacecolor="white", markeredgewidth=LINE_MAIN,
        markersize=MARKER_SIZE, linewidth=LINE_MAIN,
        elinewidth=LINE_AUX, capsize=2.2, zorder=3,
    )
    # Cr=2는 두 DFT 원자배치를 계산했으므로 평균점과 최소-최대 범위를 함께 표시합니다.
    cr_dft_absolute = {0: [0.1465], 1: [0.0740], 2: [0.0210, 0.0450], 3: [-0.0430]}
    cr_dft_x = np.array(sorted(cr_dft_absolute))
    cr_dft_low = np.array([min(cr_dft_absolute[x]) for x in cr_dft_x]) - dft_fe_reference
    cr_dft_high = np.array([max(cr_dft_absolute[x]) for x in cr_dft_x]) - dft_fe_reference
    cr_dft_mean = 0.5 * (cr_dft_low + cr_dft_high)
    ax.errorbar(
        cr_dft_x, cr_dft_mean,
        yerr=[cr_dft_mean - cr_dft_low, cr_dft_high - cr_dft_mean],
        color=COLORS["blue"], linestyle="--", marker="s",
        markerfacecolor="white", markeredgewidth=LINE_MAIN,
        markersize=MARKER_SIZE, linewidth=LINE_MAIN,
        elinewidth=LINE_AUX, capsize=2.2, zorder=3,
    )
    ax.axhline(0, color=COLORS["gray"], linewidth=LINE_AUX, linestyle=(0, (3, 2)))
    ax.set_xlabel(r"First-neighbor Cr count, $N_{\mathrm{Cr}}^{\mathrm{1NN}}$")
    ax.set_ylabel(r"Relative solution energy, $\Delta E_{\mathrm{H}}$ (eV)")
    ax.set_xticks(range(5))
    ax.set_ylim(*shift_limits)
    panel_title(ax, "(a)")
    style_axis(ax, grid_axis="y")

    # ------------------------------------------------------------------
    # (b) Ni 배위수: 방법에 따라 부호가 달라지는 결과
    # ------------------------------------------------------------------
    ax = ax_b
    ni_counts, ni_mean, ni_sem = [], [], []
    for count in range(4):
        group = sites[
            (sites["Ni6r"] == count)
            & (sites["Cr6r"] == 0)
            & (sites["Mo6r"] == 0)
        ]
        if len(group):
            ni_counts.append(count)
            ni_mean.append(float(group["E_H"].mean() - mace_fe_reference))
            ni_sem.append(clustered_bootstrap_se(group, seed=20261000 + count))
    ax.errorbar(
        ni_counts, ni_mean, yerr=ni_sem,
        color=COLORS["vermillion"], linestyle="-", marker="o",
        markerfacecolor="white", markeredgewidth=LINE_MAIN,
        markersize=MARKER_SIZE, linewidth=LINE_MAIN,
        elinewidth=LINE_AUX, capsize=2.2, zorder=3,
    )
    dft_x = np.array([0, 1, 2, 3])
    ni_dft_low = np.array([0.1465, 0.103, 0.073, 0.100]) - dft_fe_reference
    ni_dft_high = np.array([0.1465, 0.156, 0.118, 0.112]) - dft_fe_reference
    ni_dft_mean = 0.5 * (ni_dft_low + ni_dft_high)
    ax.errorbar(
        dft_x, ni_dft_mean,
        yerr=[ni_dft_mean - ni_dft_low, ni_dft_high - ni_dft_mean],
        color=COLORS["blue"], linestyle="--", marker="s",
        markerfacecolor="white", markeredgewidth=LINE_MAIN,
        markersize=MARKER_SIZE, linewidth=LINE_MAIN,
        elinewidth=LINE_AUX, capsize=2.2, zorder=3,
    )
    ax.axhline(0, color=COLORS["gray"], linewidth=LINE_AUX, linestyle=(0, (3, 2)))
    ax.set_xlabel(r"First-neighbor Ni count, $N_{\mathrm{Ni}}^{\mathrm{1NN}}$")
    ax.set_xticks(range(4))
    ax.tick_params(labelleft=False)
    panel_title(ax, "(b)")
    style_axis(ax, grid_axis="y")
    return save_figure(fig, "FIG3_solute_validation")


# =============================================================================
# 7. Figure 4: NEB 외부 비교와 유한온도 MD
# =============================================================================

def make_figure_4(
    neb: pd.DataFrame,
    md: pd.DataFrame,
    md_time_series: pd.DataFrame,
) -> list[str]:
    """최소에너지 경로, 외부 장벽 비교와 시간분해 MD를 한 Figure로 연결합니다.

    기존 panel (c)는 각 50 ps 궤적을 하나의 최종 요약점으로 압축했습니다. v12는
    24개 체크포인트의 MSD 시간축을 복원하여 각 온도에서 네 seed의 평균과
    사분위 범위를 직접 보여줍니다. panel (d)는 같은 궤적의 초기자리 체류율을
    개별 seed와 중앙값으로 남겨, '큰 MSD'와 '실제 자리 교환'을 함께 확인합니다.

    편집 지도
    ---------
    - 네 패널은 같은 2×2 셀입니다. 전체 높이는 ``12.4 cm``입니다.
    - fcc/bcc 범례는 Figure 위, 온도 범례는 Figure 아래 전용 줄에 둡니다.
    - MSD 로그 범위는 ``ax.set_ylim(5e-4, 150)``에서 수정합니다.
    - 사분위 음영 투명도는 ``alpha=0.13``입니다.
    - panel (d)의 seed 가로 흩뜨림은 ``seed_jitter``와 ``lattice_offset``입니다.
    """
    fig = plt.figure(figsize=(cm_to_inch(FULL_WIDTH_CM), cm_to_inch(12.4)))
    gs = fig.add_gridspec(
        2,
        2,
        # y축 제목을 MSD 약어로 단순화했으므로 왼쪽을 14.5%로 줄이고 패널 폭을 회복합니다.
        left=0.145,
        right=0.980,
        # 아래 15%는 두 x축 제목과 별도의 온도 범례 전용 공간입니다.
        bottom=0.150,
        top=0.875,
        wspace=0.46,
        hspace=0.76,
    )
    axes = np.array(
        [
            [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])],
            [fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])],
        ]
    )

    # 네 패널에 공통인 lattice 부호입니다. 색뿐 아니라 원/사각형과 실선/파선을
    # 함께 사용해 색각 이상과 흑백 출력에서도 구분되게 합니다.
    common_handles = [
        Line2D(
            [0],
            [0],
            color=COLORS["blue"],
            marker="o",
            linestyle="-",
            linewidth=LINE_MAIN,
            label="fcc",
        ),
        Line2D(
            [0],
            [0],
            color=COLORS["vermillion"],
            marker="s",
            markerfacecolor="white",
            linestyle="--",
            linewidth=LINE_MAIN,
            label="bcc",
        ),
    ]
    fig.legend(
        handles=common_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.985),
        ncol=2,
        frameon=False,
        handlelength=1.8,
        columnspacing=1.4,
    )

    # ------------------------------------------------------------------
    # (a) MACE-OMat-0 최소에너지 경로
    # ------------------------------------------------------------------
    ax = axes[0, 0]
    fcc_energy = parse_energy_path(neb, "fcc_full")
    bcc_energy = parse_energy_path(neb, "bcc")
    fcc_coordinate = np.linspace(0, 1, len(fcc_energy))
    bcc_coordinate = np.linspace(0, 1, len(bcc_energy))
    ax.plot(
        fcc_coordinate,
        fcc_energy,
        color=COLORS["blue"],
        marker="o",
        markersize=3.2,
        linewidth=LINE_MAIN,
    )
    ax.plot(
        bcc_coordinate,
        bcc_energy,
        color=COLORS["vermillion"],
        marker="s",
        markerfacecolor="white",
        linestyle="--",
        markersize=3.2,
        linewidth=LINE_MAIN,
    )
    # 중앙 tetrahedral basin의 정의는 캡션에 둡니다. 곡선 위 화살표와 글자를 제거해
    # 에너지 경로 자체를 가리지 않도록 했습니다.
    ax.set_xlabel("Normalized reaction coordinate")
    ax.set_ylabel(r"Relative energy, $\Delta E$ (eV)")
    ax.set_ylim(-0.02, 0.78)
    panel_title(ax, "(a)")
    style_axis(ax, grid_axis="y")

    # ------------------------------------------------------------------
    # (b) 두 uMLIP과 독립 DFT의 정적 migration barrier
    # ------------------------------------------------------------------
    ax = axes[0, 1]
    mace_fcc = float(neb.loc[neb["system"] == "fcc_full", "barrier"].iloc[0])
    mace_bcc = float(neb.loc[neb["system"] == "bcc", "barrier"].iloc[0])
    # 'this work'는 캡션이 이미 설명하므로 범주축에서는 방법명만 남깁니다.
    # 긴 두 줄 레이블을 줄이면 첫 범주가 y축과 붙어 보이는 현상도 함께 줄어듭니다.
    method_labels = ["MACE-OMat-0", "CHGNet", "DFT [16]"]
    fcc_barriers = np.array([mace_fcc, 0.2434, 0.4400])
    bcc_barriers = np.array([mace_bcc, 0.0300, 0.0880])
    # 세 범주를 축의 왼쪽 경계에서 안쪽으로 0.35만큼 옮깁니다. 첫 레이블이 가장 길기
    # 때문에 단순한 np.arange(3)보다 이 배치가 y축 제목/축선과 확실히 분리됩니다.
    x_pos = np.array([0.35, 1.35, 2.35])
    for x_value, low, high in zip(x_pos, bcc_barriers, fcc_barriers):
        ax.plot([x_value, x_value], [low, high], color="#AFAFAF", linewidth=LINE_AUX, zorder=1)
    ax.scatter(x_pos, fcc_barriers, s=30, marker="o", color=COLORS["blue"], zorder=3)
    ax.scatter(
        x_pos,
        bcc_barriers,
        s=30,
        marker="s",
        facecolors="white",
        edgecolors=COLORS["vermillion"],
        linewidths=LINE_MAIN,
        zorder=3,
    )
    ax.set_xticks(x_pos, method_labels)
    # 왼쪽 0.80, 오른쪽 0.20의 데이터단위 여백을 명시합니다. 첫 범주의 중심은
    # 축 폭의 약 27% 위치이므로 'MACE-OMat-0'의 왼쪽 끝도 y축에서 충분히 떨어집니다.
    ax.set_xlim(-0.45, 2.55)
    ax.tick_params(axis="x", pad=4.5)
    ax.set_ylabel(r"Migration barrier, $E_{\mathrm{m}}$ (eV)")
    ax.set_ylim(0, 0.82)
    panel_title(ax, "(b)")
    style_axis(ax, grid_axis="y")

    # 아래 두 MD 패널의 공통 온도/격자 규칙입니다.
    temperatures = np.array([298, 400, 500])
    lattice_offset = {"fcc": -7.0, "bcc": 7.0}
    seed_jitter = np.array([-2.4, -0.8, 0.8, 2.4])
    lattice_specs = {
        "fcc": (COLORS["blue"], "o", "-"),
        "bcc": (COLORS["vermillion"], "s", "--"),
    }
    # panel (c)에서만 온도를 구분하는 선 모양입니다. lattice는 색으로 이미 구분되므로
    # 같은 색 안의 세 온도에 실선/긴 파선/점선을 사용합니다.
    temperature_linestyles = {
        298: "-",
        400: (0, (5, 2)),
        500: (0, (1.4, 1.5)),
    }

    # ------------------------------------------------------------------
    # (c) 시간분해 ensemble mean-squared displacement
    # ------------------------------------------------------------------
    ax = axes[1, 0]
    for lattice, (color, _marker, _linestyle) in lattice_specs.items():
        for temperature in temperatures:
            subset = md_time_series[
                (md_time_series["lattice"] == lattice)
                & (md_time_series["T"] == temperature)
            ]
            # 같은 time_ps의 네 seed를 열로 펴서 평균과 25-75% 사분위 범위를 계산합니다.
            pivot = subset.pivot(index="time_ps", columns="seed", values="msd").sort_index()
            time_ps = pivot.index.to_numpy(dtype=float)
            mean_msd = pivot.mean(axis=1).to_numpy(dtype=float)
            q25 = pivot.quantile(0.25, axis=1).to_numpy(dtype=float)
            q75 = pivot.quantile(0.75, axis=1).to_numpy(dtype=float)
            ax.fill_between(
                time_ps,
                q25,
                q75,
                color=color,
                alpha=0.13,
                linewidth=0,
                zorder=1,
            )
            ax.plot(
                time_ps,
                mean_msd,
                color=color,
                linestyle=temperature_linestyles[temperature],
                linewidth=LINE_MAIN,
                zorder=2,
            )
    ax.set_yscale("log")
    ax.set_xlim(0, 50)
    ax.set_ylim(5e-4, 150)
    ax.set_xlabel(r"Time, $t$ (ps)")
    # MSD는 본문과 캡션에서 이미 정의했으므로 축에는 분야에서 통용되는 약어만 남깁니다.
    # 긴 "Mean-squared displacement"를 반복하면 회전된 y축 제목이 패널 높이를 넘어갑니다.
    ax.set_ylabel(r"MSD ($\mathrm{\AA}^2$)")
    # 온도 범례는 선 모양만 설명하므로 검은 대리선을 사용합니다. lattice 색 범례와
    # 역할을 섞지 않기 위해 데이터 영역이 아닌 Figure 아래 전용 줄에 둡니다.
    temperature_handles = [
        Line2D(
            [0],
            [0],
            color=COLORS["black"],
            linestyle=temperature_linestyles[temperature],
            linewidth=LINE_MAIN,
            label=f"{temperature} K",
        )
        for temperature in temperatures
    ]
    fig.legend(
        handles=temperature_handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.015),
        ncol=3,
        frameon=False,
        handlelength=1.8,
        columnspacing=1.5,
    )
    panel_title(ax, "(c)")
    style_axis(ax, grid_axis="y")

    # ------------------------------------------------------------------
    # (d) 각 궤적의 초기자리 체류율과 온도별 중앙값
    # ------------------------------------------------------------------
    ax = axes[1, 1]
    for lattice, (color, marker, linestyle) in lattice_specs.items():
        medians = []
        for temperature in temperatures:
            values = md.loc[
                (md["Lattice"] == lattice) & (md["T"] == temperature), "cage_frac"
            ].sort_index().to_numpy()
            ax.scatter(
                temperature + lattice_offset[lattice] + seed_jitter[: len(values)],
                values,
                s=22,
                marker=marker,
                facecolors="white" if lattice == "bcc" else color,
                edgecolors=color,
                linewidths=LINE_MAIN,
                zorder=3,
            )
            medians.append(np.median(values))
        ax.plot(
            temperatures + lattice_offset[lattice],
            medians,
            color=color,
            marker=marker,
            markerfacecolor="white" if lattice == "bcc" else color,
            linestyle=linestyle,
            markersize=MARKER_SIZE,
            linewidth=LINE_MAIN,
        )
    ax.set_ylim(-0.03, 1.08)
    ax.set_xlabel(r"Temperature, $T$ (K)")
    ax.set_ylabel(r"Initial-site residence fraction, $f_{\mathrm{res}}$")
    ax.set_xticks(temperatures)
    panel_title(ax, "(d)")
    style_axis(ax, grid_axis="y")
    return save_figure(fig, "FIG4_lattice_mobility")


# =============================================================================
# 8. 실행과 검수 요약
# =============================================================================

def print_output_summary(all_warnings: list[str]) -> None:
    """생성된 파일의 픽셀 크기와 자동 글자 검사 결과를 콘솔에 출력합니다.

    이 함수는 Figure 모양을 바꾸지 않습니다. PNG 크기가 예상과 다른지, SVG가 모두
    생성됐는지, 글자 겹침 경고가 있는지를 마지막에 한 번에 확인하는 용도입니다.
    """
    print("\n생성 완료:")
    for path in sorted(OUTPUT_DIR.glob("*.png")):
        # 배열 shape은 [높이, 폭, 색상채널] 순서이므로 출력할 때 폭을 먼저 씁니다.
        image = plt.imread(path)
        print(f"  {path.name}: {image.shape[1]} × {image.shape[0]} px")
    for path in sorted(OUTPUT_DIR.glob("*.svg")):
        print(f"  {path.name}: editable SVG")
    if all_warnings:
        print("\n[글자 겹침/잘림 자동검사 경고]")
        for warning in all_warnings:
            # Windows 기본 CP949 콘솔에서도 깨지지 않게 유니코드 음수기호를 ASCII로 바꿉니다.
            print(f"  - {warning.replace('−', '-')}")
    else:
        print("\n글자 겹침/잘림 자동검사: 경고 없음")


def main() -> None:
    """Graphical Abstract와 Fig. 1-4를 순서대로 생성합니다.

    특정 그림만 시험하려면 아래 warnings.extend 줄 중 원하는 것만 남기고 나머지를
    임시로 주석 처리하십시오. 예를 들어 Figure 4만 만들려면 make_figure_4 줄만 남깁니다.
    작업이 끝나면 다섯 줄을 모두 되돌려 전체 그림과 겹침 검사를 다시 실행하십시오.
    """
    # 전역 서체·글자·선·축 스타일을 먼저 적용합니다.
    configure_matplotlib()
    # 세 CSV를 한 번만 읽어 각 Figure 함수에 필요한 데이터만 전달합니다.
    sites, neb, md = load_data()
    # Figure 4(c)의 시간분해 MSD를 위해 24개 체크포인트를 긴 형식으로 읽습니다.
    md_time_series = load_md_time_series()
    # 각 Figure의 겹침/잘림 경고를 한 목록에 모읍니다.
    warnings: list[str] = []
    # 아래 순서는 출력 파일 정렬과 무관하지만 원고에서 등장하는 순서로 배치했습니다.
    warnings.extend(make_graphical_abstract(sites, neb))
    warnings.extend(make_figure_1(sites))
    warnings.extend(make_figure_2(sites))
    warnings.extend(make_figure_3(sites))
    warnings.extend(make_figure_4(neb, md, md_time_series))
    print_output_summary(warnings)


if __name__ == "__main__":
    # 이 파일을 직접 실행할 때만 main()을 호출합니다.
    # 다른 Python 파일에서 import하면 자동 생성되지 않으므로 함수별 재사용이 가능합니다.
    main()


# =============================================================================
# 한 Figure만 빠르게 시험하는 방법
# =============================================================================
#
# 아래 예시는 설명용이므로 모두 주석 처리되어 있습니다.
# main() 안의 다섯 Figure 호출을 직접 고치지 않고 한 그림만 시험하려면,
# 별도의 Python 파일을 같은 폴더에 만들고 다음처럼 작성하십시오.
#
#   from generate_all_ijhe_figures_v12 import configure_matplotlib, load_data, load_md_time_series
#   from generate_all_ijhe_figures_v12 import make_figure_4, print_output_summary
#
#   configure_matplotlib()                 # 전역 IJHE 스타일을 먼저 적용합니다.
#   sites, neb, md = load_data()           # 입력 자료를 읽습니다.
#   md_time_series = load_md_time_series() # 24개 MD 체크포인트를 읽습니다.
#   warnings = make_figure_4(neb, md, md_time_series)  # Figure 4만 생성합니다.
#   print_output_summary(warnings)         # 픽셀 크기와 글자 겹침 경고를 확인합니다.
#
# Figure 1은 make_figure_1(sites), Figure 2는 make_figure_2(sites), Figure 3은
# make_figure_3(sites), Graphical Abstract는 make_graphical_abstract(sites, neb)를
# 같은 자리에 넣으면 됩니다. 최종 제출 전에는 이 원본 파일을 직접 실행해 다섯 그림을
# 한 번에 다시 생성하고 전체 자동검사 결과가 '경고 없음'인지 확인하십시오.
