"""Wildcat Capital Insights: entry point.

Run from the hw08/ folder:   streamlit run streamlit_app.py

This file: page config, loads the data once (cached), draws the shared sidebar filters
(stored in st.session_state with key=, so they persist across pages), filters the data in ONE place,
and hands the result to the pages through st.session_state["_ctx"]. Then st.navigation runs the page.
"""

import streamlit as st

from wildcat import data
from wildcat.ui import TIERS

st.set_page_config(page_title="Wildcat Capital Insights", page_icon="📈", layout="wide")


# ---------------------------------------------------------------------------
# Data: read the CSVs and aggregate once; every rerun and every page reuses the cached result
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner="Reading the Wildcat Capital CSVs…")
def get_tables():
    """The six raw tables, read once per app process."""
    return data.load_tables()


@st.cache_data(show_spinner="Building the monthly table…")
def get_monthly():
    """Monthly table (month x tier x advisor, 4,500 rows) from the six CSVs."""
    return data.build_monthly(get_tables())


@st.cache_data(show_spinner="Building client snapshots…")
def get_client_snapshots():
    """Client-month table for the Client Explorer (one row per client per month)."""
    return data.client_snapshots(get_tables())


monthly = get_monthly()
clients = get_client_snapshots()

years = sorted(monthly["year"].unique().tolist())
all_regions = sorted(monthly["region"].unique().tolist())

# ---------------------------------------------------------------------------
# Shared sidebar filters (the same on every page). Defaults are set once; key= keeps the
# selection when the user switches pages.
# ---------------------------------------------------------------------------

st.session_state.setdefault("year", years[-1])
st.session_state.setdefault("tiers", list(TIERS))
st.session_state.setdefault("regions", list(all_regions))

with st.sidebar:
    st.header("Filters")
    year = st.selectbox("Year", years, key="year",
                        help="Balances (AUM, clients) are the last month of this year; flows and fees are summed over it.")
    tiers = st.multiselect("Client tier", TIERS, key="tiers")
    regions = st.multiselect("Region", all_regions, key="regions", help="Region of the advisor on each record.")
    st.caption("These filters apply to every page.")

# Filter in ONE place. `seg` keeps all years (for prior-year comparisons and trends);
# `cur` / `prev` are the selected year and the year before.
seg = monthly[monthly["client_tier"].isin(tiers) & monthly["region"].isin(regions)]
st.session_state["_ctx"] = {
    "monthly": monthly,
    "clients": clients[clients["client_tier"].isin(tiers) & clients["region"].isin(regions)],
    "seg": seg,
    "cur": seg[seg["year"] == year],
    "prev": seg[seg["year"] == year - 1],
    "year": year,
    "first_year": years[0],
    "tiers": tiers,
    "regions": regions,
    "all_regions": all_regions,
}

pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon="📊", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon="🧑‍💼"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon="🔎"),
    st.Page("app_pages/about.py", title="About", icon="ℹ️"),
]
st.navigation(pages).run()
