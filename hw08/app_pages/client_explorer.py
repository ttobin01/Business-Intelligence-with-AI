"""Client Explorer: extends the Assignment 7 report (top 10 clients per tier) to every client.

Question: which clients match a profile (risk, size), and how did one client's return
compare with its benchmark this year?
"""

import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat import ui

c = ui.ctx()
year = c["year"]
snaps = c["clients"]                       # client-month rows, already filtered by tier and region

st.title(f"Client Explorer, {year}")

yr = snaps[snaps["year"] == year]
if yr.empty:
    ui.filter_caption()
ui.stop_if_empty(yr.rename(columns={"aum": "ending_aum"}), "this year, client tier and region")
last = yr["month"].max()
book = yr[yr["month"] == last].copy()      # each client's balance on the last snapshot of the year
# a client counts as "suspect" if ANY of its snapshots in the year has is_return_suspect = 1
book["suspect_in_year"] = book["client_id"].map(yr.groupby("client_id")["is_return_suspect"].max()).astype(int)

# --- Page-specific filters (not shared with other pages) ------------------------------------------
f1, f2, f3 = st.columns([2, 2, 1.3])
risks = sorted(book["risk_profile"].unique())
risk_sel = f1.multiselect("Risk profile", risks, default=risks)
aum_max_m = float(book["aum"].max() / 1e6)
lo, hi = f2.slider("Ending AUM range ($M)", 0.0, round(aum_max_m + 0.5, 1), (0.0, round(aum_max_m + 0.5, 1)),
                   step=0.1, format="$%.1fM")
hide_suspect = f3.toggle("Exclude suspect returns", value=True,
                         help="Hide clients with a return flagged is_return_suspect = 1 in any month of the year (a data-quality flag).")

view = book[book["risk_profile"].isin(risk_sel) & book["aum"].between(lo * 1e6, hi * 1e6)]
if hide_suspect:
    view = view[view["suspect_in_year"] == 0]

risk_text = "all" if len(risk_sel) == len(risks) else (", ".join(risk_sel) or "none selected")
extra = f"Risk: {risk_text} · AUM \\${lo:.1f}M–\\${hi:.1f}M"
extra += " · suspect returns excluded" if hide_suspect else " · suspect returns included"
ui.filter_caption(extra)
if view.empty:
    st.warning("No clients match these filters. Widen the AUM range or add a risk profile.")
    st.stop()

beat = m.share_beating_benchmark(view)
st.subheader(f"{len(view):,} clients, {m.money(view['aum'].sum())} in AUM: {beat:.0%} beat their benchmark in {year}")

table = view.sort_values("aum", ascending=False).assign(
    aum_m=lambda d: d["aum"] / 1e6, ret_pct=lambda d: d["return_ytd"] * 100,
    bench_pct=lambda d: d["benchmark_return_ytd"] * 100, alpha_pct=lambda d: d["active_alpha_ytd"] * 100)
cols = ["client_id", "client", "client_tier", "risk_profile", "advisor", "region", "benchmark",
        "aum_m", "ret_pct", "bench_pct", "alpha_pct", "suspect_in_year"]
st.dataframe(
    table[cols], hide_index=True, width="stretch", height=360,
    column_config={
        "client_id": st.column_config.NumberColumn("ID", format="%d"),
        "client": "Client", "client_tier": "Tier", "risk_profile": "Risk profile",
        "advisor": "Advisor", "region": "Region", "benchmark": "Benchmark",
        "aum_m": st.column_config.NumberColumn("Ending AUM", format="$%.2fM"),
        "ret_pct": st.column_config.NumberColumn("Return YTD", format="%.2f%%"),
        "bench_pct": st.column_config.NumberColumn("Benchmark YTD", format="%.2f%%"),
        "alpha_pct": st.column_config.NumberColumn("Alpha YTD", format="%.2f%%"),
        "suspect_in_year": st.column_config.CheckboxColumn("Suspect return", help="Flagged in at least one month of the year."),
    },
)
csv = table[cols[:7] + ["aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "suspect_in_year"]]
st.download_button("Download this client list (CSV)", csv.to_csv(index=False).encode("utf-8"),
                   file_name=f"wildcat_clients_{year}.csv", mime="text/csv", icon="⬇️")
st.caption(f"Balances and year-to-date returns on {last:%d %b %Y}, the last snapshot of {year}.")

# --- One client: return vs benchmark through the year -------------------------------------------
st.divider()
labels = (table["client"] + " (#" + table["client_id"].astype(str) + ")").tolist()
saved = st.session_state.get("client_choice")     # non-widget key, so the choice survives a page switch
pick = st.selectbox("Client detail", labels, index=labels.index(saved) if saved in labels else 0)
st.session_state["client_choice"] = pick
cid = int(pick.rsplit("#", 1)[1].rstrip(")"))
hist = snaps[(snaps["client_id"] == cid) & (snaps["year"] == year)].sort_values("month")
info = hist.iloc[-1]

alpha = info["active_alpha_ytd"]
if alpha > 0:
    headline = f"{info['client']} beat the {info['benchmark']} by {alpha:.1%} in {year}"
elif alpha < 0:
    headline = f"{info['client']} trailed the {info['benchmark']} by {-alpha:.1%} in {year}"
else:
    headline = f"{info['client']} matched the {info['benchmark']} in {year}"
st.subheader(headline)
k1, k2, k3, k4 = st.columns(4)
k1.metric("Ending AUM", m.money(info["aum"]), border=True)
k2.metric("Return YTD", ui.pct(info["return_ytd"]), border=True)
k3.metric(f"Benchmark YTD ({info['benchmark']})", ui.pct(info["benchmark_return_ytd"]), border=True)
k4.metric("Alpha YTD", ui.pct(alpha, 2), border=True)
st.caption(f"{info['client_tier']} · {info['risk_profile']} · advisor {info['advisor']} ({info['region']})")
n_suspect = int(hist["is_return_suspect"].sum())
if n_suspect:
    st.warning(f"{n_suspect} of this client's {len(hist)} snapshots in {year} are flagged as suspect returns "
               "(orange markers below). They are excluded from the AUM-weighted alpha on the other pages; "
               "treat the numbers below with caution.")

fig = go.Figure()
fig.add_scatter(x=hist["month"], y=hist["return_ytd"], mode="lines+markers", name="Client",
                line_color=ui.ACCENT, hovertemplate="%{x|%b %Y}: %{y:.1%}<extra>Client</extra>")
fig.add_scatter(x=hist["month"], y=hist["benchmark_return_ytd"], mode="lines", name=info["benchmark"],
                line=dict(color=ui.GREY, dash="dash"), hovertemplate="%{x|%b %Y}: %{y:.1%}<extra>Benchmark</extra>")
sus = hist[hist["is_return_suspect"] == 1]
if len(sus):
    fig.add_scatter(x=sus["month"], y=sus["return_ytd"], mode="markers", name="Suspect return",
                    marker=dict(color=ui.ORANGE, size=11, line=dict(color="#B05A2B", width=1)),
                    hovertemplate="%{x|%b %Y}: %{y:.1%} (suspect)<extra></extra>")
fig.update_layout(title="Year-to-date return vs benchmark, by month", height=360, plot_bgcolor="white",
                  margin=dict(l=10, r=10, t=60, b=10), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))
fig.update_yaxes(tickformat=".0%", zeroline=True, zerolinecolor="#999999", gridcolor="#EEEEEE")
st.plotly_chart(fig, width="stretch")
