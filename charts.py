"""Grafy."""
import pandas as pd
import plotly.express as px


def price_chart(hist: pd.DataFrame):
    fig = px.line(hist, y=["Close", "MA50", "MA200"], title="Uzavírací ceny s MA50 a MA200")
    fig.update_layout(height=500, xaxis_title=None, yaxis_title="Cena", legend_title=None,
                      hovermode="x unified")
    return fig


def pe_scatter(df: pd.DataFrame, y: str, size: str | None = None,
               labels: bool = True, log_y: bool = False):
    """Bodový graf P/E proti zvolené metrice."""
    if size and not (df[size] > 0).any():
        size = None
    plot_df = df.assign(**{size: df[size].clip(lower=0)}) if size else df
    fig = px.scatter(
        plot_df, x="P/E", y=y, size=size, size_max=40, log_y=log_y,
        text="Ticker" if labels else None, hover_name="Name",
        hover_data={"Ticker": True, "P/E": ":.2f", "ROE": ":.2f", "Div": ":.2f",
                    "Market Cap (B)": ":.2f"},
        title=f"P/E vs {y}",
    )
    fig.update_traces(marker=dict(opacity=0.7), textposition="top center")
    if not size:
        fig.update_traces(marker=dict(size=12))
    fig.update_layout(height=600)
    return fig
