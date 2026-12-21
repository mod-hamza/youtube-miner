"""Channel Scraper page."""

import time
from pathlib import Path

import streamlit as st

from core.job_manager import JobManager
from tools.channel_scraper.channel_scraper import ChannelScraper


def channel_scraper() -> None:
    """Page: list a channel's recent "How to" videos."""
    if "channel_job_manager" not in st.session_state:
        st.session_state.channel_job_manager = JobManager()

    manager = st.session_state.channel_job_manager

    col_header, col_clear = st.columns([6, 0.5])

    with col_header:
        st.title("Channel Scraper")
        st.markdown(
            "Enter a channel handle to fetch video statistics including views, dates, and titles."
        )

    with col_clear:
        st.write("")
        st.write("")
        if st.button("Clear", help="Clear all inputs and results", width="stretch"):
            if manager.is_running:
                manager.stop_scraping()

            st.session_state.channel_job_manager = JobManager()
            if "channel_handle_input" in st.session_state:
                del st.session_state.channel_handle_input

            st.rerun()

    handle = st.text_input(
        "Channel Handle or URL",
        placeholder="mkbhd or https://youtube.com/@mkbhd",
        key="channel_handle_input",
    )

    from core.config import load_config

    config = load_config()

    with st.expander("Advanced Settings", expanded=False):
        col1, col2 = st.columns(2)

        with col1:
            saved_days = config.get("channel_max_lookback", 30)
            if saved_days >= 365 and saved_days % 365 == 0:
                disp_val = saved_days // 365
                disp_idx = 2  # Years
            elif saved_days >= 30 and saved_days % 30 == 0:
                disp_val = saved_days // 30
                disp_idx = 1  # Months
            else:
                disp_val = saved_days
                disp_idx = 0  # Days
            lb_c1, lb_c2 = st.columns([2, 1])
            with lb_c1:
                lookback_val = st.number_input("Max Lookback", value=disp_val, min_value=1)
            with lb_c2:
                lookback_unit = st.selectbox(
                    "Unit", ["Days", "Months", "Years"], index=disp_idx, label_visibility="hidden"
                )

        with col2:
            min_views = st.number_input(
                "Minimum Views", value=config.get("channel_min_views", 1000), min_value=0
            )

    if lookback_unit == "Years":
        final_lookback = lookback_val * 365
    elif lookback_unit == "Months":
        final_lookback = lookback_val * 30
    else:
        final_lookback = lookback_val

    st.divider()

    if not manager.is_running:
        if st.button("Start Scraping", width="stretch"):
            st.session_state.channel_job_manager = JobManager()
            manager = st.session_state.channel_job_manager

            if handle:
                scraper = ChannelScraper()
                with st.spinner("Validating channel..."):
                    is_valid = scraper.validate_handle(handle)

                if is_valid:
                    st.success("Channel valid! Starting browser...")
                    manager.start_channel_scraping(
                        handle, min_views=min_views, max_lookback=final_lookback
                    )
                    st.rerun()
                else:
                    st.error("Channel does not exist or is invalid.")
            else:
                st.warning("Please enter a channel handle.")
    else:
        if st.button("Stop Scraping", type="secondary", width="stretch"):
            manager.stop_scraping()
            st.warning("Stopping scraper... please wait.")

    if manager.is_running or manager.logs or manager.error:
        st.divider()
        st.progress(manager.progress, text=manager.status)

        with st.expander("View Logs", expanded=False):
            for log in manager.logs[-10:]:
                st.text(log)

        if manager.error:
            st.error(f"Error: {manager.error}")

        if manager.is_running:
            time.sleep(1)
            st.rerun()

    if manager.status == "Completed":
        st.success("Scraping Completed Successfully.")
        if manager.output_file and Path(manager.output_file).exists():
            with open(manager.output_file, "rb") as f:
                st.download_button(
                    label="Download Excel Report",
                    data=f,
                    file_name=Path(manager.output_file).name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    width="stretch",
                )
    elif manager.status == "Stopped":
        st.warning("Job stopped by user.")
