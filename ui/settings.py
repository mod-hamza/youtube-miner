"""Settings page."""

import time

import streamlit as st

from core.config import load_config, save_config
from ui.toast import show_toast


def settings_page() -> None:
    """Page: edit browser and driver settings saved in data/config.json."""
    st.title("Settings")

    config = load_config()

    st.write("  ")
    current_headless = config.get("headless", False)
    headless = st.pills(
        "Run Headless",
        options=[True, False],
        format_func=lambda x: "On" if x else "Off",
        default=current_headless,
        help="Run browser in background without UI",
        selection_mode="single",
        width=200,
    )
    st.write("  ")
    if headless != current_headless:
        new_config = config.copy()
        new_config["headless"] = headless
        save_config(new_config)
        st.toast(f"Headless mode turned {'On' if headless else 'Off'}!")
        # Update local config to prevent overwrite if form is submitted immediately
        config["headless"] = headless
        time.sleep(2)  # let the toast show before the rerun clears it
        st.rerun()

    with st.form("settings_form"):
        st.markdown("**Browser Selection**")
        browser_options = ["Firefox", "Brave"]
        current_browser = config.get("browser_type", "Firefox")
        browser_type = st.selectbox(
            "Browser",
            options=browser_options,
            index=browser_options.index(current_browser)
            if current_browser in browser_options
            else 0,
            help="Select which browser to use for scraping",
        )

        st.markdown("**Firefox Paths**")
        col1, col2 = st.columns(2)
        with col1:
            firefox_profile = st.text_input(
                "Firefox Profile Path", value=config.get("firefox_profile", "")
            )
        with col2:
            geckodriver_path = st.text_input(
                "Geckodriver Path", value=config.get("geckodriver_path", "")
            )

        st.markdown("**Brave Paths**")
        col3, col4 = st.columns(2)
        with col3:
            brave_binary = st.text_input(
                "Brave Binary Path", value=config.get("brave_binary", ""), help="Path to brave.exe"
            )
        with col4:
            brave_profile = st.text_input(
                "Brave Profile Path",
                value=config.get("brave_profile", ""),
                help="Path to Brave profile folder (e.g. User Data/Profile 1)",
            )
        chromedriver_path = st.text_input(
            "Chromedriver Path",
            value=config.get("chromedriver_path", ""),
            help="Path to chromedriver.exe for Brave",
        )

        st.markdown("**Other Settings**")

        click_signin = st.selectbox(
            "Click Sign-In on YouTube",
            options=[True, False],
            index=0 if config.get("click_signin", True) else 1,
            format_func=lambda x: "Yes" if x else "No",
            help="Whether to click the sign-in button when YouTube opens",
        )

        st.write(" ")
        submitted = st.form_submit_button("Save Settings")

        if submitted:
            current_config = config.copy()
            current_config.update(
                {
                    "browser_type": browser_type,
                    "firefox_profile": firefox_profile,
                    "geckodriver_path": geckodriver_path,
                    "brave_binary": brave_binary,
                    "brave_profile": brave_profile,
                    "chromedriver_path": chromedriver_path,
                    "headless": headless,
                    "click_signin": click_signin,
                }
            )
            save_config(current_config)

            show_toast("Settings saved successfully!")
