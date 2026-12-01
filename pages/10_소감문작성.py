        "간단한 소감이나 기억에 남는 내용을 입력해 주세요 (선택사항)",
        placeholder="예: 평소 깊게 생각하지 못했던 내용을 새롭게 알게 되었고, 일상에서 실천하는 태도가 중요하다고 느꼈다.",
        height=110,
        max_chars=2000,
    )
    target_length = st.number_input(
        "원하는 소감문 글자 수 (공백 포함 기준)",
        min_value=100,
        max_value=3000,
        value=300,
        step=50,
        help="AI가 이 분량에 최대한 가깝게 작성합니다. 실제 글자 수는 생성 결과에 따라 달라질 수 있습니다.",
    )

with st.container(border=True):
    st.markdown('<div class="section-title">02. 소감문에 포함할 내용 선택</div>', unsafe_allow_html=True)
    st.caption("아래 20개 항목 중 최소 5개, 최대 15개를 선택해 주세요.")

    selected_before_render = sum(
        1 for i in range(len(ALL_KEYWORDS))
        if st.session_state.get(f"keyword_{i}", False)
    )
    keyword_index = 0
    for category, items in KEYWORDS.items():
        st.markdown(f"**{category}**")
        columns = st.columns(2)
        for item_index, (name, description) in enumerate(items):
            with columns[item_index % 2]:
                already_checked = st.session_state.get(f"keyword_{keyword_index}", False)
                st.checkbox(
                    f"{name} — {description}",
                    key=f"keyword_{keyword_index}",
                    disabled=(selected_before_render >= 15 and not already_checked),
                )
            keyword_index += 1
        st.markdown(" ")

selected_keywords = []
keyword_index = 0
for category, items in KEYWORDS.items():
    for name, description in items:
        if st.session_state.get(f"keyword_{keyword_index}", False):
            selected_keywords.append((name, description))
        keyword_index += 1

selected_count = len(selected_keywords)
count_col1, count_col2 = st.columns([1, 3])
with count_col1:
    st.metric("선택한 항목", f"{selected_count} / 15")
with count_col2:
    if selected_count < 5:
        st.warning(f"최소 5개를 선택해야 합니다. {5 - selected_count}개 더 선택해 주세요.")
    elif selected_count > 15:
        st.error("최대 15개까지 선택할 수 있습니다. 선택 항목을 줄여 주세요.")
    else:
        st.success("선택 완료! 소감문을 생성할 수 있습니다.")

st.markdown(" ")
can_generate = bool(education_name.strip()) and 5 <= selected_count <= 15
if not education_name.strip():
    st.info("교육 또는 활동 이름을 입력하면 소감문을 생성할 수 있습니다.")

button_col1, button_col2 = st.columns(2)
with button_col1:
    generate_clicked = st.button(
        "소감문 생성하기",
        type="primary",
        use_container_width=True,
        disabled=not can_generate,
    )
with button_col2:
    regenerate_clicked = False
    if st.session_state.get("generated_text"):
        regenerate_clicked = st.button(
            "다시 생성하기",
            use_container_width=True,
            disabled=not can_generate,
        )

if generate_clicked or regenerate_clicked:
    with st.spinner("선택한 내용을 바탕으로 소감문을 작성하고 있어요..."):
        try:
            generated = generate_reflection(
                education_name.strip(),
                selected_keywords,
                extra_reflection,
                int(target_length),
            )
            st.session_state["generated_text"] = generated
            st.session_state["edited_output"] = generated
            st.success("소감문이 완성되었습니다.")
        except Exception as error:
            st.error(f"소감문 생성 중 문제가 발생했습니다: {error}")

# --------------------------------------------------
# 생성 결과 및 실시간 글자 수
# --------------------------------------------------
if st.session_state.get("generated_text"):
    st.markdown(" ")
    with st.container(border=True):
        st.markdown('<div class="section-title">03. 생성된 소감문</div>', unsafe_allow_html=True)
        st.caption("아래 입력창에서 원하는 문장이나 표현을 직접 수정할 수 있습니다.")

        edited_text = st.text_area(
            "소감문 편집",
            key="edited_output",
            height=320,
            label_visibility="collapsed",
        )

        with_count = len(edited_text)
        without_count = len("".join(edited_text.split()))
        count_a, count_b = st.columns(2)
        with count_a:
            st.metric("공백 포함", f"{with_count:,}자")
        with count_b:
            st.metric("공백 제외", f"{without_count:,}자")

        show_copy_button(edited_text)
        st.download_button(
            "텍스트 파일로 저장하기",
            data=edited_text,
            file_name="소감문.txt",
            mime="text/plain",
            use_container_width=True,
        )

st.markdown(
