
import math
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st
from geopy.geocoders import Nominatim


# ==================================================
# 1. 기본 설정
# ==================================================
st.set_page_config(
    page_title="우리 동네 3일 기상예보",
    page_icon="🌤️",
    layout="wide",
)

st.title("🌤️ 우리 동네 3일 기상예보")
st.write("지역을 선택하면 오늘부터 3일간의 날씨를 확인할 수 있어요.")

KST = ZoneInfo("Asia/Seoul")

API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0/getVilageFcst"
)


# ==================================================
# 2. 지역 목록
# ==================================================
REGIONS = {
    "서울특별시": [
        "종로구", "중구", "용산구", "성동구", "광진구",
        "동대문구", "중랑구", "성북구", "강북구", "도봉구",
        "노원구", "은평구", "서대문구", "마포구", "양천구",
        "강서구", "구로구", "금천구", "영등포구", "동작구",
        "관악구", "서초구", "강남구", "송파구", "강동구",
    ],
    "부산광역시": [
        "중구", "서구", "동구", "영도구", "부산진구",
        "동래구", "남구", "북구", "해운대구", "사하구",
        "금정구", "강서구", "연제구", "수영구", "사상구",
        "기장군",
    ],
    "대구광역시": [
        "중구", "동구", "서구", "남구", "북구",
        "수성구", "달서구", "달성군", "군위군",
    ],
    "인천광역시": [
        "중구", "동구", "미추홀구", "연수구", "남동구",
        "부평구", "계양구", "서구", "강화군", "옹진군",
    ],
    "광주광역시": [
        "동구", "서구", "남구", "북구", "광산구",
    ],
    "대전광역시": [
        "동구", "중구", "서구", "유성구", "대덕구",
    ],
    "울산광역시": [
        "중구", "남구", "동구", "북구", "울주군",
    ],
    "세종특별자치시": [
        "세종시",
    ],
    "경기도": [
        "수원시", "성남시", "의정부시", "안양시", "부천시",
        "광명시", "평택시", "동두천시", "안산시", "고양시",
        "과천시", "구리시", "남양주시", "오산시", "시흥시",
        "군포시", "의왕시", "하남시", "용인시", "파주시",
        "이천시", "안성시", "김포시", "화성시", "광주시",
        "양주시", "포천시", "여주시", "연천군", "가평군",
        "양평군",
    ],
    "강원특별자치도": [
        "춘천시", "원주시", "강릉시", "동해시", "태백시",
        "속초시", "삼척시", "홍천군", "횡성군", "영월군",
        "평창군", "정선군", "철원군", "화천군", "양구군",
        "인제군", "고성군", "양양군",
    ],
    "충청북도": [
        "청주시", "충주시", "제천시", "보은군", "옥천군",
        "영동군", "증평군", "진천군", "괴산군", "음성군",
        "단양군",
    ],
    "충청남도": [
        "천안시", "공주시", "보령시", "아산시", "서산시",
        "논산시", "계룡시", "당진시", "금산군", "부여군",
        "서천군", "청양군", "홍성군", "예산군", "태안군",
    ],
    "전북특별자치도": [
        "전주시", "군산시", "익산시", "정읍시", "남원시",
        "김제시", "완주군", "진안군", "무주군", "장수군",
        "임실군", "순창군", "고창군", "부안군",
    ],
    "전라남도": [
        "목포시", "여수시", "순천시", "나주시", "광양시",
        "담양군", "곡성군", "구례군", "고흥군", "보성군",
        "화순군", "장흥군", "강진군", "해남군", "영암군",
        "무안군", "함평군", "영광군", "장성군", "완도군",
        "진도군", "신안군",
    ],
    "경상북도": [
        "포항시", "경주시", "김천시", "안동시", "구미시",
        "영주시", "영천시", "상주시", "문경시", "경산시",
        "의성군", "청송군", "영양군", "영덕군", "청도군",
        "고령군", "성주군", "칠곡군", "예천군", "봉화군",
        "울진군", "울릉군",
    ],
    "경상남도": [
        "창원시", "진주시", "통영시", "사천시", "김해시",
        "밀양시", "거제시", "양산시", "의령군", "함안군",
        "창녕군", "고성군", "남해군", "하동군", "산청군",
        "함양군", "거창군", "합천군",
    ],
    "제주특별자치도": [
        "제주시", "서귀포시",
    ],
}


# ==================================================
# 3. 지역 좌표 검색
# ==================================================
@st.cache_data(ttl=86400)
def get_coordinates(province, district):
    geolocator = Nominatim(
        user_agent="korean_weather_forecast_streamlit"
    )

    queries = [
        f"{district}, {province}, South Korea",
        f"{province} {district}, South Korea",
    ]

    for query in queries:
        try:
            result = geolocator.geocode(
                query,
                timeout=15,
                country_codes="kr",
            )

            if result is not None:
                return result.latitude, result.longitude

        except Exception:
            continue

    return None


# ==================================================
# 4. 위도·경도 -> 기상청 격자 좌표
# ==================================================
def convert_to_grid(latitude, longitude):
    re_value = 6371.00877
    grid = 5.0
    slat1 = 30.0
    slat2 = 60.0
    olon = 126.0
    olat = 38.0
    xo = 43
    yo = 136

    degrad = math.pi / 180.0
    re_value /= grid

    slat1 *= degrad
    slat2 *= degrad
    olon *= degrad
    olat *= degrad

    sn = (
        math.log(math.cos(slat1) / math.cos(slat2))
        / math.log(
            math.tan(math.pi / 4 + slat2 / 2)
            / math.tan(math.pi / 4 + slat1 / 2)
        )
    )

    sf = (
        math.tan(math.pi / 4 + slat1 / 2) ** sn
        * math.cos(slat1)
        / sn
    )

    ro = (
        re_value * sf
        / math.tan(math.pi / 4 + olat / 2) ** sn
    )

    ra = (
        re_value * sf
        / math.tan(
            math.pi / 4 + latitude * degrad / 2
        ) ** sn
    )

    theta = longitude * degrad - olon

    if theta > math.pi:
        theta -= 2 * math.pi

    if theta < -math.pi:
        theta += 2 * math.pi

    theta *= sn

    nx = int(
        math.floor(ra * math.sin(theta) + xo + 0.5)
    )

    ny = int(
        math.floor(ro - ra * math.cos(theta) + yo + 0.5)
    )

    return nx, ny


# ==================================================
# 5. 기상청 API 호출
# ==================================================
@st.cache_data(ttl=600)
def request_forecast(api_key, nx, ny, base_date, base_time):
    params = {
        "serviceKey": api_key,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny,
    }

    response = requests.get(
        API_URL,
        params=params,
        timeout=30,
    )
    response.raise_for_status()

    try:
        data = response.json()
    except ValueError as exc:
        raise ValueError(
            "API 응답을 JSON으로 읽을 수 없습니다. "
            "인증키와 API 응답 형식을 확인해 주세요."
        ) from exc

    response_data = data.get("response", {})
    header = response_data.get("header", {})

    if header.get("resultCode") != "00":
        raise ValueError(
            f"기상청 API 오류: {header.get('resultMsg', '원인 미상')}"
        )

    items = (
        response_data.get("body", {})
        .get("items", {})
        .get("item", [])
    )

    if not items:
        raise ValueError("기상청에서 예보 자료를 반환하지 않았습니다.")

    return pd.DataFrame(items)


# ==================================================
# 6. 가장 최근 발표된 예보 찾기
# ==================================================
def get_latest_forecast(api_key, nx, ny):
    now = datetime.now(KST)

    # 단기예보 발표 기준 시각
    base_hours = [2, 5, 8, 11, 14, 17, 20, 23]
    candidates = []

    for days_back in range(3):
        date = (now - timedelta(days=days_back)).date()

        for hour in base_hours:
            candidate = datetime(
                date.year,
                date.month,
                date.day,
                hour,
                tzinfo=KST,
            )

            # 발표 직후 자료 처리 지연을 고려
            if candidate <= now - timedelta(minutes=10):
                candidates.append(candidate)

    candidates.sort(reverse=True)
    errors = []

    for candidate in candidates:
        try:
            data = request_forecast(
                api_key,
                nx,
                ny,
                candidate.strftime("%Y%m%d"),
                candidate.strftime("%H00"),
            )

            return data, candidate

        except Exception as exc:
            errors.append(str(exc))

    detail = errors[0] if errors else "예보 자료가 없습니다."

    raise RuntimeError(
        "최신 예보를 가져오지 못했습니다. "
        f"인증키, 승인 상태, 호출 한도를 확인해 주세요. ({detail})"
    )


# ==================================================
# 7. 날씨 데이터 처리 함수
# ==================================================
def numeric_value(value):
    try:
        number = float(value)

        if pd.isna(number):
            return None

        return number

    except (TypeError, ValueError):
        return None


def mean_or_none(values):
    numbers = [
        numeric_value(value)
        for value in values
    ]

    numbers = [
        value for value in numbers
        if value is not None
    ]

    if not numbers:
        return None

    return sum(numbers) / len(numbers)


def format_temperature(value):
    if value is None:
        return "자료 없음"

    return f"{value:.1f}℃"


def format_percent(value):
    if value is None:
        return "자료 없음"

    return f"{value:.0f}%"


def sky_text(value):
    mapping = {
        "1": "맑음 ☀️",
        "3": "구름 많음 🌥️",
        "4": "흐림 ☁️",
    }

    return mapping.get(str(value), "자료 없음")


def format_rain(values):
    if not values:
        return "자료 없음"

    cleaned = [
        str(value).strip()
        for value in values
        if pd.notna(value)
    ]

    if not cleaned:
        return "자료 없음"

    meaningful = [
        value for value in cleaned
        if value not in ("강수없음", "0", "0.0", "-")
    ]

    if not meaningful:
        return "강수 없음"

    # 같은 강수량 범주가 반복되면 중복 표시하지 않음
    return " / ".join(dict.fromkeys(meaningful))


# ==================================================
# 8. 오늘부터 3일간 표 만들기
# ==================================================
def make_weather_table(df, today):
    df = df.copy()

    df["fcstDate"] = df["fcstDate"].astype(str)
    df["fcstTime"] = (
        df["fcstTime"].astype(str).str.zfill(4)
    )
    df["fcstValue"] = df["fcstValue"].astype(str)

    df["datetime"] = pd.to_datetime(
        df["fcstDate"] + df["fcstTime"],
        format="%Y%m%d%H%M",
        errors="coerce",
    )

    df = df.dropna(subset=["datetime"])

    end_date = today + timedelta(days=2)

    df = df[
        (df["datetime"].dt.date >= today)
        & (df["datetime"].dt.date <= end_date)
    ].copy()

    if df.empty:
        raise ValueError(
            "오늘부터 3일간의 예보 자료가 없습니다."
        )

    wide = df.pivot_table(
        index=["fcstDate", "fcstTime", "datetime"],
        columns="category",
        values="fcstValue",
        aggfunc="last",
    ).reset_index()

    # 시간대별 평균을 계산할 구간
    periods = {
        "아침": (6, 10),
        "정오": (11, 15),
        "저녁": (16, 21),
    }

    rows = []

    for offset in range(3):
        target_date = today + timedelta(days=offset)
        date_key = target_date.strftime("%Y%m%d")

        day_data = wide[
            wide["fcstDate"] == date_key
        ].copy()

        if day_data.empty:
            for period_name in periods:
                rows.append({
                    "날짜": target_date.strftime("%m월 %d일"),
                    "시간대": period_name,
                    "평균 기온": "자료 없음",
                    "하늘 상태": "자료 없음",
                    "강수확률": "자료 없음",
                    "강수량": "자료 없음",
                    "일 최저기온": "자료 없음",
                    "일 최고기온": "자료 없음",
                })

            continue

        # 일 최저·최고 기온은 해당 날짜의 TMN/TMX 예보값
        min_temp = mean_or_none(
            day_data["TMN"].tolist()
            if "TMN" in day_data.columns else []
        )

        max_temp = mean_or_none(
            day_data["TMX"].tolist()
            if "TMX" in day_data.columns else []
        )

        # 해당 일자의 기온 예보로 대체하지 않고,
        # 최저·최고 기온 자료가 없으면 자료 없음으로 표시
        for period_name, (start_hour, end_hour) in periods.items():
            part = day_data[
                day_data["datetime"].dt.hour.between(
                    start_hour, end_hour
                )
            ].copy()

            temp = mean_or_none(
                part["TMP"].tolist()
                if "TMP" in part.columns else []
            )

            pop = mean_or_none(
                part["POP"].tolist()
                if "POP" in part.columns else []
            )

            sky_values = (
                part["SKY"].dropna().astype(str).tolist()
                if "SKY" in part.columns else []
            )

            if sky_values:
                sky_mode = pd.Series(sky_values).mode()

                sky = (
                    sky_text(sky_mode.iloc[0])
                    if not sky_mode.empty else "자료 없음"
                )
            else:
                sky = "자료 없음"

            pcp_values = (
                part["PCP"].tolist()
                if "PCP" in part.columns else []
            )

            rows.append({
                "날짜": target_date.strftime("%m월 %d일"),
                "시간대": period_name,
                "평균 기온": format_temperature(temp),
                "하늘 상태": sky,
                "강수확률": format_percent(pop),
                "강수량": format_rain(pcp_values),
                "일 최저기온": format_temperature(min_temp),
                "일 최고기온": format_temperature(max_temp),
            })

    return pd.DataFrame(rows)


# ==================================================
# 9. 지역 선택 화면
# ==================================================
col1, col2 = st.columns(2)

with col1:
    province = st.selectbox(
        "① 시·도 선택",
        options=list(REGIONS.keys()),
    )

with col2:
    district = st.selectbox(
        "② 시·군·구 선택",
        options=REGIONS[province],
    )

show_forecast = st.button(
    "🌦️ 3일 예보 확인하기",
    type="primary",
    use_container_width=True,
)


# ==================================================
# 10. 예보 실행
# ==================================================
if show_forecast:
    try:
        api_key = st.secrets["kma_api"]

        if not str(api_key).strip():
            st.error("Secrets의 kma_api 값이 비어 있습니다.")
            st.stop()

        with st.spinner("지역과 최신 예보를 확인하고 있습니다..."):
            coordinates = get_coordinates(
                province,
                district,
            )

            if coordinates is None:
                st.error(
                    "지역 좌표를 찾지 못했습니다. "
                    "잠시 후 다시 시도해 주세요."
                )
                st.stop()

            latitude, longitude = coordinates

            nx, ny = convert_to_grid(
                latitude,
                longitude,
            )

            forecast_df, base_datetime = get_latest_forecast(
                api_key,
                nx,
                ny,
            )

            today = datetime.now(KST).date()

            weather_table = make_weather_table(
                forecast_df,
                today,
            )

        st.subheader(f"📍 {province} {district}")

        st.caption(
            "예보 발표 기준: "
            f"{base_datetime.strftime('%Y-%m-%d %H:%M')} "
            f"| 격자 좌표: NX {nx}, NY {ny}"
        )

        st.dataframe(
            weather_table,
            use_container_width=True,
            hide_index=True,
        )

        st.info(
            "아침은 06~10시, 정오는 11~15시, "
            "저녁은 16~21시입니다. "
            "평균 기온과 강수확률은 해당 시간대에 제공된 "
            "예보값을 평균합니다. 하늘 상태는 가장 자주 "
            "나타난 상태로 표시합니다. 강수량은 기상청이 "
            "제공한 시간대별 강수량 범주를 표시합니다."
        )

        st.caption(
            "자료 출처: 기상청 단기예보 조회서비스"
        )

    except KeyError:
        st.error(
            'API 키를 찾지 못했습니다. '
            'Streamlit Cloud Secrets에 '
            'kma_api = "발급받은 인증키"를 설정해 주세요.'
        )

    except requests.exceptions.Timeout:
        st.error(
            "기상청 API 응답 시간이 초과되었습니다. "
            "잠시 후 다시 시도해 주세요."
        )

    except requests.exceptions.RequestException as exc:
        st.error(f"API 통신 오류: {exc}")

    except Exception as exc:
        st.error(f"예보 처리 중 오류가 발생했습니다: {exc}")
