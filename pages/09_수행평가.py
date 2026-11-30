
from pathlib import Path
from itertools import product

import pandas as pd
import streamlit as st


# 1. 페이지 설정
st.set_page_config(
    page_title="카페 음료·디저트 추천",
    page_icon="☕",
    layout="wide",
)

st.title("☕ 프랜차이즈 카페 메뉴 추천")
st.caption("카페를 선택하면 메뉴 TOP 3와 추천 조합 3개를 보여 줍니다.")


# 2. CSV 파일 찾기
# py 파일은 pages 폴더, CSV는 상위 폴더에 위치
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

for filename in CSV_NAMES:
    candidate = PROJECT_DIR / filename
    if candidate.is_file():
        CSV_PATH = candidate
        break

# 지정한 파일명이 없으면 CSV가 하나일 때 자동 선택
if CSV_PATH is None:
    ignored_dirs = {".git", ".venv", "venv", "__pycache__"}
    csv_files = [
        path for path in PROJECT_DIR.rglob("*.csv")
        if path.is_file()
        and not any(part in ignored_dirs for part in path.parts)
    ]

    if len(csv_files) == 1:
        CSV_PATH = csv_files[0]

if CSV_PATH is None:
    st.error("CSV 파일을 찾을 수 없습니다.")
    st.write("py 파일 폴더:", str(PAGE_DIR))
    st.write("CSV 검색 폴더:", str(PROJECT_DIR))

    if "csv_files" in locals() and csv_files:
        st.warning("CSV 파일이 여러 개 발견되었습니다.")
        for path in csv_files:
            st.write(str(path))
    else:
        st.info("CSV 파일이 GitHub 저장소의 상위 폴더에 있는지 확인하세요.")

    st.stop()


# 3. CSV 읽기
df = None

for encoding in ["utf-8-sig", "utf-8", "cp949", "euc-kr"]:
    try:
        df = pd.read_csv(CSV_PATH, encoding=encoding)
        break
    except (UnicodeDecodeError, pd.errors.ParserError):
        continue

if df is None:
    st.error("CSV 파일을 읽지 못했습니다. 인코딩을 확인해 주세요.")
    st.stop()

df.columns = df.columns.astype(str).str.strip()

required_columns = [
    "프랜차이즈", "구분", "순위", "메뉴명",
    "데이터기간", "순위기준", "출처", "출처URL",
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    st.error("CSV에 필요한 열이 없습니다: " + ", ".join(missing))
    st.write("현재 CSV 열:", list(df.columns))
    st.stop()

for col in [
    "프랜차이즈", "구분", "메뉴명",
    "데이터기간", "순위기준", "출처", "출처URL",
]:
    df[col] = df[col].fillna("").astype(str).str.strip()

df["순위"] = pd.to_numeric(df["순위"], errors="coerce")
df = df[df["메뉴명"] != ""].copy()

if "비고" not in df.columns:
    df["비고"] = ""

df["비고"] = df["비고"].fillna("").astype(str).str.strip()

st.success(f"CSV 로드 완료: {CSV_PATH.name}")


# 4. 카페 선택
preferred_brands = [
    "메가커피", "스타벅스", "투썸플레이스", "할리스", "빽다방"
]

available_brands = [
    name for name in df["프랜차이즈"].unique().tolist()
    if name
]

brands = [name for name in preferred_brands if name in available_brands]
brands += [name for name in available_brands if name not in brands]

if not brands:
    st.error("CSV에서 카페 이름을 찾을 수 없습니다.")
    st.stop()

selected_brand = st.selectbox("🏪 카페를 선택하세요", brands)

brand_df = df[df["프랜차이즈"] == selected_brand].copy()


# 5. 음료 및 디저트 데이터 정리
def get_menu_data(category):
    result = brand_df[
        brand_df["구분"].str.contains(category, case=False, na=False)
    ].copy()

    result["_순서"] = range(len(result))
    result = result.sort_values(
        ["순위", "_순서"],
        na_position="last",
    )

    # 같은 메뉴가 여러 번 있으면 한 번만 사용
    result = result.drop_duplicates(subset=["메뉴명"])
    return result.drop(columns=["_순서"])


drink_df = get_menu_data("음료")
dessert_df = get_menu_data("디저트")


# 6. TOP 3 표시
def show_top3(data, title):
    st.subheader(title)

    if data.empty:
        st.info("해당 메뉴 자료가 없습니다.")
        return

    for _, item in data.head(3).iterrows():
        rank = item["순위"]
        rank_text = f"{int(rank)}위" if pd.notna(rank) else "순위 미공개"

        with st.container(border=True):
            st.markdown(f"**{rank_text} · {item['메뉴명']}**")

            if item["데이터기간"]:
                st.caption(f"자료 기간: {item['데이터기간']}")

            if item["순위기준"]:
                st.write(f"자료 기준: {item['순위기준']}")

            if item["비고"]:
                st.caption(item["비고"])

            url = item["출처URL"]
            source = item["출처"] or "자료 확인"

            if url.startswith(("https://", "http://")):
                st.markdown(f"[출처: {source}]({url})")
            elif item["출처"]:
                st.caption(f"출처: {item['출처']}")


drink_col, dessert_col = st.columns(2)

with drink_col:
    show_top3(drink_df, "🥤 음료 TOP 3")

with dessert_col:
    show_top3(dessert_df, "🍰 디저트 TOP 3")


# 7. 자동 추천 조합 3개
st.divider()
st.header("✨ 이 카페의 추천 조합 3가지")

if not drink_df.empty and not dessert_df.empty:
    # 공개 순위가 높은 메뉴를 우선하여 후보를 구성
    drinks = drink_df.head(3).to_dict("records")
    desserts = dessert_df.head(3).to_dict("records")

    # 가능한 조합을 만들고 순위 합계가 낮은 조합부터 정렬
    combinations = []

    for drink, dessert in product(drinks, desserts):
        drink_rank = drink["순위"]
        dessert_rank = dessert["순위"]

        # 순위 미공개 메뉴는 순위 4로 취급
        dr = int(drink_rank) if pd.notna(drink_rank) else 4
        de = int(dessert_rank) if pd.notna(dessert_rank) else 4

        combinations.append({
            "drink": drink,
            "dessert": dessert,
            "score": dr + de,
            "drink_rank": dr,
            "dessert_rank": de,
        })

    combinations.sort(
        key=lambda x: (
            x["score"],
            x["drink_rank"],
            x["dessert_rank"],
        )
    )

    # 음료와 디저트가 겹치지 않는 조합을 먼저 선정
    recommendations = []
    used_drinks = set()
    used_desserts = set()

    for item in combinations:
        drink_name = item["drink"]["메뉴명"]
        dessert_name = item["dessert"]["메뉴명"]

        if drink_name in used_drinks or dessert_name in used_desserts:
            continue

        recommendations.append(item)
        used_drinks.add(drink_name)
        used_desserts.add(dessert_name)

        if len(recommendations) == 3:
            break

    # 서로 다른 조합을 3개 만들기 어려울 때 나머지 조합으로 채움
    if len(recommendations) < 3:
        selected_pairs = {
            (x["drink"]["메뉴명"], x["dessert"]["메뉴명"])
            for x in recommendations
        }

        for item in combinations:
            pair = (
                item["drink"]["메뉴명"],
                item["dessert"]["메뉴명"],
            )

            if pair in selected_pairs:
                continue

            recommendations.append(item)
            selected_pairs.add(pair)

            if len(recommendations) == 3:
                break

    if not recommendations:
        st.info("추천할 수 있는 조합이 없습니다.")
    else:
        for i, item in enumerate(recommendations, start=1):
            drink_name = item["drink"]["메뉴명"]
            dessert_name = item["dessert"]["메뉴명"]

            with st.container(border=True):
                st.markdown(f"### {i}. ☕ 추천 조합")

                left, right = st.columns(2)

                with left:
                    st.markdown("**🥤 음료**")
                    st.markdown(f"### {drink_name}")

                with right:
                    st.markdown("**🍰 디저트**")
                    st.markdown(f"### {dessert_name}")

                st.caption(
                    "각 메뉴의 CSV 순위를 바탕으로 자동 구성한 조합입니다."
                )

        st.caption(
            "추천 조합은 메뉴별 순위를 활용한 자동 추천입니다. "
            "실제 맛의 궁합이나 함께 판매된 실적을 검증한 결과는 아닙니다."
        )

elif not drink_df.empty:
    st.info(f"추천 음료: {drink_df.iloc[0]['메뉴명']}")
    st.warning("디저트 자료가 없어 추천 조합 3개를 만들 수 없습니다.")

elif not dessert_df.empty:
    st.info(f"추천 디저트: {dessert_df.iloc[0]['메뉴명']}")
    st.warning("음료 자료가 없어 추천 조합 3개를 만들 수 없습니다.")

else:
    st.warning("선택한 카페의 음료와 디저트 자료가 없습니다.")


# 8. 전체 데이터 보기
with st.expander("📋 선택한 카페의 전체 데이터 보기"):
    st.dataframe(
        brand_df[
            [
                "프랜차이즈", "구분", "순위", "메뉴명",
                "데이터기간", "순위기준", "출처", "출처URL",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

st.caption(
    "※ 메뉴 순위와 자료 기간은 CSV에 기록된 출처 기준입니다. "
    "카페를 바꾸면 추천 조합도 자동으로 변경됩니다."
)
