
from pathlib import Path
from itertools import product

import pandas as pd
import streamlit as st


# ==========================================
# 1. 페이지 설정
# ==========================================
st.set_page_config(
    page_title="카페 음료·디저트 TOP 3",
    page_icon="☕",
    layout="wide",
)

st.title("☕ 프랜차이즈 카페 메뉴 추천")
st.caption(
    "카페를 선택하면 음료 TOP 3, 디저트 TOP 3와 "
    "나만의 추천 조합 3개를 자동으로 보여 줍니다."
)


# ==========================================
# 2. CSV 파일 경로 찾기
# py 파일: pages 폴더
# CSV 파일: 상위 프로젝트 폴더
# ==========================================
PAGE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = PAGE_DIR.parent

CSV_NAMES = [
    "수행평가_인공지능.csv",
    "수행평가_인공지능(1).csv",
    "수행평가 인공지능(1).csv",
    "franchise_drink_dessert_top3_sources_hollys (1).csv",
    "franchise_drink_dessert_top3_sources_hollys.csv",
]

CSV_PATH = None

# 지정된 파일명 먼저 확인
for filename in CSV_NAMES:
    candidate = PROJECT_DIR / filename
    if candidate.is_file():
        CSV_PATH = candidate
        break

# 지정된 파일을 찾지 못하면 상위 폴더에서 검색
if CSV_PATH is None:
    ignored_dirs = {
        ".git", ".venv", "venv", "__pycache__"
    }

    csv_files = [
        path
        for path in PROJECT_DIR.rglob("*.csv")
        if path.is_file()
        and not any(
            part in ignored_dirs
            for part in path.parts
        )
    ]

    # CSV 파일이 하나인 경우에만 자동 선택
    if len(csv_files) == 1:
        CSV_PATH = csv_files[0]

if CSV_PATH is None:
    st.error("CSV 파일을 찾을 수 없습니다.")
    st.write("파이썬 파일 폴더:", str(PAGE_DIR))
    st.write("CSV 검색 기준 폴더:", str(PROJECT_DIR))

    if "csv_files" in locals() and csv_files:
        st.warning(
            "CSV 파일이 여러 개 발견되었습니다. "
            "CSV_NAMES에 사용할 파일명을 추가해 주세요."
        )
        for path in csv_files:
            st.write(str(path))
    else:
        st.info(
            "CSV 파일이 GitHub 프로젝트의 상위 폴더에 "
            "업로드되어 있는지 확인해 주세요."
        )

    st.stop()


# ==========================================
# 3. CSV 읽기 및 한글 인코딩 처리
# ==========================================
df = None

for encoding in ["utf-8-sig", "utf-8", "cp949", "euc-kr"]:
    try:
        df = pd.read_csv(C
