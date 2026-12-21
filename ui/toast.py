"""A short-lived message in the top-right corner of the page."""

import time

import streamlit as st

_SUCCESS = ("#173928", "#5ce488")
_ERROR = ("#391717", "#ff8c8c")


def show_toast(message: str, error: bool = False, seconds: int = 5) -> None:
    """Show ``message`` for ``seconds`` seconds, in red if ``error`` else green.

    Uses a CSS fade instead of ``st.toast`` so it survives a rerun.
    """
    background, color = _ERROR if error else _SUCCESS
    name = f"toast-{int(time.time() * 1000)}"
    st.markdown(
        f"""
        <style>
            @keyframes {name}-fade {{
                0% {{ opacity: 1; }}
                90% {{ opacity: 1; }}
                100% {{ opacity: 0; display: none; }}
            }}
            .{name} {{
                position: fixed;
                top: 4rem;
                right: 1rem;
                background-color: {background};
                color: {color};
                padding: 1rem 1.5rem;
                margin: 5px;
                border-radius: 8px;
                z-index: 999999;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
                font-family: "Source Sans Pro", sans-serif;
                animation: {name}-fade {seconds}s ease-in-out forwards;
            }}
        </style>
        <div class="{name}">{message}</div>
        """,
        unsafe_allow_html=True,
    )
