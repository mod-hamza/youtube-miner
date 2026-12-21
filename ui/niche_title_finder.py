"""Niche to Title Finder page."""

import os
import time
from pathlib import Path
from typing import Any

import streamlit as st

from core.job_manager import JobManager

apps = [
    "Canva",
    "Adobe Acrobat",
    "Looker Studio",
    "Trello",
    "Figma",
    "Gmail",
    "WhatsApp",
    "Instagram",
    "Notion",
    "Slack",
    "Zoom",
    "Google Drive",
    "Pinterest",
    "Spotify",
    "Netflix",
    "TikTok",
    "LinkedIn",
    "Twitter",
    "Discord",
    "Skype",
    "Microsoft Teams",
    "Dropbox",
    "Evernote",
    "Asana",
    "Monday.com",
]


def niche_title_finder() -> None:
    """Page: collect "How to" titles for up to 25 niches."""
    if "niche_count" not in st.session_state:
        st.session_state.niche_count = 1

    col_header, col_clear, col_add, col_sub = st.columns([6, 0.5, 0.5, 0.5])

    with col_header:
        st.title("Niche to Title Finder")

    with col_clear:
        st.write("")
        st.write("")
        if st.button("Clear", help="Clear all inputs and results", width="stretch"):
            st.session_state.niche_count = 1
            keys_to_clear = [
                key for key in st.session_state.keys() if str(key).startswith("niche_input_")
            ]
            for key in keys_to_clear:
                del st.session_state[key]

            st.session_state["niche_input_0"] = ""

            if "scraper_results" in st.session_state:
                del st.session_state.scraper_results

            if "niche_job_manager" in st.session_state:
                st.session_state.niche_job_manager = JobManager()

            st.rerun()

    with col_add:
        st.write("")
        st.write("")
        if st.button("Add", help="Add another niche input", width="stretch"):
            if st.session_state.niche_count < 25:
                st.session_state.niche_count += 1
                st.rerun()
            else:
                st.toast("Maximum of 25 inputs reached.")

    with col_sub:
        st.write("")
        st.write("")
        if st.button("Remove", help="Remove the last niche input", width="stretch"):
            if st.session_state.niche_count > 1:
                st.session_state.niche_count -= 1
                st.rerun()
            else:
                st.toast("At least one input is required.")

    st.markdown("Enter your niches below to find good video titles.")

    inputs_container = st.container()

    with inputs_container:
        for i in range(st.session_state.niche_count):
            label = "Input Niche" if i == 0 else "Additional Niche"

            placeholder_text = apps[i % len(apps)]

            st.text_input(
                label,
                label_visibility="visible" if i == 0 else "collapsed",
                placeholder=placeholder_text,
                key=f"niche_input_{i}",
            )

    with st.expander("Advanced Settings", expanded=False):
        col1, col2 = st.columns(2)

        with col1:
            max_videos = st.number_input(
                "Max Videos per Niche",
                min_value=10,
                max_value=500,
                value=100,
                step=10,
                help="Maximum number of long-form video titles to scrape per niche",
            )

        with col2:
            output_format = st.selectbox(
                "Output Format",
                options=["CSV", "Excel"],
                help="Choose the format for the downloadable file",
            )

    st.divider()

    if "niche_job_manager" not in st.session_state:
        st.session_state.niche_job_manager = JobManager()

    manager = st.session_state.niche_job_manager

    if not manager.is_running:
        if st.button("Start Scraping", width="stretch"):
            niches = []
            for i in range(st.session_state.niche_count):
                niche_value = st.session_state.get(f"niche_input_{i}", "").strip()
                if niche_value:
                    niches.append(niche_value)

            if not niches:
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
                        Please enter at least one niche before starting the scraper.
                    </div>
                """,
                    unsafe_allow_html=True,
                )
            else:
                manager.start_scraping(
                    niches=niches,
                    max_videos=max_videos,
                    output_format=output_format.lower(),
                    geckodriver_path=None,
                )
                st.rerun()
    else:
        if st.button("Stop Scraping", type="secondary", width="stretch"):
            manager.stop_scraping()
            st.warning("Stopping scraper... please wait.")

    if manager.is_running or manager.status == "Completed" or manager.error:
        st.divider()
        st.progress(manager.progress, text=manager.status)

        if manager.error:
            st.error(f"Error: {manager.error}")

        if manager.is_running:
            time.sleep(1)
            st.rerun()

    if manager.status == "Completed" and manager.output_file:
        st.success("Scraping completed!")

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
                label="Download Excel Report",
                data=file_data,
                file_name=fpath.name,
                mime=mime_type,
                width="stretch",
            )

        if manager.results:
            display_results(
                {
                    "results": manager.results,
                    "output_file": manager.output_file,
                }
            )


def display_results(scraper_results: dict[str, Any]) -> None:
    """Show the per-niche counts and titles from a finished job.

    ``scraper_results`` has ``results`` (one entry per niche) and ``output_file``.
    """
    st.subheader("Scraping Results")

    results = scraper_results["results"]

    col1, col2, col3 = st.columns(3)

    total_autocomplete = sum(len(r.get("autocomplete", [])) for r in results)
    total_titles = sum(r.get("total_titles", 0) for r in results)

    with col1:
        st.metric("Niches Processed", len(results))

    with col2:
        st.metric("Autocomplete Suggestions", total_autocomplete)

    with col3:
        st.metric("Video Titles Scraped", total_titles)

    st.markdown("### Breakdown by Niche")

    for result in results:
        niche = result.get("niche", "Unknown")
        autocomplete_count = len(result.get("autocomplete", []))
        titles_count = result.get("total_titles", 0)

        with st.expander(f"{niche} ({titles_count} Videos)"):
            st.write(f"**Autocomplete Suggestions:** {autocomplete_count}")
            st.write(f"**Video Titles:** {titles_count}")

            if result.get("titles"):
                st.write("**Sample Video Titles:**")
                for i, video in enumerate(result["titles"][:5], 1):
                    st.write(f"{i}. {video.get('title', 'N/A')}")

                if len(result["titles"]) > 5:
                    st.write(f"*...and {len(result['titles']) - 5} more*")
