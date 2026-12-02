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

# --- Page-specific filters (not shared with other pages) ------------------------------------------
f1, f2, f3 = st.columns([2, 2, 1.3])
risks = sorted(book["risk_profile"].unique())
risk_sel = f1.multiselect("Risk profile", risks, default=risks)
aum_max_m = float(book["aum"].max() / 1e6)
lo, hi = f2.slider("Ending AUM range ($M)", 0.0, round(aum_max_m + 0.5, 1), (0.0, round(aum_max_m + 0.5, 1)),
                   step=0.1, format="$%.1fM")
hide_suspect = f3.toggle("Exclude suspect returns", value=True,
                         help="Hide clients whose year-end return is flagged is_return_suspect = 1 (a data-quality flag).")

view = book[book["risk_profile"].isin(risk_sel) & book["aum"].between(lo * 1e6, hi * 1e6)]
if hide_suspect:
    view = view[view["is_return_suspect"] == 0]

extra = f"Risk: {'all' if len(risk_sel) == len(risks) else ', '.join(risk_sel)} · AUM ${lo:.1f}M–${hi:.1f}M"
extra += " · suspect returns excluded" if hide_suspect else " · suspect returns included"
ui.filter_caption(extra)
if view.empty:
    st.warning("No clients match these filters. Widen the AUM range or add a risk profile.")
    st.stop()

beat = (view["active_alpha_ytd"] > 0).mean()
st.subheader(f"{len(view):,} clients, {m.money(view['aum'].sum())} in AUM: {beat:.0%} beat their benchmark in {year}")

table = view.sort_values("aum", ascending=False).assign(
    aum_m=lambda d: d["aum"] / 1e6, ret_pct=lambda d: d["return_ytd"] * 100,
    bench_pct=lambda d: d["benchmark_return_ytd"] * 100, alpha_pct=lambda d: d["active_alpha_ytd"] * 100)
cols = ["client_id", "client", "client_tier", "risk_profile", "advisor", "region", "benchmark",
        "aum_m", "ret_pct", "bench_pct", "alpha_pct", "is_return_suspect"]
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
        "is_return_suspect": st.column_config.CheckboxColumn("Suspect return"),
    },
)
csv = table[cols[:7] + ["aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]]
st.download_button("Download this client list (CSV)", csv.to_csv(index=False).encode("utf-8"),
                   file_name=f"wildcat_clients_{year}.csv", mime="text/csv", icon="⬇️")
st.caption(f"Balances and year-to-date returns on {last:%d %b %Y}, the last snapshot of {year}.")

# --- One client: return vs benchmark through the year -------------------------------------------
st.divider()
labels = (table["client"] + " (#" + table["client_id"].astype(str) + ")").tolist()
if st.session_state.get("client_pick") not in labels:
    st.session_state["client_pick"] = labels[0]
pick = st.selectbox("Client detail", labels, key="client_pick")
cid = int(pick.rsplit("#", 1)[1].rstrip(")"))
hist = snaps[(snaps["client_id"] == cid) & (snaps["year"] == year)].sort_values("month")
info = hist.iloc[-1]

alpha = info["active_alpha_ytd"]
verb = "beat" if alpha > 0 else "trailed"
st.subheader(f"{info['client']} {verb} the {info['benchmark']} by {abs(alpha):.1%} in {year}")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Ending AUM", m.money(info["aum"]), border=True)
k2.metric("Return YTD", ui.pct(info["return_ytd"]), border=True)
k3.metric(f"Benchmark YTD ({info['benchmark']})", ui.pct(info["benchmark_return_ytd"]), border=True)
k4.metric("Alpha YTD", ui.pct(alpha, 2), border=True)
st.caption(f"{info['client_tier']} · {info['risk_profile']} · advisor {info['advisor']} ({info['region']})")
if info["is_return_suspect"] == 1:
    st.warning("This client's return is flagged as suspect (is_return_suspect = 1). It is excluded from the "
               "AUM-weighted alpha on the other pages; treat the numbers below with caution.")

fig = go.Figure()
fig.add_scatter(x=hist["month"], y=hist["return_ytd"], mode="lines+markers", name="Client",
                line_color=ui.ACCENT, hovertemplate="%{x|%b %Y}: %{y:.1%}<extra>Client</extra>")
fig.add_scatter(x=hist["month"], y=hist["benchmark_return_ytd"], mode="lines", name=info["benchmark"],
                line=dict(color=ui.GREY, dash="dash"), hovertemplate="%{x|%b %Y}: %{y:.1%}<extra>Benchmark</extra>")
fig.update_layout(title="Year-to-date return vs benchmark, by month", height=360, plot_bgcolor="white",
                  margin=dict(l=10, r=10, t=60, b=10), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0))
fig.update_yaxes(tickformat=".0%", zeroline=True, zerolinecolor="#999999", gridcolor="#EEEEEE")
st.plotly_chart(fig, width="stretch")
