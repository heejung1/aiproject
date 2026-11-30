if refresh:
    st.cache_data.clear()

now = datetime.now(KST)

try:
    with st.spinner(f"{province} {district}의 위치와 날씨 정보를 불러오는 중..."):
        coordinates = get_region_coordinates(province, district)
        if coordinates is None:
            st.error("선택한 지역의 좌표를 찾지 못했어요. 다른 지역을 선택하거나 잠시 후 다시 시도해 주세요.")
            st.stop()
        latitude, longitude = coordinates
        nx, ny = latlon_to_grid(latitude, longitude)
        api_key = get_api_key()
        current_items, forecast_items, base_date, base_time = load_weather(
            nx, ny, api_key, now.replace(minute=(now.minute // 5) * 5, second=0, microsecond=0).isoformat()
        )

    current_values = {item.get("category"): item.get("obsrValue") for item in current_items}
    current_temp = safe_float(current_values.get("T1H"))
    forecast_by_day = organize_forecast(forecast_items, now)
    today_rows = forecast_by_day.get(now.date(), [])
    today_high, today_low, is_estimated = get_today_high_low(today_rows)

    # 현재 실황 기온을 받지 못한 경우에는 임의로 현재 기온을 만들지 않음
    current_sky_icon, current_sky_text = weather_description(
        None,
        next((row["sky"] for row in today_rows if row["datetime"] >= now and row["sky"]), None),
    )

    st.write("")
    st.markdown('<div class="weather-hero">', unsafe_allow_html=True)
    left, right = st.columns([1.3, 1])
    with left:
        st.markdown(f"<div class='muted'>{province} · {district}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='hero-temp'>{f'{current_temp:.1f}°' if current_temp is not None else '--°'}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='hero-desc'>{current_sky_icon} 가까운 시간대 예보 · {current_sky_text}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='muted' style='margin-top:14px'>기준 시각: {now.strftime('%Y년 %m월 %d일 %H:%M')}</div>", unsafe_allow_html=True)
    with right:
        high_text = f"{today_high:.1f}°" if today_high is not None else "정보 없음"
        low_text = f"{today_low:.1f}°" if today_low is not None else "정보 없음"
        st.markdown(f"""
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:20px">
            <div class="small-stat"><div class="small-stat-label">오늘 최고기온</div><div class="small-stat-value">↑ {high_text}</div></div>
            <div class="small-stat"><div class="small-stat-label">오늘 최저기온</div><div class="small-stat-value">↓ {low_text}</div></div>
        </div>
        """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if is_estimated:
        st.caption("※ 오늘 최고·최저기온 항목이 제공되지 않아, 현재 내려온 시간별 예보 기온의 범위로 대신 표시했어요.")
    if current_temp is None:
        st.warning("현재 실황 기온을 가져오지 못했어요. 기상청 실황 자료 발표 시각 또는 API 응답을 확인해 주세요.")

    st.write("")
    st.subheader("📅 지금부터 3일간의 예보")
    st.caption("아침(06~10시) · 정오(11~14시) · 저녁(16~21시) 중 대표 시간의 예보를 표시해요. 오늘 이미 지난 시간대는 제외돼요.")

    day_columns = st.columns(3)
    day_names = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
    for offset, col in enumerate(day_columns):
        target_day = now.date() + timedelta(days=offset)
        rows = forecast_by_day.get(target_day, [])
        with col:
            st.markdown('<div class="day-card">', unsafe_allow_html=True)
            day_label = "오늘" if offset == 0 else ("내일" if offset == 1 else "모레")
            st.markdown(
                f"<div class='day-heading'>{day_label} <span class='muted' style='font-size:.9rem;font-weight:400'>{target_day.strftime('%m월 %d일')} · {day_names[target_day.weekday()]}</span></div>",
                unsafe_allow_html=True,
            )
            if not rows:
                st.markdown("<div class='muted'>예보 자료가 아직 없어요.</div>", unsafe_allow_html=True)
            else:
                for period in ["아침", "정오", "저녁"]:
                    row = choose_period_row(rows, period, now, target_day)
                    if row is None:
                        if offset == 0:
                            continue
                        st.markdown(f"<div class='forecast-slot'><div class='slot-label'>{period}</div><div class='muted'>예보 정보 없음</div></div>", unsafe_allow_html=True)
                        continue
                    icon, description = weather_description(row["pty"], row["sky"])
                    temp_text = f"{row['temp']:.1f}°C" if row["temp"] is not None else "기온 정보 없음"
                    pop_text = f"강수확률 {row['pop']:.0f}%" if row["pop"] is not None else "강수확률 정보 없음"
                    st.markdown(f"""
                    <div class="forecast-slot">
                        <div class="slot-label">{period} · {row['datetime'].strftime('%H:%M')}</div>
                        <div class="slot-temp">{icon} {temp_text}</div>
                        <div class="slot-weather">{description}</div>
                        <div class="slot-label" style="margin-top:7px">☔ {pop_text}</div>
                    </div>
                    """, unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

    st.write("")
    st.caption("자료 출처: 기상청 단기예보 조회서비스 · 지역 좌표는 행정구역 대표 위치를 기준으로 조회합니다.")
    st.caption("※ 날씨는 선택한 시·군·구의 대표 지점 기준이며, 실제 동네별 날씨와 차이가 있을 수 있어요.")

except requests.exceptions.Timeout:
    st.error("기상청 서버 응답 시간이 초과됐어요. 잠시 후 새로고침해 주세요.")
except requests.exceptions.HTTPError as error:
    st.error(f"기상청 API에 접속하지 못했어요. HTTP 오류: {error}")
except requests.exceptions.RequestException as error:
    st.error(f"네트워크 연결 중 문제가 발생했어요: {error}")
except Exception as error:
    st.error(f"날씨 정보를 불러오는 중 문제가 발생했어요: {error}")
    st.info("API 키 등록 여부, 공공데이터포털의 활용 승인 상태, API 일일 호출 한도를 확인해 주세요.")

