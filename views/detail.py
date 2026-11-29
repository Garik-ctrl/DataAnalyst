"""Stránka: detail konkrétní firmy."""
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

import charts
import data

NA = "Není dostupné"


def background_change(val):
    if pd.isna(val) or val == 0:
        return ""
    return f"background-color: {'lightgreen' if val > 0 else 'lightcoral'}; color: black"


st.title("Finanční data a dividendy")

col_ticker, col_from, col_to = st.columns(3)
ticker = col_ticker.text_input("Zadejte ticker:", key="ticker")
start_date = col_from.date_input("Od", key="start_date")
end_date = col_to.date_input("Do", key="end_date")

if not ticker.strip():
    st.info("Zadejte ticker, například SPG.")
    st.stop()
if start_date > end_date:
    st.error("Datum „Od“ musí být před datem „Do“.")
    st.stop()

symbol = data.to_yahoo_symbol(ticker)

try:
    with st.spinner(f"Načítám {symbol}…"):
        info = data.fetch_info(symbol)
except Exception as exc:
    st.error(f"Data pro {symbol} se nepodařilo načíst: {exc}")
    st.stop()

try:
    dividends = data.fetch_dividends(symbol)
except Exception as exc:
    dividends = None
    st.warning(f"Dividendy se nepodařilo načíst: {exc}")

st.subheader(info.get("shortName") or info.get("longName"))
st.caption(f"Sektor: {info.get('sector', 'N/A')} · Průmysl: {info.get('industry', 'N/A')}")

ex_ts = info.get("exDividendDate")
ex_date = datetime.fromtimestamp(ex_ts, tz=timezone.utc).strftime("%Y-%m-%d") if ex_ts else NA
dividend_yield = info.get("dividendYield")
payout = info.get("payoutRatio")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Dividend Yield", NA if dividend_yield is None else f"{dividend_yield:.2f} %")
m2.metric("Payout Ratio", NA if payout is None else f"{payout * 100:.2f} %")
m3.metric("Ex-Dividend Date", ex_date)
if dividends is not None and not dividends.empty and pd.notna(dividends["Dividend"].iloc[0]):
    last = dividends.iloc[0]
    m4.metric("Poslední dividenda", f"{last['Dividend']:.2f}")
    m4.caption(f"Vyplacena {last['Date']}")
else:
    m4.metric("Poslední dividenda", NA)

hist = None
try:
    with st.spinner("Načítám historii cen…"):
        hist = data.fetch_history(symbol, start_date, end_date)
    st.plotly_chart(charts.price_chart(hist), width="stretch")
except Exception as exc:
    st.warning(str(exc))

col_div, col_hist = st.columns([1, 2])
with col_div:
    st.subheader("Historie dividend")
    if dividends is None or dividends.empty:
        st.write("Dividendová data nejsou k dispozici.")
    else:
        styled = (dividends.style
                  .format({"Dividend": "{:.2f}", "% Change": "{:.2f}"}, na_rep="–")
                  .map(background_change, subset=["% Change"]))
        st.dataframe(styled, hide_index=True, width="stretch")
with col_hist:
    st.subheader("Historická data")
    if hist is None:
        st.write("Historická data nejsou k dispozici.")
    else:
        st.dataframe(hist.iloc[::-1], width="stretch")
