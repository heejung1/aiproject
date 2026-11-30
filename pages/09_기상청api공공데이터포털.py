import math
import time
from datetime import datetime, date, timedelta
from urllib.parse import unquote
from zoneinfo import ZoneInfo

import requests
import streamlit as st
from geopy.geocoders import Nominatim

# ------------------------------------------------------------
# 기본 설정
# ------------------------------------------------------------
st.set_page_config(
    page_title="오늘의 날씨",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

KST = ZoneInfo("Asia/Seoul")
BASE_URL = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0"

# 시·도별 시·군·구 목록
REGIONS = {
    "서울특별시": ["종로구", "중구", "용산구", "성동구", "광진구", "동대문구", "중랑구", "성북구", "강북구", "도봉구", "노원구", "은평구", "서대문구", "마포구", "양천구", "강서구", "구로구", "금천구", "영등포구", "동작구", "관악구", "서초구", "강남구", "송파구", "강동구"],
    "부산광역시": ["중구", "서구", "동구", "영도구", "부산진구", "동래구", "남구", "북구", "해운대구", "사하구", "금정구", "강서구", "연제구", "수영구", "사상구", "기장군"],
    "대구광역시": ["중구", "동구", "서구", "남구", "북구", "수성구", "달서구", "달성군", "군위군"],
    "인천광역시": ["중구", "동구", "미추홀구", "연수구", "남동구", "부평구", "계양구", "서구", "강화군", "옹진군"],
    "광주광역시": ["동구", "서구", "남구", "북구", "광산구"],
    "대전광역시": ["동구", "중구", "서구", "유성구", "대덕구"],
    "울산광역시": ["중구", "남구", "동구", "북구", "울주군"],
    "세종특별자치시": ["세종시"],
    "경기도": ["수원시", "성남시", "의정부시", "안양시", "부천시", "광명시", "평택시", "동두천시", "안산시", "고양시", "과천시", "구리시", "남양주시", "오산시", "시흥시", "군포시", "의왕시", "하남시", "용인시", "파주시", "이천시", "안성시", "김포시", "화성시", "광주시", "양주시", "포천시", "여주시", "연천군", "가평군", "양평군"],
    "강원특별자치도": ["춘천시", "원주시", "강릉시", "동해시", "태백시", "속초시", "삼척시", "홍천군", "횡성군", "영월군", "평창군", "정선군", "철원군", "화천군", "양구군", "인제군", "고성군", "양양군"],
    "충청북도": ["청주시", "충주시", "제천시", "보은군", "옥천군", "영동군", "증평군", "진천군", "괴산군", "음성군", "단양군"],
    "충청남도": ["천안시", "공주시", "보령시", "아산시", "서산시", "논산시", "계룡시", "당진시", "금산군", "부여군", "서천군", "청양군", "홍성군", "예산군", "태안군"],
    "전북특별자치도": ["전주시", "군산시", "익산시", "정읍시", "남원시", "김제시", "완주군", "진안군", "무주군", "장수군", "임실군", "순창군", "고창군", "부안군"],
    "전라남도": ["목포시", "여수시", "순천시", "나주시", "광양시", "담양군", "곡성군", "구례군", "고흥군", "보성군", "화순군", "장흥군", "강진군", "해남군", "영암군", "무안군", "함평군", "영광군", "장성군", "완도군", "진도군", "신안군"],
    "경상북도": ["포항시", "경주시", "김천시", "안동시", "구미시", "영주시", "영천시", "상주시", "문경시", "경산시", "의성군", "청송군", "영양군", "영덕군", "청도군", "고령군", "성주군", "칠곡군", "예천군", "봉화군", "울진군", "울릉군"],
    "경상남도": ["창원시", "진주시", "통영시", "사천시", "김해시", "밀양시", "거제시", "양산시", "의령군", "함안군", "창녕군", "고성군", "남해군", "하동군", "산청군", "함양군", "거창군", "합천군"],
    "제주특별자치도": ["제주시", "서귀포시"],
}

# ------------------------------------------------------------
# 화면 디자인
# ------------------------------------------------------------
st.markdown("""
<style>
    .stApp { background: radial-gradient(circle at 15% 0%, #1b2b49 0, #101827 42%, #090f1b 100%); color: #f4f7fb; }
    [data-testid="stHeader"] { background: rgba(0,0,0,0); }
    [data-testid="stToolbar"] { right: 1rem; }
    h1, h2, h3, p, label { color: #f4f7fb !important; }
    .main-title { font-size: clamp(2rem, 5vw, 3.3rem); font-weight: 800; letter-spacing: -1.5px; margin-bottom: 0; }
    .sub-title { color: #aab8ce !important; font-size: 1rem; margin-top: .25rem; }
    .weather-hero { background: linear-gradient(135deg, rgba(54,79,125,.72), rgba(25,39,65,.82)); border: 1px solid rgba(160,190,230,.18); border-radius: 28px; padding: 28px 30px; box-shadow: 0 18px 50px rgba(0,0,0,.22); }
    .hero-temp { font-size: clamp(4rem, 10vw, 6.5rem); line-height: 1; font-weight: 800; letter-spacing: -4px; }
    .hero-desc { color: #c4d2e8; font-size: 1.05rem; margin-top: 10px; }
    .small-stat { background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.08); padding: 14px 17px; border-radius: 18px; min-height: 82px; }
    .small-stat-label { color: #aab8ce; font-size: .88rem; }
    .small-stat-value { color: #fff; font-size: 1.55rem; font-weight: 750; margin-top: 5px; }
    .day-card { background: rgba(21,33,54,.88); border: 1px solid rgba(160,190,230,.15); border-radius: 22px; padding: 18px; height: 100%; }
    .day-heading { font-size: 1.15rem; font-weight: 750; margin-bottom: 12px; }
    .forecast-slot { background: rgba(255,255,255,.055); border-radius: 15px; padding: 13px; margin-top: 10px; }
    .slot-label { color: #aab8ce; font-size: .86rem; }
    .slot-temp { font-size: 1.5rem; font-weight: 750; margin: 5px 0; }
    .slot-weather { color: #dce7f7; font-size: .95rem; }
    .muted { color: #aab8ce !important; }
    div[data-testid="stSelectbox"] label { color: #dce7f7 !important; }
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div { background: #18263d; border-color: #344966; color: white; border-radius: 12px; }
    .stButton button { border-radius: 12px; border: 1px solid #49658d; background: #243b5e; color: white; font-weight: 650; }
    .stButton button:hover { background: #31527f; border-color: #6b8fbe; color: white; }
    hr { border-color: rgba(255,255,255,.12); }
    [data-testid="stAlert"] { border-radius: 14px; }
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------
# KMA 격자 좌표 변환 (위도·경도 -> nx, ny)
# ------------------------------------------------------------
def latlon_to_grid(lat, lon):
    re = 6371.00877 / 5.0
    slat1 = math.radians(30.0)
    slat2 = math.radians(60.0)
    olon = math.radians(126.0)
    olat = math.radians(38.0)
    xo, yo = 43, 136

    sn = math.log(math.cos(slat1) / math.cos(slat2)) / math.log(
        math.tan(math.pi / 4 + slat2 / 2) / math.tan(math.pi / 4 + slat1 / 2)
    )
    sf = (math.tan(math.pi / 4 + slat1 / 2) ** sn) * math.cos(slat1) / sn
    ro = re * sf / (math.tan(math.pi / 4 + olat / 2) ** sn)
    ra = re * sf / (math.tan(math.pi / 4 + math.radians(lat) / 2) ** sn)
    theta = math.radians(lon) - olon
    if theta > math.pi:
