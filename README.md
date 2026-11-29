# Finanční dashboard

Streamlit aplikace nad daty z Yahoo Finance: detail firmy (ceny, MA50/MA200, dividendy)
a srovnání firem v sektoru (P/E, ROE, dividendový výnos, tržní kapitalizace).

## Spuštění

```bash
pip install -r requirements.txt
streamlit run aplikace.py
```

## Struktura

| Soubor | Obsah |
|---|---|
| `aplikace.py` | vstupní bod a navigace |
| `data.py` | načítání dat, cache, výpočty |
| `charts.py` | grafy |
| `views/` | jednotlivé stránky |
| `*.csv` | statické seznamy firem (občas je potřeba aktualizovat) |
| `notebooks/` | nesouvisející cvičné notebooky |

`nasdaq.csv` aplikace nepoužívá. Seznam S&P 500 se stahuje z datahub.io.
