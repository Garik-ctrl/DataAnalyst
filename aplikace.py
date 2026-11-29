"""Finanční dashboard. Spuštění: streamlit run aplikace.py"""
from datetime import date

import streamlit as st

st.set_page_config(page_title="Finanční dashboard", layout="wide")

# Zachování voleb při přepínání stránek (Streamlit jinak stav skrytých widgetů maže).
defaults = {"ticker": "SPG", "start_date": date(2022, 1, 1), "end_date": date.today(),
            "market": None, "sector": None}
for name, value in defaults.items():
    st.session_state[name] = st.session_state.get(name, value)

st.navigation([
    st.Page("views/detail.py", title="Detail konkrétní firmy", icon="🏦", default=True),
    st.Page("views/sektory.py", title="Tabulka sektorů", icon="📊"),
], position="top").run()
