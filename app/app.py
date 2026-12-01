import os
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env", override=False)

st.set_page_config(
    page_title="Poland Banking Sector Resilience & Credit Cycle Monitor",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom executive dark-slate styling
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2rem;
        max-width: 1440px;
    }
    div[data-testid="stMetric"] {
        background-color: #131722;
        border: 1px solid #262c3a;
        border-radius: 10px;
        padding: 14px 18px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.25);
    }
    div[data-testid="stMetric"] label {
        font-size: 0.82rem;
        color: #9aa4b2;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .regime-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        letter-spacing: 0.04em;
        background-color: #1e293b;
        color: #38bdf8;
        border: 1px solid #0284c7;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_engine():
    password = (os.getenv("MSSQL_SA_PASSWORD") or "").strip()
    url = URL.create(
        drivername="mssql+pymssql",
        username=os.getenv("DB_USER", "sa"),
        password=password,
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "1433")),
        database="PolandBankingAnalytics",
    )
    return create_engine(url, pool_pre_ping=True)


@st.cache_data(ttl=60)
def load_credit_cycle() -> pd.DataFrame:
    engine = get_engine()
    query = text("""
        SELECT
            reporting_month,
            total_loans_pln_m,
            household_mortgages_pln_m,
            total_deposits_pln_m,
            loan_to_deposit_pct,
            household_mortgage_share_pct,
            credit_growth_yoy_pct,
            credit_growth_3m_ann_pct,
            mortgage_growth_yoy_pct,
            credit_momentum_spread_pp,
            credit_cycle_phase,
            npl_ratio_pct,
            npl_yoy_change_pp,
            tcr_pct,
            lcr_pct,
            nsfr_pct,
            roe_pct
        FROM marts.credit_cycle
        ORDER BY reporting_month;
    """)
    with engine.connect() as conn:
        df = pd.read_sql(query, conn)

    if not df.empty:
        df["reporting_month"] = pd.to_datetime(df["reporting_month"])
        df["total_loans_pln_bn"] = df["total_loans_pln_m"] / 1000.0
        df["total_deposits_pln_bn"] = df["total_deposits_pln_m"] / 1000.0
        df["household_mortgages_pln_bn"] = df["household_mortgages_pln_m"] / 1000.0
    return df


def format_phase_label(raw_phase: str) -> str:
    return str(raw_phase).replace("_", " ").title()


df_all = load_credit_cycle()

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("Executive Controls")
    if st.button("Refresh Warehouse Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    if not df_all.empty:
        min_date = df_all["reporting_month"].min().date()
        max_date = df_all["reporting_month"].max().date()
        date_range = st.date_input(
            "Reporting Horizon",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )
        phases = sorted(df_all["credit_cycle_phase"].dropna().unique().tolist())
        selected_phases = st.multiselect(
            "Credit Cycle Regime Filter",
            options=phases,
            default=phases,
            format_func=format_phase_label,
        )
    else:
        date_range = None
        selected_phases = []

    st.divider()
    st.markdown(
        """
        **Supervisory Reference Floors**
        - **TCR (Total Capital):** `>= 8.0%` (Pillar 1)
        - **LCR (Liquidity Coverage):** `>= 100.0%`
        - **NSFR (Net Stable Funding):** `>= 100.0%`
        """
    )

# --- HEADER ---
st.title("Poland Banking Sector Resilience & Credit Cycle Monitor")
st.caption(
    "Supervisory & Macro-Credit Intelligence | Warehouse: `PolandBankingAnalytics.marts.credit_cycle` (KNF / NBP Pipeline)"
)

if df_all.empty:
    st.warning(
        "No records found in `marts.credit_cycle`. Seed `raw.knf_monthly_metrics` and run `dbt run` to populate the monitor."
    )
    st.stop()

# Apply sidebar filters
df = df_all.copy()
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_dt, end_dt = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    df = df[(df["reporting_month"] >= start_dt) & (df["reporting_month"] <= end_dt)]
if selected_phases:
    df = df[df["credit_cycle_phase"].isin(selected_phases)]

if df.empty:
    st.info("No reporting months match the current sidebar filter selection.")
    st.stop()

latest = df.iloc[-1]
prev = df.iloc[-2] if len(df) > 1 else latest

# --- EXECUTIVE BRIEFING BANNER ---
latest_period_str = latest["reporting_month"].strftime("%B %Y")
phase_clean = format_phase_label(latest["credit_cycle_phase"])
tcr_buffer = latest["tcr_pct"] - 8.0
lcr_buffer = latest["lcr_pct"] - 100.0

col_banner_left, col_banner_right = st.columns([3, 1])
with col_banner_left:
    st.markdown(
        f"**Executive Briefing ({latest_period_str}):** Sector remains well-capitalized and liquid "
        f"(**+{tcr_buffer:.2f} pp** above 8.0% Pillar 1 TCR floor; **+{lcr_buffer:.1f} pp** above 100% LCR floor), "
        f"while lending momentum indicates **{phase_clean}**."
    )
with col_banner_right:
    st.markdown(
        f'<div style="text-align:right;"><span class="regime-badge">REGIME: {phase_clean.upper()}</span></div>',
        unsafe_allow_html=True,
    )

st.markdown("")

# --- 6-KPI EXECUTIVE STRIP ---
k1, k2, k3, k4, k5, k6 = st.columns(6)

loans_mom = latest["total_loans_pln_bn"] - prev["total_loans_pln_bn"]
k1.metric(
    "Total Sector Loans",
    f"{latest['total_loans_pln_bn']:,.1f} bn PLN",
    f"{loans_mom:+.1f} bn MoM",
)

dep_mom = latest["total_deposits_pln_bn"] - prev["total_deposits_pln_bn"]
k2.metric(
    "Total Deposits",
    f"{latest['total_deposits_pln_bn']:,.1f} bn PLN",
    f"{dep_mom:+.1f} bn MoM",
)

ltd_mom = latest["loan_to_deposit_pct"] - prev["loan_to_deposit_pct"]
k3.metric(
    "Loan-to-Deposit",
    f"{latest['loan_to_deposit_pct']:.2f}%",
    f"{ltd_mom:+.2f} pp MoM",
    delta_color="off",
)

npl_delta = (
    f"{latest['npl_yoy_change_pp']:+.2f} pp YoY"
    if pd.notna(latest["npl_yoy_change_pp"])
    else f"{latest['npl_ratio_pct'] - prev['npl_ratio_pct']:+.2f} pp MoM"
)
k4.metric(
    "NPL Ratio",
    f"{latest['npl_ratio_pct']:.2f}%",
    npl_delta,
    delta_color="inverse",
)

tcr_mom = latest["tcr_pct"] - prev["tcr_pct"]
k5.metric(
    "Total Capital (TCR)",
    f"{latest['tcr_pct']:.2f}%",
    f"{tcr_mom:+.2f} pp MoM",
)

roe_mom = latest["roe_pct"] - prev["roe_pct"]
k6.metric(
    "Sector ROE",
    f"{latest['roe_pct']:.2f}%",
    f"{roe_mom:+.2f} pp MoM",
)

st.markdown("")

# --- ANALYTICAL TABS ---
tab_cycle, tab_resilience, tab_quality, tab_data = st.tabs([
    "Credit Cycle & Lending Momentum",
    "Capital & Liquidity Resilience",
    "Asset Quality & Mortgage Exposure",
    "Executive Ledger & Export",
])

CHART_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(19,23,34,0.65)",
    hovermode="x unified",
    margin=dict(l=20, r=20, t=45, b=20),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)

# TAB 1: CREDIT CYCLE & LENDING MOMENTUM
with tab_cycle:
    c_left, c_right = st.columns([3, 2])

    with c_left:
        fig_growth = go.Figure()
        fig_growth.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["credit_growth_yoy_pct"],
                name="Total Credit Growth (YoY %)",
                mode="lines+markers",
                line=dict(color="#38bdf8", width=3),
            )
        )
        fig_growth.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["credit_growth_3m_ann_pct"],
                name="3M Annualized Momentum (%)",
                mode="lines+markers",
                line=dict(color="#f59e0b", width=2.5, dash="dot"),
            )
        )
        fig_growth.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["mortgage_growth_yoy_pct"],
                name="Household Mortgage Growth (YoY %)",
                mode="lines+markers",
                line=dict(color="#a78bfa", width=2),
            )
        )
        fig_growth.add_hline(y=0, line_dash="dash", line_color="#64748b", opacity=0.6)
        fig_growth.update_layout(
            **CHART_LAYOUT,
            title="Lending Impulse: YoY vs. 3M Annualized Growth (%)",
            yaxis_title="Growth Rate (%)",
        )
        st.plotly_chart(fig_growth, use_container_width=True)

    with c_right:
        fig_bal = make_subplots(specs=[[{"secondary_y": True}]])
        fig_bal.add_trace(
            go.Bar(
                x=df["reporting_month"],
                y=df["total_deposits_pln_bn"],
                name="Total Deposits (PLN bn)",
                marker_color="rgba(56, 189, 248, 0.35)",
            ),
            secondary_y=False,
        )
        fig_bal.add_trace(
            go.Bar(
                x=df["reporting_month"],
                y=df["total_loans_pln_bn"],
                name="Total Loans (PLN bn)",
                marker_color="rgba(129, 140, 248, 0.85)",
            ),
            secondary_y=False,
        )
        fig_bal.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["loan_to_deposit_pct"],
                name="Loan-to-Deposit (%)",
                mode="lines+markers",
                line=dict(color="#34d399", width=3),
            ),
            secondary_y=True,
        )
        fig_bal.update_layout(
            **CHART_LAYOUT,
            barmode="group",
            title="Balance Sheet Funding & Loan-to-Deposit Ratio",
        )
        fig_bal.update_yaxes(title_text="Volume (PLN bn)", secondary_y=False)
        fig_bal.update_yaxes(title_text="LtD Ratio (%)", secondary_y=True)
        st.plotly_chart(fig_bal, use_container_width=True)

# TAB 2: CAPITAL & LIQUIDITY RESILIENCE
with tab_resilience:
    r_left, r_right = st.columns(2)

    with r_left:
        fig_liq = go.Figure()
        fig_liq.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["lcr_pct"],
                name="LCR (%)",
                mode="lines+markers",
                line=dict(color="#34d399", width=3),
            )
        )
        fig_liq.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["nsfr_pct"],
                name="NSFR (%)",
                mode="lines+markers",
                line=dict(color="#38bdf8", width=3),
            )
        )
        fig_liq.add_hline(
            y=100.0,
            line_dash="dash",
            line_color="#ef4444",
            annotation_text="Basel III / KNF Minimum (100%)",
            annotation_position="bottom right",
        )
        fig_liq.update_layout(
            **CHART_LAYOUT,
            title="Liquidity Buffers: LCR & NSFR vs. Supervisory Floor (%)",
            yaxis_title="Ratio (%)",
        )
        st.plotly_chart(fig_liq, use_container_width=True)

    with r_right:
        fig_cap = make_subplots(specs=[[{"secondary_y": True}]])
        fig_cap.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["tcr_pct"],
                name="Total Capital Ratio - TCR (%)",
                mode="lines+markers",
                line=dict(color="#60a5fa", width=3),
            ),
            secondary_y=False,
        )
        fig_cap.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["roe_pct"],
                name="Return on Equity - ROE (%)",
                mode="lines+markers",
                line=dict(color="#fbbf24", width=3),
            ),
            secondary_y=True,
        )
        fig_cap.update_layout(
            **CHART_LAYOUT,
            title="Solvency Buffer (TCR) & Capital Generation (ROE)",
        )
        fig_cap.update_yaxes(title_text="TCR (%)", secondary_y=False)
        fig_cap.update_yaxes(title_text="ROE (%)", secondary_y=True)
        st.plotly_chart(fig_cap, use_container_width=True)

# TAB 3: ASSET QUALITY & MORTGAGE EXPOSURE
with tab_quality:
    q_left, q_right = st.columns(2)

    with q_left:
        fig_npl = go.Figure()
        fig_npl.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["npl_ratio_pct"],
                name="Sector NPL Ratio (%)",
                mode="lines+markers",
                fill="tozeroy",
                fillcolor="rgba(248, 113, 113, 0.15)",
                line=dict(color="#f87171", width=3),
            )
        )
        fig_npl.update_layout(
            **CHART_LAYOUT,
            title="Non-Performing Loan (NPL) Trajectory (%)",
            yaxis_title="NPL Ratio (%)",
        )
        st.plotly_chart(fig_npl, use_container_width=True)

    with q_right:
        fig_mort = make_subplots(specs=[[{"secondary_y": True}]])
        fig_mort.add_trace(
            go.Bar(
                x=df["reporting_month"],
                y=df["household_mortgages_pln_bn"],
                name="Household Mortgages (PLN bn)",
                marker_color="rgba(167, 139, 250, 0.65)",
            ),
            secondary_y=False,
        )
        fig_mort.add_trace(
            go.Scatter(
                x=df["reporting_month"],
                y=df["household_mortgage_share_pct"],
                name="Mortgage Share of Total Loans (%)",
                mode="lines+markers",
                line=dict(color="#f472b6", width=3),
            ),
            secondary_y=True,
        )
        fig_mort.update_layout(
            **CHART_LAYOUT,
            title="Household Mortgage Concentration & Portfolio Stock",
        )
        fig_mort.update_yaxes(title_text="Mortgages (PLN bn)", secondary_y=False)
        fig_mort.update_yaxes(title_text="Share of Total Loans (%)", secondary_y=True)
        st.plotly_chart(fig_mort, use_container_width=True)

# TAB 4: EXECUTIVE LEDGER & EXPORT
with tab_data:
    display_df = df.sort_values("reporting_month", ascending=False).copy()
    display_df["Reporting Month"] = display_df["reporting_month"].dt.strftime("%Y-%m-%d")
    display_df["Cycle Regime"] = display_df["credit_cycle_phase"].apply(format_phase_label)

    ledger = display_df[[
        "Reporting Month",
        "Cycle Regime",
        "total_loans_pln_bn",
        "total_deposits_pln_bn",
        "loan_to_deposit_pct",
        "household_mortgage_share_pct",
        "credit_growth_yoy_pct",
        "credit_growth_3m_ann_pct",
        "credit_momentum_spread_pp",
        "npl_ratio_pct",
        "npl_yoy_change_pp",
        "tcr_pct",
        "lcr_pct",
        "nsfr_pct",
        "roe_pct",
    ]].rename(
        columns={
            "total_loans_pln_bn": "Loans (PLN bn)",
            "total_deposits_pln_bn": "Deposits (PLN bn)",
            "loan_to_deposit_pct": "LtD (%)",
            "household_mortgage_share_pct": "Mortgage Share (%)",
            "credit_growth_yoy_pct": "Credit YoY (%)",
            "credit_growth_3m_ann_pct": "Credit 3M Ann. (%)",
            "credit_momentum_spread_pp": "Momentum Spread (pp)",
            "npl_ratio_pct": "NPL (%)",
            "npl_yoy_change_pp": "NPL YoY (pp)",
            "tcr_pct": "TCR (%)",
            "lcr_pct": "LCR (%)",
            "nsfr_pct": "NSFR (%)",
            "roe_pct": "ROE (%)",
        }
    )

    csv_bytes = ledger.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Executive Supervisory Table (CSV)",
        data=csv_bytes,
        file_name="poland_banking_sector_monitor.csv",
        mime="text/csv",
    )

    st.dataframe(
        ledger.style.format(
            {
                "Loans (PLN bn)": "{:,.2f}",
                "Deposits (PLN bn)": "{:,.2f}",
                "LtD (%)": "{:.2f}%",
                "Mortgage Share (%)": "{:.2f}%",
                "Credit YoY (%)": "{:+.2f}%",
                "Credit 3M Ann. (%)": "{:+.2f}%",
                "Momentum Spread (pp)": "{:+.2f}",
                "NPL (%)": "{:.2f}%",
                "NPL YoY (pp)": "{:+.2f}",
                "TCR (%)": "{:.2f}%",
                "LCR (%)": "{:.1f}%",
                "NSFR (%)": "{:.1f}%",
                "ROE (%)": "{:.2f}%",
            },
            na_rep="—",
        ),
        use_container_width=True,
        hide_index=True,
    )
