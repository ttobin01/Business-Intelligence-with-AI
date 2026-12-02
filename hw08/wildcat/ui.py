"""Shared Streamlit helpers for the pages: colors, the shared filter state, captions and empty states.

KPI logic does NOT live here; it is in metrics.py (no Streamlit). This file only displays.
"""

import math

import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m

ACCENT = "#118DFF"      # one accent color (Net Flows, the highlighted bar or line), as in the Assignment 7 report
GREY = "#808080"        # Market Change and other context marks
LIGHT_GREY = "#C8C8C8"
ORANGE = "#F0A787"      # only for "bad" values (negative alpha, below-firm flag), as in Assignment 7

TIERS = ["Retail", "HNW", "UHNW"]


def ctx():
    """The filtered data and filter values that streamlit_app.py prepared for this run."""
    return st.session_state["_ctx"]


def filter_caption(extra=""):
    """One-line caption listing the active shared filters (and any page filter), so a screenshot can't be misread."""
    c = ctx()
    tiers = "all tiers" if len(c["tiers"]) == len(TIERS) else (", ".join(c["tiers"]) or "none selected")
    regions = ("all regions" if len(c["regions"]) == len(c["all_regions"])
               else (", ".join(c["regions"]) or "none selected"))
    text = f"Filters · Year: {c['year']} · Client tier: {tiers} · Region: {regions}"
    if extra:
        text += f" · {extra}"
    st.caption(text)


def stop_if_empty(df, what="this selection"):
    """Show a friendly warning and stop the page if df has no rows or no AUM."""
    if df is None or len(df) == 0 or ("ending_aum" in df and df["ending_aum"].sum() == 0):
        st.warning(f"No data for {what}. Change the filters in the sidebar (at least one client tier and one region).")
        st.stop()


def pct(x, digits=1, signed=False):
    """Format a ratio as a percent; NaN as n/a."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:+.{digits}%}" if signed else f"{x:.{digits}%}"


def bps(x):
    """Format basis points with one decimal; NaN as n/a."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:.1f} bps"


def split_bar(parts, label_col, title, x_range=None, height=320):
    """Horizontal stacked bar in $M: Net Flows (accent) + Market Change (grey) per row of `parts`, largest on top, axis from zero."""
    parts = parts.iloc[::-1]          # Plotly draws the first category at the bottom; largest change on top
    nf = parts["net_flows"] / 1e6
    mc = parts["market_change"] / 1e6
    fig = go.Figure()
    fig.add_bar(y=parts[label_col], x=nf, orientation="h", name="Net flows", marker_color=ACCENT,
                customdata=[m.money(v) for v in parts["net_flows"]],
                hovertemplate="%{y}<br>Net flows: %{customdata}<extra></extra>")
    fig.add_bar(y=parts[label_col], x=mc, orientation="h", name="Market change", marker_color=GREY,
                text=[m.money(v) for v in parts["market_change"]], textposition="inside",
                insidetextanchor="middle", textangle=0, textfont_color="white",
                customdata=[m.money(v) for v in parts["market_change"]],
                hovertemplate="%{y}<br>Market change: %{customdata}<extra></extra>")
    # total label (the AUM change) just past the end of each bar
    ends = [max(n, 0) + max(c, 0) for n, c in zip(nf, mc)]
    fig.add_scatter(y=parts[label_col], x=ends, mode="text", text=["  " + m.money(v) for v in parts["aum_change"]],
                    textposition="middle right", showlegend=False, hoverinfo="skip")
    fig.update_layout(barmode="relative", title=title, height=height, margin=dict(l=10, r=10, t=70, b=10),
                      uniformtext_minsize=10, uniformtext_mode="hide",
                      legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0), plot_bgcolor="white")
    fig.update_xaxes(tickprefix="$", ticksuffix="M", tickformat=",.0f", showgrid=False,
                     zeroline=True, zerolinecolor="#999999")
    if x_range is not None:
        fig.update_xaxes(range=[x_range[0] / 1e6, x_range[1] / 1e6])
    else:
        fig.update_xaxes(rangemode="tozero")
    fig.update_yaxes(title=None)
    return fig


def shared_range(*tables):
    """One x-axis range for several split charts, so equal dollars get equal length (includes zero; 15% room for labels)."""
    hi, lo = 0.0, 0.0
    for t in tables:
        for n, c in zip(t["net_flows"], t["market_change"]):
            hi = max(hi, max(n, 0) + max(c, 0))
            lo = min(lo, min(n, 0) + min(c, 0))
    return (lo * 1.15, hi * 1.15)
