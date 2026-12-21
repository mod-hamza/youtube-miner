"""Streamlit entry point: registers the pages and runs the selected one."""

import streamlit as st

from ui import channel_scraper, keyword_analyzer, niche_title_finder, settings_page

# Page configuration must be the first Streamlit command
st.set_page_config(page_title="YouTube Analytics Suite", layout="wide")

st.markdown(
    """
    <style>
    .stMain {
        background-color: #0e1117;
    }
    </style>
""",
    unsafe_allow_html=True,
)

pages = {
    "YouTube Analytics Suite": [
        st.Page(niche_title_finder, title="Niche to Title Finder", url_path="niche_finder"),
        st.Page(channel_scraper, title="Channel Scraper", url_path="channel_scraper"),
        st.Page(keyword_analyzer, title="Keyword Analyzer", url_path="keyword_analyzer"),
    ],
    "Configuration": [
        st.Page(settings_page, title="Settings", url_path="settings"),
    ],
}

pg = st.navigation(pages)

pg.run()
