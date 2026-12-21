"""Keyword Analyzer page."""

from typing import Any

import pandas as pd
import streamlit as st


def keyword_analyzer() -> None:
    """Page: rate keywords or titles by how crowded their search results are."""
    st.title("Keyword Analyzer")
    st.markdown("Analyze keywords and titles to discover high-potential video topics.")

    input_method = st.radio(
        "Choose Input Method",
        ["Text Input", "File Upload"],
        horizontal=True,
        help="Select how you want to provide data for analysis.",
    )

    keywords_to_process = []

    if input_method == "Text Input":
        text_input = st.text_area(
            "Keywords / Titles",
            height=300,
            placeholder="HOW TO MAKE MONEY ONLINE\nBEST GAMING LAPTOP 2024\n...",
        )

        if text_input:
            keywords_to_process = [line.strip() for line in text_input.splitlines() if line.strip()]
            keywords_to_process = [line.strip() for line in text_input.splitlines() if line.strip()]

    else:
        uploaded_file = st.file_uploader(
            "Upload File", type=["csv", "xlsx"], help="Supported formats: .csv, .xlsx"
        )

        if uploaded_file:
            file_ext = uploaded_file.name.split(".")[-1].lower()

            try:
                df = None
                if file_ext == "csv":
                    df = pd.read_csv(uploaded_file)
                elif file_ext == "xlsx":
                    df = pd.read_excel(uploaded_file)

                if df is not None:
                    cols_map = {c.lower(): c for c in df.columns}
                    if "keyword" in cols_map:
                        real_col_name = cols_map["keyword"]
                        keywords_to_process = df[real_col_name].dropna().astype(str).tolist()
                    else:
                        st.error("The uploaded file must contain a 'keyword' column.")
                        st.dataframe(df.head())
            except Exception as e:
                st.error(f"Error reading file: {e}")

    st.divider()

    from core.config import load_config, save_config

    config = load_config()

    def update_config(key: str, value: Any) -> None:
        config[key] = value
        save_config(config)

    with st.expander("Advanced Settings", expanded=False):
        col1, col2 = st.columns(2)

        with col1:
            ka_top_videos_default = config.get("ka_top_videos", 5)
            options = [5, 10, 15]
            idx = 0
            if ka_top_videos_default in options:
                idx = options.index(ka_top_videos_default)

            top_videos = st.selectbox(
                "Top Videos to Scrape",
                options=options,
                index=idx,
                help="Number of top search results to analyze per keyword.",
                key="ka_top_videos",
                on_change=lambda: update_config("ka_top_videos", st.session_state.ka_top_videos),
            )

            min_views = st.slider(
                "Minimum Views",
                min_value=0,
                max_value=100000,
                value=config.get("ka_min_views", 500),
                step=100,
                help="Filter videos with fewer views than this.",
                key="ka_min_views",
                on_change=lambda: update_config("ka_min_views", st.session_state.ka_min_views),
            )

            max_subs = st.slider(
                "Max Channel Subs",
                min_value=0,
                max_value=1000000,
                value=config.get("ka_max_subs", 6000),
                step=100,
                help="Filter channels with more subscribers than this.",
                key="ka_max_subs",
                on_change=lambda: update_config("ka_max_subs", st.session_state.ka_max_subs),
            )

        with col2:
            similarity = st.slider(
                "Similarity %",
                min_value=0,
                max_value=100,
                value=config.get("ka_similarity", 85),
                step=1,
                help="Filter results based on title similarity.",
                key="ka_similarity",
                on_change=lambda: update_config("ka_similarity", st.session_state.ka_similarity),
            )

            la_c1, la_c2 = st.columns([2, 1])
            with la_c1:
                lookback_val = st.number_input(
                    "Max Age",
                    value=config.get("ka_lookback_val", 7),
                    min_value=1,
                    key="ka_lookback_val",
                    on_change=lambda: update_config(
                        "ka_lookback_val", st.session_state.ka_lookback_val
                    ),
                )
            with la_c2:
                unit_options = ["Days", "Months", "Years"]
                unit_default = config.get("ka_lookback_unit", "Years")
                unit_idx = 2
                if unit_default in unit_options:
                    unit_idx = unit_options.index(unit_default)

                lookback_unit = st.selectbox(
                    "Unit",
                    unit_options,
                    index=unit_idx,
                    label_visibility="hidden",
                    key="ka_lookback_unit",
                    on_change=lambda: update_config(
                        "ka_lookback_unit", st.session_state.ka_lookback_unit
                    ),
                )

            d_c1, d_c2, d_c3 = st.columns(3)
            with d_c1:
                dur_h = st.number_input(
                    "Max Duration (Hours)",
                    min_value=0,
                    value=config.get("ka_dur_h", 0),
                    key="ka_dur_h",
                    on_change=lambda: update_config("ka_dur_h", st.session_state.ka_dur_h),
                )
            with d_c2:
                dur_m = st.number_input(
                    "Minutes",
                    min_value=0,
                    value=config.get("ka_dur_m", 5),
                    key="ka_dur_m",
                    on_change=lambda: update_config("ka_dur_m", st.session_state.ka_dur_m),
                )
            with d_c3:
                dur_s = st.number_input(
                    "Seconds",
                    min_value=0,
                    value=config.get("ka_dur_s", 0),
                    key="ka_dur_s",
                    on_change=lambda: update_config("ka_dur_s", st.session_state.ka_dur_s),
                )

    if lookback_unit == "Years":
        max_lookback_days = lookback_val * 365
    elif lookback_unit == "Months":
        max_lookback_days = lookback_val * 30
    else:
        max_lookback_days = lookback_val

    max_duration_seconds = (dur_h * 3600) + (dur_m * 60) + dur_s

    st.divider()

    import os
    import time
    from pathlib import Path

    from core.job_manager import JobManager

    if "keyword_job_manager" not in st.session_state:
        st.session_state.keyword_job_manager = JobManager()

    manager = st.session_state.keyword_job_manager

    analysis_params = {
        "max_videos": top_videos,
        "similarity_threshold": similarity,
        "min_views": min_views,
        "max_subs": max_subs,
        "max_age_days": max_lookback_days,
        "max_duration_seconds": max_duration_seconds,
    }

    if not manager.is_running:
        if st.button("Start Analysis", width="stretch"):
            if not keywords_to_process:
                timestamp = int(time.time() * 1000)
                st.markdown(
                    f"""
                    <style>
                        @keyframes fadeOut{timestamp} {{
                            0% {{ opacity: 1; }}
                            90% {{ opacity: 1; }}
                            100% {{ opacity: 0; display: none; }}
                        }}
                        .custom-toast-{timestamp} {{
                            position: fixed;
                            top: 4rem;
                            right: 1rem;
                            background-color: #391717;
                            color: #ff8c8c;
                            padding: 1rem 1.5rem;
                            border: none;
                            margin: 5px;
                            border-radius: 8px;
                            z-index: 999999;
                            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                            font-family: "Source Sans Pro", sans-serif;
                            animation: fadeOut{timestamp} 5s ease-in-out forwards;
                        }}
                    </style>
                    <div class="custom-toast-{timestamp}">
                        No keywords provided. Please enter text or upload a file.
                    </div>
                """,
                    unsafe_allow_html=True,
                )
            else:
                manager.start_keyword_analysis(
                    keywords=keywords_to_process,
                    params=analysis_params,
                    output_format="excel",
                    geckodriver_path=None,
                )
                st.rerun()
    else:
        if st.button("Stop Analysis", type="secondary", width="stretch"):
            manager.stop_scraping()
            st.warning("Stopping analysis... please wait.")

    if manager.is_running or manager.status == "Completed" or manager.error:
        st.divider()
        st.progress(manager.progress, text=manager.status)

        if manager.error:
            st.error(f"Error: {manager.error}")

        if manager.is_running:
            time.sleep(1)
            st.rerun()

    if manager.status == "Completed" and manager.output_file:
        st.success("Analysis completed!")

        if os.path.exists(manager.output_file):
            with open(manager.output_file, "rb") as f:
                file_data = f.read()

            fpath = Path(manager.output_file)
            mime_type = (
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                if fpath.suffix == ".xlsx"
                else "text/csv"
            )

            st.download_button(
                label="Download Report",
                data=file_data,
                file_name=fpath.name,
                mime=mime_type,
                width="stretch",
            )

        if manager.results:
            st.subheader("Analysis Preview")
            df = pd.DataFrame(
                manager.results,
                columns=[
                    "Input Title",
                    "Title Found",
                    "Views",
                    "Channel Name",
                    "Subs",
                    "Age",
                    "Duration",
                    "Matches",
                    "Search Position",
                    "Tags",
                ],
            )
            st.dataframe(df, hide_index=True, width="stretch")
