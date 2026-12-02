"""Advisor Explorer: extends the Assignment 7 report (which stopped at tier level) down to each advisor.

Question: how is each advisor doing on AUM, clients and pricing compared with the firm, and
what does one advisor's book look like?
"""

import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat import ui

c = ui.ctx()
seg, cur, prev, year = c["seg"], c["cur"], c["prev"], c["year"]
monthly, clients = c["monthly"], c["clients"]

st.title(f"Advisor Explorer, {year}")
ui.filter_caption()
ui.stop_if_empty(cur, "this year, client tier and region")

# Firm fee rate: the same year and client tiers, ALL advisors and regions
# (the Power BI measure removes the advisor filter: CALCULATE(..., REMOVEFILTERS(dim_advisor))).
firm_cur = monthly[(monthly["year"] == year) & monthly["client_tier"].isin(c["tiers"])]
firm_rate = m.effective_fee_rate_bps(firm_cur)

board = m.advisor_scorecard(cur, firm_rate)
below = (board["flag"] == "Below firm").sum()
above = (board["flag"] == "Above firm").sum()

st.subheader(f"{len(board)} advisors: {above} price above the firm's {ui.bps(firm_rate)}, {below} below")
st.caption(f"Firm fee rate = fees × 12 × 10,000 ÷ fee basis for {year} and the selected tiers, all advisors. "
           f"Flag: more than ±{m.GAP_FLAG_BPS:.0f} bps from the firm rate. Click a column header to sort.")

view = board.assign(ending_aum_m=board["ending_aum"] / 1e6, fees_m=board["fees"] / 1e6)
st.dataframe(
    view[["advisor", "region", "ending_aum_m", "clients", "fees_m", "fee_rate_bps", "gap_bps", "flag"]],
    hide_index=True, width="stretch",
    column_config={
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "ending_aum_m": st.column_config.ProgressColumn(
            "Ending AUM", format="$%.1fM", min_value=0, max_value=float(view["ending_aum_m"].max())),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "fees_m": st.column_config.NumberColumn("Fees", format="$%.2fM"),
        "fee_rate_bps": st.column_config.NumberColumn("Fee rate (bps)", format="%.1f"),
        "gap_bps": st.column_config.NumberColumn("Gap vs firm (bps)", format="%+.1f"),
        "flag": st.column_config.TextColumn("Flag"),
    },
)

# --- Drill into one advisor ----------------------------------------------------------------------
st.divider()
options = board.sort_values("advisor")["advisor"].tolist()
# Streamlit forgets a widget's key when its page is not shown, so the choice is kept in a separate,
# non-widget key ("advisor_choice") and used as the default when the page is opened again.
saved = st.session_state.get("advisor_choice")
default = saved if saved in options else board.iloc[0]["advisor"]
name = st.selectbox("Drill into one advisor", options, index=options.index(default))
st.session_state["advisor_choice"] = name

a_seg = seg[seg["advisor"] == name]
a_cur = a_seg[a_seg["year"] == year]
a_prev = a_seg[a_seg["year"] == year - 1]
row = board[board["advisor"] == name].iloc[0]
ui.stop_if_empty(a_cur, f"{name} in {year}")

st.subheader(f"{name} ({row['region']}): {m.money(m.ending_aum(a_cur))} across {m.ending_clients(a_cur)} clients")
k1, k2, k3, k4, k5 = st.columns(5)
end, end0 = m.ending_aum(a_cur), m.ending_aum(a_prev)
delta = None if a_prev.empty or end0 == 0 else f"{m.pct_change(end, end0):+.1%} vs {year - 1}"
k1.metric("Ending AUM", m.money(end), delta, border=True)
k2.metric("Clients", f"{m.ending_clients(a_cur):,}", border=True)
k3.metric("Net Flows", m.money(m.net_flows(a_cur)), border=True)
k4.metric("Fee rate", ui.bps(row["fee_rate_bps"]),
          None if row["gap_bps"] != row["gap_bps"] else f"{row['gap_bps']:+.1f} bps vs firm",
          delta_color="off", border=True)
alpha = m.weighted_alpha(a_cur)
k5.metric(f"AUM-weighted alpha: {m.alpha_signal(alpha)}", ui.pct(alpha, 2), border=True,
          help="Suspect returns excluded. Outperforming ≥ +2%, Lagging ≤ −2%, otherwise In line.")

left, right = st.columns(2)
trend = m.aum_trend(a_seg)
fig = go.Figure(go.Scatter(x=trend["month"], y=trend["ending_aum"] / 1e6, mode="lines", line_color=ui.ACCENT,
                           customdata=[m.money(v) for v in trend["ending_aum"]],
                           hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>"))
fig.update_layout(title=f"{name}'s AUM: {m.money(trend['ending_aum'].iloc[0])} → {m.money(trend['ending_aum'].iloc[-1])}",
                  height=380, margin=dict(l=10, r=10, t=60, b=10), plot_bgcolor="white")
fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="M", tickformat=",.0f", gridcolor="#EEEEEE")
fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-01", fillcolor=ui.LIGHT_GREY, opacity=0.25, line_width=0)
left.plotly_chart(fig, width="stretch")

# Top 10 clients by ending AUM: each client's balance on the last month of the year
cl = clients[(clients["advisor"] == name) & (clients["year"] == year)]
last = cl["month"].max()
top = cl[cl["month"] == last].nlargest(10, "aum")
share = top["aum"].sum() / end if end else float("nan")
right.markdown(f"**Top 10 clients hold {ui.pct(share, 0)} of {name.split()[0]}'s AUM**")
right.dataframe(
    top.assign(aum_m=top["aum"] / 1e6, alpha_pct=top["active_alpha_ytd"] * 100)[
        ["client", "client_tier", "aum_m", "alpha_pct", "is_return_suspect"]],
    hide_index=True, width="stretch",
    column_config={
        "client": "Client", "client_tier": "Tier",
        "aum_m": st.column_config.ProgressColumn("Ending AUM", format="$%.2fM", min_value=0,
                                                 max_value=float(top["aum"].max() / 1e6) if len(top) else 1.0),
        "alpha_pct": st.column_config.NumberColumn("Alpha YTD", format="%.2f%%"),
        "is_return_suspect": st.column_config.CheckboxColumn(
            "Suspect", help="is_return_suspect = 1: this alpha is not reliable and is left out of the weighted alpha."),
    },
)
right.caption(f"Balances on {last:%d %b %Y}, the last snapshot of {year}.")
