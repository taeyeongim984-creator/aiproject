
from pathlib import Path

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
st.caption("5개 카페의 음료와 디저트 메뉴를 확인하고 나만의 조합을 골라 보세요.")


# ==========================================
# 2. CSV 파일 경로 찾기
#    py 파일: page 폴더
#    CSV 파일: page 폴더의 상위 프로젝트 폴더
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

# 우선 상위 폴더에서 지정한 파일명을 검색
CSV_PATH = None

for filename in CSV_NAMES:
    candidate = PROJECT_DIR / filename
    if candidate.is_file():
        CSV_PATH = candidate
        break

# 지정한 이름으로 못 찾으면 상위 폴더 내부를 검색
if CSV_PATH is None:
    ignored_dirs = {".git", ".venv", "venv", "__pycache__"}

    csv_files = [
        path
        for path in PROJECT_DIR.rglob("*.csv")
        if path.is_file()
        and not any(part in ignored_dirs for part in path.parts)
    ]

    # CSV가 하나만 발견된 경우에만 자동 선택
    if len(csv_files) == 1:
        CSV_PATH = csv_files[0]

if CSV_PATH is None:
    st.error("CSV 파일을 자동으로 선택하지 못했습니다.")
    st.write("파이썬 파일 위치:", str(PAGE_DIR))
    st.write("검색한 상위 폴더:", str(PROJECT_DIR))

    if "csv_files" in locals() and csv_files:
        st.warning("발견된 CSV 파일이 여러 개입니다. 아래 목록을 확인해 주세요.")
        for path in csv_files:
            st.write(str(path))
    else:
        st.warning(
            "CSV 파일이 프로젝트 폴더 안에 있는지, "
            "GitHub 저장소에 업로드되어 있는지 확인해 주세요."
        )

    st.stop()


# ==========================================
# 3. CSV 읽기 및 한글 인코딩 처리
# ==========================================
df = None
read_errors = []

for encoding in ["utf-8-sig", "utf-8", "cp949", "euc-kr"]:
    try:
        df = pd.read_csv(CSV_PATH, encoding=encoding)
        break
    except (UnicodeDecodeError, pd.errors.ParserError) as error:
        read_errors.append(str(error))

if df is None:
    st.error("CSV 파일을 읽지 못했습니다. 파일 인코딩을 확인해 주세요.")
    st.stop()

# 열 이름 앞뒤의 공백 제거
df.columns = df.columns.astype(str).str.strip()

required_columns = [
    "프랜차이즈",
    "구분",
    "순위",
    "메뉴명",
    "데이터기간",
    "순위기준",
    "출처",
    "출처URL",
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    st.error(f"CSV에 필요한 열이 없습니다: {', '.join(missing_columns)}")
    st.write("현재 CSV 열:", list(df.columns))
    st.stop()

# 문자열 데이터 정리
for column in [
    "프랜차이즈",
    "구분",
    "메뉴명",
    "데이터기간",
    "순위기준",
    "출처",
    "출처URL",
]:
    df[column] = df[column].fillna("").astype(str).str.strip()

# 순위가 비어 있거나 공개되지 않은 메뉴는 결측치로 처리
df["순위"] = pd.to_numeric(df["순위"], errors="coerce")

# 메뉴명이 없는 행은 제외
df = df[df["메뉴명"] != ""].copy()

# CSV에 '비고' 열이 있을 경우 사용
if "비고" not in df.columns:
    df["비고"] = ""

df["비고"] = df["비고"].fillna("").astype(str).str.strip()

st.success(f"데이터를 불러왔습니다: {CSV_PATH.name}")


# ==========================================
# 4. 카페 선택
# ==========================================
preferred_brands = [
    "메가커피",
    "스타벅스",
    "투썸플레이스",
    "할리스",
    "빽다방",
]

available_brands = df["프랜차이즈"].dropna().unique().tolist()

brands = [
    brand for brand in preferred_brands
    if brand in available_brands
]

# CSV에 추가 브랜드가 있으면 함께 표시
brands += [
    brand for brand in available_brands
    if brand not in brands
]

if not brands:
    st.error("CSV에서 카페 이름을 찾을 수 없습니다.")
    st.stop()

selected_brand = st.selectbox(
    "🏪 카페를 선택하세요",
    brands,
)


# ==========================================
# 5. 선택한 카페의 메뉴 가져오기
# ==========================================
brand_df = df[df["프랜차이즈"] == selected_brand].copy()


def get_menu_data(category):
    """선택한 카페와 메뉴 구분에 맞는 자료를 반환합니다."""
    result = brand_df[
        brand_df["구분"].str.contains(
            category,
            case=False,
            na=False,
        )
    ].copy()

    # 공개된 순위가 있는 메뉴를 먼저 표시
    result["_원래순서"] = range(len(result))
    result = result.sort_values(
        by=["순위", "_원래순서"],
        na_position="last",
    )

    return result


drink_df = get_menu_data("음료")
dessert_df = get_menu_data("디저트")


# ==========================================
# 6. TOP 3 메뉴 표시
# ==========================================
def show_top3(data, title):
    st.subheader(title)

    if data.empty:
        st.info("해당 카테고리의 메뉴 자료가 없습니다.")
        return

    top3 = data.head(3)

    for _, item in top3.iterrows():
        rank = item["순위"]
        menu_name = item["메뉴명"]

        if pd.notna(rank):
            rank_text = f"{int(rank)}위"
        else:
            rank_text = "순위 미공개"

        with st.container(border=True):
            st.markdown(f"**{rank_text} · {menu_name}**")

            if item["데이터기간"]:
                st.caption(f"자료 기간: {item['데이터기간']}")

            if item["순위기준"]:
                st.write(f"자료 기준: {item['순위기준']}")

            if item["비고"]:
                st.caption(item["비고"])

            if item["출처URL"].startswith(("https://", "http://")):
                st.markdown(
                    f"[출처: {item['출처'] or '자료 확인'}]"
                    f"({item['출처URL']})"
                )
            elif item["출처"]:
                st.caption(f"출처: {item['출처']}")


# 두 열로 음료와 디저트 나란히 표시
drink_col, dessert_col = st.columns(2)

with drink_col:
    show_top3(drink_df, "🥤 음료 TOP 3")

with dessert_col:
    show_top3(dessert_df, "🍰 디저트 TOP 3")


# ==========================================
# 7. 음료 + 디저트 조합 추천
# ==========================================
st.divider()
st.header("✨ 나만의 음료 + 디저트 조합")

if not drink_df.empty and not dessert_df.empty:
    drink_options = drink_df["메뉴명"].drop_duplicates().tolist()
    dessert_options = dessert_df["메뉴명"].drop_duplicates().tolist()

    left, right = st.columns(2)

    with left:
        chosen_drink = st.selectbox(
            "🥤 음료 선택",
            drink_options,
            key="chosen_drink",
        )

    with right:
        chosen_dessert = st.selectbox(
            "🍰 디저트 선택",
            dessert_options,
            key="chosen_dessert",
        )

    if st.button("🍽️ 나의 조합 확인", use_container_width=True):
        st.subheader("오늘의 카페 조합")

        st.markdown(
            f"### ☕ {selected_brand}\n"
            f"- 음료: **{chosen_drink}**\n"
            f"- 디저트: **{chosen_dessert}**"
        )

        st.success(
            f"{chosen_drink}와 {chosen_dessert} 조합을 선택했어요!"
        )
        st.caption(
            "이 조합은 선택한 메뉴를 함께 즐기기 위한 추천이며, "
            "실제 판매량으로 검증된 최적 조합을 뜻하지는 않습니다."
        )
else:
    st.info("음료와 디저트 자료가 모두 있어야 조합을 선택할 수 있습니다.")


# ==========================================
# 8. 데이터 전체 보기
# ==========================================
with st.expander("📋 선택한 카페의 전체 데이터 보기"):
    st.dataframe(
        brand_df[
            [
                "프랜차이즈",
                "구분",
                "순위",
                "메뉴명",
                "데이터기간",
                "순위기준",
                "출처",
                "출처URL",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

st.caption(
    "※ 메뉴 순위와 자료 기간은 CSV에 기록된 출처 기준입니다. "
    "순위가 공개되지 않은 메뉴는 순위 미공개로 표시합니다."
)
