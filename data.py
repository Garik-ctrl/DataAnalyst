"""Načítání a příprava dat (CSV se seznamy firem, Yahoo Finance)."""
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

BASE_DIR = Path(__file__).parent
SP500_URL = "https://datahub.io/core/s-and-p-500-companies/r/constituents.csv"

MARKETS = {
    "USA S&P 500": SP500_URL,
    "USA NYSE": BASE_DIR / "NYSE.csv",
    "USA NASDAQ - Global select": BASE_DIR / "NASDAQ - Global select.csv",
    "USA NASDAQ - Capital market": BASE_DIR / "NASDAQ - Capital market.csv",
    "USA NASDAQ - ADR": BASE_DIR / "NASDAQ - ADR.csv",
    "USA NASDAQ - Global market": BASE_DIR / "NASDAQ  - Global market.csv",
    "USA AMEX": BASE_DIR / "AMEX.csv",
}

PRICE_TTL = 60 * 60              # ceny: 1 hodina
FUNDAMENTALS_TTL = 24 * 60 * 60  # fundamenty a seznamy firem: 1 den
MA_WARMUP_DAYS = 400             # kalendářní dny navíc, aby šla spočítat MA200
MAX_CONSECUTIVE_FAILURES = 15

COLUMNS = ["Ticker", "Name", "P/E", "ROE", "Div", "Market Cap (B)"]


@st.cache_data(ttl=FUNDAMENTALS_TTL, show_spinner="Načítám seznam firem…")
def load_market(market: str) -> pd.DataFrame:
    """Vrátí seznam firem se sloupci Symbol a Sector."""
    df = pd.read_csv(MARKETS[market]).rename(columns={"GICS Sector": "Sector"})
    missing = {"Symbol", "Sector"} - set(df.columns)
    if missing:
        raise ValueError(f"V seznamu firem chybí sloupce: {', '.join(sorted(missing))}")
    return df


def to_yahoo_symbol(symbol: str) -> str:
    """Yahoo používá pomlčku místo tečky a lomítka (BRK.B -> BRK-B)."""
    return symbol.strip().upper().replace(".", "-").replace("/", "-")


# Funkce níže při neúspěchu vyhazují výjimku, takže se neúspěch neuloží do cache.
@st.cache_data(ttl=PRICE_TTL, show_spinner=False)
def fetch_info(ticker: str) -> dict:
    info = yf.Ticker(ticker).info
    if not info or not (info.get("shortName") or info.get("longName")):
        raise LookupError(f"Pro ticker {ticker} nejsou dostupná žádná data.")
    return info


@st.cache_data(ttl=FUNDAMENTALS_TTL, show_spinner=False)
def fetch_fundamentals(ticker: str) -> dict:
    info = fetch_info(ticker)
    roe = info.get("returnOnEquity")
    mcap = info.get("marketCap")
    return {
        "Ticker": ticker,
        "Name": info.get("shortName") or info.get("longName"),
        "P/E": info.get("trailingPE"),
        "ROE": roe * 100 if roe is not None else None,
        "Div": info.get("dividendYield", 0),
        "Market Cap (B)": mcap / 1e9 if mcap is not None else None,
    }


def fetch_many(tickers: list[str], progress=None) -> tuple[pd.DataFrame, list[str], int]:
    """Stáhne fundamenty. Vrací (data, neúspěšné tickery, počet nezkoušených)."""
    rows, failed, streak = [], [], 0
    for i, ticker in enumerate(tickers, start=1):
        try:
            rows.append(fetch_fundamentals(ticker))
            streak = 0
        except Exception:  # yfinance vyhazuje různé typy chyb
            failed.append(ticker)
            streak += 1
        if progress:
            progress(i, len(tickers))
        if streak >= MAX_CONSECUTIVE_FAILURES:  # nejspíš limit nebo výpadek Yahoo
            break
    skipped = len(tickers) - len(rows) - len(failed)
    return pd.DataFrame(rows, columns=COLUMNS), failed, skipped


def assign_quartiles(series: pd.Series) -> pd.Series:
    if len(series) < 4:
        return pd.Series("N/A", index=series.index)
    ranked = series.rank(method="first")  # rank řeší shodné hodnoty
    return pd.qcut(ranked, q=4, labels=["Q1", "Q2", "Q3", "Q4"]).astype(str)


def clean_fundamentals(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Převede čísla, vyřadí neúplné řádky. Vrací (data, počet vyřazených)."""
    df = df.copy()
    numeric = ["P/E", "ROE", "Div", "Market Cap (B)"]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).round(2)
    clean = df.dropna(subset=numeric).sort_values("P/E")
    clean["Quartile"] = assign_quartiles(clean["P/E"])
    return clean, len(df) - len(clean)


@st.cache_data(ttl=PRICE_TTL, show_spinner=False)
def fetch_history(ticker: str, start: date, end: date) -> pd.DataFrame:
    """Ceny od start do end (včetně) s MA50 a MA200 spočítanými i z dřívějších dat."""
    hist = yf.Ticker(ticker).history(
        start=start - timedelta(days=MA_WARMUP_DAYS),
        end=end + timedelta(days=1),  # konec je v yfinance exkluzivní
    )
    if hist.empty:
        raise LookupError("Historická data nejsou dostupná.")
    hist.index = pd.Index(hist.index.date, name="Datum")
    hist["MA50"] = hist["Close"].rolling(50).mean()
    hist["MA200"] = hist["Close"].rolling(200).mean()
    result = hist[(hist.index >= start) & (hist.index <= end)]
    if result.empty:
        raise LookupError("Ve zvoleném období nejsou žádná data.")
    return result


@st.cache_data(ttl=PRICE_TTL, show_spinner=False)
def fetch_dividends(ticker: str) -> pd.DataFrame:
    """Historie dividend, nejnovější nahoře."""
    raw = yf.Ticker(ticker).dividends
    if isinstance(raw, pd.DataFrame):
        raw = raw.iloc[:, 0]
    if raw.empty:
        return pd.DataFrame(columns=["Date", "Dividend", "% Change"])
    df = pd.DataFrame({
        "Date": pd.DatetimeIndex(raw.index).strftime("%Y-%m-%d"),
        "Dividend": raw.to_numpy(dtype=float),
    })
    df["% Change"] = df["Dividend"].pct_change() * 100
    return df.iloc[::-1].reset_index(drop=True)
