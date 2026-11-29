"""Stránka: srovnání firem v sektoru."""
import math

import streamlit as st

import charts
import data


def range_filter(df, column, key):
    """Posuvník pro rozsah hodnot; vrací masku řádků."""
    low = math.floor(df[column].min() * 100) / 100
    high = math.ceil(df[column].max() * 100) / 100
    if low >= high:
        return df[column].notna()
    selected = st.slider(f"Rozsah {column}", low, high, (low, high), step=0.01, key=f"{key}-{column}")
    return df[column].between(*selected)


st.title("Tabulka sektorů")

market = st.selectbox("Vyber burzu:", list(data.MARKETS), key="market",
                      placeholder="— vyberte —")
if market is None:
    st.info("Nejprve vyber burzu nebo index.")
    st.stop()

try:
    companies = data.load_market(market)
except Exception as exc:
    st.error(f"Seznam firem se nepodařilo načíst: {exc}")
    st.stop()

sectors = sorted(companies["Sector"].dropna().unique())
if st.session_state["sector"] not in sectors:
    st.session_state["sector"] = None
sector = st.selectbox("Vyber sektor:", sectors, key="sector", placeholder="— vyberte —")
if sector is None:
    st.stop()

symbols = companies.loc[companies["Sector"] == sector, "Symbol"].dropna()
tickers = list(dict.fromkeys(data.to_yahoo_symbol(s) for s in symbols))
key = f"{market}-{sector}"

# Stahuje se až po kliknutí, aby se velký sektor nespustil omylem.
st.caption(f"Počet firem v sektoru: {len(tickers)}")
if st.button("Načíst data", type="primary"):
    st.session_state["loaded"] = key
    st.session_state.pop("sector_result", None)
if st.session_state.get("loaded") != key:
    st.stop()

if "sector_result" not in st.session_state:
    bar = st.progress(0.0, text="Stahuji data z Yahoo Finance…")
    st.session_state["sector_result"] = data.fetch_many(
        tickers, lambda i, n: bar.progress(i / n, text=f"Stahuji data: {i} / {n}"))
    bar.empty()

raw, failed, skipped = st.session_state["sector_result"]
if failed:
    st.warning(f"Nepodařilo se načíst {len(failed)} firem."
               + (f" Stahování bylo zastaveno, {skipped} firem se nezkoušelo." if skipped else "")
               + " Kliknutím na „Načíst data“ to zkusíte znovu.")
    with st.expander("Nenačtené tickery"):
        st.write(", ".join(failed))

sector_df, dropped = data.clean_fundamentals(raw)
if dropped:
    st.caption(f"Vyřazeno {dropped} firem bez úplných údajů (např. ztrátové firmy nemají P/E).")
if sector_df.empty:
    st.error("Pro tento sektor nejsou dostupná žádná kompletní data.")
    st.stop()

filters = st.columns(4)
mask = sector_df["P/E"].notna()
for column, name in zip(filters, ["P/E", "ROE", "Div", "Market Cap (B)"]):
    with column:
        mask &= range_filter(sector_df, name, key)
filtered = sector_df[mask].reset_index(drop=True)

if filtered.empty:
    st.info("Zvoleným filtrům neodpovídá žádná firma.")
    st.stop()

s1, s2, s3 = st.columns(3)
s1.metric("Firem po filtrování", len(filtered))
s2.metric("Medián P/E (celý sektor)", f"{sector_df['P/E'].median():.2f}")
s3.metric("Medián ROE (celý sektor)", f"{sector_df['ROE'].median():.2f} %")

st.subheader(f"Firmy v sektoru: {sector}")
st.caption("Kliknutím na výběr vlevo od řádku otevřete detail firmy. Kvartily se počítají za celý sektor.")
event = st.dataframe(filtered, hide_index=True, width="stretch",
                     on_select="rerun", selection_mode="single-row", key=f"{key}-table")
rows = [r for r in event.selection.rows if r < len(filtered)]
if rows:
    chosen = filtered.iloc[rows[0]]["Ticker"]
    if st.button(f"Zobrazit detail {chosen}"):
        st.session_state["ticker"] = chosen
        st.switch_page("views/detail.py")

st.download_button("Stáhnout CSV", filtered.to_csv(index=False).encode("utf-8-sig"),
                   file_name=f"{market} - {sector}.csv".replace("/", "-"), mime="text/csv")

labels = st.checkbox("Zobrazit tickery v grafech", value=len(filtered) <= 40, key=f"{key}-labels")
tab_roe, tab_div, tab_mc = st.tabs(["P/E vs ROE", "P/E vs Div", "P/E vs Market Cap"])
with tab_roe:
    st.caption("Velikost bodu odpovídá tržní kapitalizaci.")
    st.plotly_chart(charts.pe_scatter(filtered, "ROE", "Market Cap (B)", labels), width="stretch")
with tab_div:
    st.caption("Velikost bodu odpovídá tržní kapitalizaci.")
    st.plotly_chart(charts.pe_scatter(filtered, "Div", "Market Cap (B)", labels), width="stretch")
with tab_mc:
    st.caption("Logaritmická osa Y. Velikost bodu odpovídá dividendovému výnosu.")
    st.plotly_chart(charts.pe_scatter(filtered, "Market Cap (B)", "Div", labels, log_y=True),
                    width="stretch")
