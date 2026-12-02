"""Growth Overview: the Assignment 7 Power BI page "Growth Drivers", rebuilt in Streamlit.

Question: where did this year's AUM growth come from (markets or new money), and which
client tiers and regions drove it?
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat import ui

c = ui.ctx()
seg, cur, year = c["seg"], c["cur"], c["year"]

g = m.growth_split(seg, year)
st.title(f"Where did {year} growth come from?")
ui.filter_caption()
ui.stop_if_empty(cur, "this year, client tier and region")

# --- KPI cards (value · comparison · context) -------------------------------------------------
k1, k2, k3, k4 = st.columns(4)
yoy = None if g["aum_yoy"] != g["aum_yoy"] else f"{g['aum_yoy']:+.1%} vs {year - 1}"
k1.metric("Ending AUM", m.money(g["ending_aum"]), yoy, border=True,
          help="AUM on the last month of the year (a balance, never summed across months).")
k2.metric("Net Flows", m.money(g["net_flows"]), border=True, help="Deposits minus withdrawals in the year.")
k3.metric("Market Change", m.money(g["market_change"]), border=True,
          help="(Ending AUM − Ending AUM last year) − Net Flows. Includes fees and other cash effects; see below.")
k4.metric("Organic Growth Rate", ui.pct(g["organic_growth"], 2), border=True,
          help="Net Flows ÷ Ending AUM last year.")

no_prior = g["ending_aum_ly"] != g["ending_aum_ly"]       # NaN: the first year has no prior year
if no_prior:
    st.info(f"{year} is the first year in the data, so there is no {year - 1} balance to compare with: "
            "Market Change, Organic Growth and the growth split are not available. Pick 2021–2024 in the sidebar.")
else:
    # --- Firm split: one stacked bar, the title computed from the data (Assignment 7 [Split Title]) ---
    firm = {"segment": "Selection", **g}
    firm_df = pd.DataFrame([firm])
    tiers_df = m.split_by(seg, year, "client_tier")
    regions_df = m.split_by(seg, year, "region")
    x_range = ui.shared_range(firm_df, tiers_df, regions_df)

    st.plotly_chart(ui.split_bar(firm_df, "segment", m.split_title(g, year), x_range=x_range, height=210),
                    width="stretch")

    # --- The same split by client tier and by region, on one shared axis ----------------------
    left, right = st.columns(2)
    top_tier = tiers_df.iloc[0]
    tier_title = (f"{top_tier['client_tier']} added the most: {m.money(top_tier['aum_change'])} "
                  f"({top_tier['aum_change'] / g['aum_change']:.0%})"
                  if g["aum_change"] > 0 else f"AUM change by client tier, {year}")
    left.plotly_chart(ui.split_bar(tiers_df, "client_tier", tier_title, x_range=x_range), width="stretch")
    top_region = regions_df.iloc[0]
    region_title = (f"{top_region['region']} added the most: {m.money(top_region['aum_change'])}"
                    if g["aum_change"] > 0 else f"AUM change by region, {year}")
    right.plotly_chart(ui.split_bar(regions_df, "region", region_title, x_range=x_range,
                                    height=320 + 20 * max(0, len(regions_df) - 3)), width="stretch")

    # the tier whose growth came most from new money (the Assignment 7 "only Retail" insight)
    # Share of each tier's growth that came from new money. Only meaningful when the tier grew and both
    # parts pushed the same way (0 <= net flows <= change); in a down year or an offsetting year it is skipped.
    ok = tiers_df[(tiers_df["aum_change"] > 0) & (tiers_df["net_flows"] >= 0)
                  & (tiers_df["net_flows"] <= tiers_df["aum_change"])].copy()
    over = tiers_df[(tiers_df["aum_change"] > 0) & (tiers_df["net_flows"] > tiers_df["aum_change"])]
    if len(over):       # net flows larger than the whole change: market change was negative for this tier
        o = over.iloc[0]
        st.caption(f"{o['client_tier']}'s net flows ({m.money(o['net_flows'])}) were larger than its whole AUM change "
                   f"({m.money(o['aum_change'])}): market change was {m.money(o['market_change'])}."
                   .replace("$", "\\$"))      # escape $ so Markdown doesn't read "$...$" as a formula
    elif len(ok):
        ok["flow_share"] = ok["net_flows"] / ok["aum_change"]
        lead = ok.sort_values("flow_share", ascending=False).iloc[0]
        st.caption(f"Net flows were {lead['flow_share']:.0%} of {lead['client_tier']}'s AUM growth, the highest "
                   f"share of any tier that grew. Hover over a bar for its net flows.")

# --- AUM trend: summed across tiers and advisors WITHIN each month, axis from zero -----------------
trend = m.aum_trend(seg)
fig = go.Figure(go.Scatter(x=trend["month"], y=trend["ending_aum"] / 1e9, mode="lines", line_color=ui.ACCENT,
                           customdata=[m.money(v) for v in trend["ending_aum"]],
                           hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>"))
start, end = trend["ending_aum"].iloc[0], trend["ending_aum"].iloc[-1]
fig.update_layout(title=f"AUM went from {m.money(start)} ({trend['month'].iloc[0]:%b %Y}) "
                        f"to {m.money(end)} ({trend['month'].iloc[-1]:%b %Y})",
                  height=320, margin=dict(l=10, r=10, t=60, b=10), plot_bgcolor="white")
fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="B", tickformat=",.0f", gridcolor="#EEEEEE")
fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-01", fillcolor=ui.LIGHT_GREY, opacity=0.25, line_width=0,
              annotation_text=str(year), annotation_position="top left")
st.plotly_chart(fig, width="stretch")

st.info("**Caveat:** Market Change is the AUM change not explained by net new money: investment performance "
        "*plus* fees and other cash effects. It is not a pure market return.", icon="⚠️")
