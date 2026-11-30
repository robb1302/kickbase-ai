"""Kickbase assistant with focused, mobile-friendly pages."""
import streamlit as st

st.set_page_config(
    page_title="Kickbase Assistant",
    page_icon="\u26bd",
    layout="wide",
    initial_sidebar_state="collapsed",
)

page = st.navigation(
    [
        st.Page("app_pages/overview.py", title="\u00dcbersicht", icon=":material/home:", default=True),
        st.Page("app_pages/market.py", title="Marktbewegung", icon=":material/trending_up:"),
        st.Page("app_pages/players.py", title="Spielersuche", icon=":material/search:"),
        st.Page("app_pages/player_comparison.py", title="Spielervergleich", icon=":material/radar:"),
    ],
    position="top",
)
page.run()
