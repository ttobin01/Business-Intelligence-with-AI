"""About: KPI definitions, data limitations and the AI-assisted, audited summary."""

from pathlib import Path

import streamlit as st

from wildcat import metrics as m
from wildcat import ui

SUMMARY_FILE = Path(__file__).resolve().parent.parent / "claude" / "audited_summary.md"

st.title("About this app")
ui.filter_caption("the summary and limitations below describe 2024, all tiers and regions, whatever the filters")
st.markdown(
    "**Wildcat Capital Insights** rebuilds the Assignment 7 Power BI report *Where did 2024 growth come from?* "
    "as a multi-page Streamlit app and extends it with advisor and client drill-downs. Every number comes from "
    "the functions in `wildcat/metrics.py`, which are tested against the verified Assignment 6 values "
    "(`tests/test_metrics.py`)."
)

st.header("KPI definitions")
st.markdown(f"""
| KPI | Definition | Type |
|---|---|---|
| Ending AUM | AUM on the **last month** of the selection that has AUM, summed across clients | Balance: never summed across months |
| Ending AUM LY | The same balance one year earlier (December of the prior year) | Balance |
| AUM YoY % | Ending AUM ÷ Ending AUM LY − 1 | Ratio |
| Ending Clients | Clients with a snapshot in that last month | Balance |
| Net Flows | Deposits − Withdrawals (Buy, Sell, Dividend and Advisory Fee are ignored) | Flow: summed |
| Market Change | (Ending AUM − Ending AUM LY) − Net Flows | Flow |
| Organic Growth Rate | Net Flows ÷ Ending AUM LY | Ratio |
| Total Fees | Sum of fee amounts | Flow |
| Effective Fee Rate (bps) | Fees × 12 × 10,000 ÷ fee basis (`aum_basis`), recomputed from sums | Ratio |
| Fee Yield (bps) | Fees × 12 × 10,000 ÷ sum of monthly AUM | Ratio |
| AUM-Weighted Alpha | Σ(AUM × active alpha YTD) ÷ Σ AUM on the last month, **suspect returns excluded** | Ratio |
| Alpha Signal | Outperforming if alpha ≥ +{m.ALPHA_OUTPERFORM:.0%}, Lagging if ≤ {m.ALPHA_LAG:.0%}, otherwise In line | Label |
| Gap vs firm | Advisor's fee rate − the firm's fee rate (same year and tiers, all advisors); flagged beyond ±{m.GAP_FLAG_BPS:.0f} bps | bps |

Rates are always recomputed from sums, never averaged. The first year (2020) has no prior year, so its
prior-year comparisons show **n/a**, not 0.
""")

st.header("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital is a teaching dataset (2,500 clients, 25 advisors, 2020–2024), not real client records.
- **Market Change is not a pure market return.** It is everything in the AUM change that is not net new money:
  investment performance *plus* fees and other cash effects. In 2023 it also absorbs the balances of 175 clients who left.
- **Timing.** Balances are the 1 December snapshots, but net flows cover the whole calendar year. Measured over the same
  window as the balances, 2024 net flows would be $76.5M instead of $77.5M (0.05% of the AUM change).
- **Suspect returns.** 3,875 of 129,547 client-months are flagged `is_return_suspect = 1`. They count in AUM but are
  excluded from the AUM-weighted alpha; the Client Explorer can hide them.
- **Post-departure transactions.** 516 deposits and withdrawals in 2023 are dated after the client left
  (`is_post_departure_txn = 1`). They are kept, as in the Power BI Net Flows measure, and add about 1.6M dollars
  (2%) to 2023 net flows; 2024 has none.
- **Region** is the region of the advisor on each record, the same relationship as the Power BI model.
""")

st.header("Summary for the managing director")
st.caption("AI-assisted (drafted with Claude Desktop from verified numbers only), then edited and audited by me. "
           "Static text: the app makes no live AI calls.")
if SUMMARY_FILE.exists():
    # escape $ so Streamlit's Markdown doesn't read "$12.73B ... $10.64B" as a LaTeX formula
    st.markdown(SUMMARY_FILE.read_text(encoding="utf-8").replace("$", "\\$"))
else:
    st.warning("The audited summary has not been added yet (claude/audited_summary.md).")
