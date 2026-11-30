from pathlib import Path
import pandas as pd
import streamlit as st

# 현재 파이썬 파일이 있는 page 폴더
PAGE_DIR = Path(__file__).resolve().parent

# page 폴더의 상위 프로젝트 폴더
PROJECT_DIR = PAGE_DIR.parent

# 자주 사용하는 CSV 파일 이름 후보
CSV_NAMES = [
    "수행평가_인공지능.csv",
    "수행평가_인공지능(1).csv",
    "franchise_drink_dessert_top3_sources_hollys (1).csv",
    "franchise_drink_dessert_top3_sources_hollys.csv",
]

# 먼저 상위 폴더에서 파일 이름을 확인
CSV_PATH = next(
    (PROJECT_DIR / name for name in CSV_NAMES
     if (PROJECT_DIR / name).is_file()),
    None
)

# 상위 폴더의 하위 폴더까지 검색
if CSV_PATH is None:
    found_files = [
        path for path in PROJECT_DIR.rglob("*.csv")
        if path.is_file()
    ]

    if len(found_files) == 1:
        CSV_PATH = found_files[0]

# 파일을 찾지 못한 경우 위치와 발견된 파일을 표시
if CSV_PATH is None:
    st.error("CSV 파일을 찾지 못했습니다.")
    st.write("파이썬 파일 위치:", PAGE_DIR)
    st.write("검색한 프로젝트 폴더:", PROJECT_DIR)
    st.write("검색된 CSV 파일 목록:")

    csv_list = list(PROJECT_DIR.rglob("*.csv"))

    if csv_list:
        for file in csv_list:
            st.write(str(file))
    else:
        st.write("검색 범위 안에 CSV 파일이 없습니다.")

    st.stop()

# CSV 파일 읽기
try:
    df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
except UnicodeDecodeError:
    df = pd.read_csv(CSV_PATH, encoding="cp949")

st.success(f"CSV 파일을 찾았습니다: {CSV_PATH.name}")
