# app.py
"""
HSBC Red Merchant Radar - Day 16: Executive Decision Console.

Interactive Streamlit cockpit providing portfolio managers and executive
committees with end-to-end partner prioritization, competitive defense maps,
outbound travel corridor intelligence, and dynamic liability forecasting.
"""

import sqlite3
import pandas as pd
import streamlit as st

DB_PATH = "data/merchants.db"

st.set_page_config(
    page_title="HSBC Red Merchant Radar | Decision Console",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -----------------------------------------------------------------------------
# DATABASE QUERY HELPERS
# -----------------------------------------------------------------------------
@st.cache_data(ttl=60)
def load_master_data():
    conn = sqlite3.connect(DB_PATH)
    try:
        query_rankings = "SELECT * FROM master_partnership_rankings ORDER BY overall_rank ASC;"
        df_rankings = pd.read_sql_query(query_rankings, conn)

        query_travel = "SELECT * FROM overseas_travel_metrics ORDER BY s_balanced_score DESC;"
        df_travel = pd.read_sql_query(query_travel, conn)

        query_liability = "SELECT * FROM partnership_liability_projections ORDER BY overall_rank ASC;"
        df_liability = pd.read_sql_query(query_liability, conn)
    finally:
        conn.close()

    return df_rankings, df_travel, df_liability


df_rankings, df_travel, df_liability = load_master_data()

# -----------------------------------------------------------------------------
# SIDEBAR CONTROLS
# -----------------------------------------------------------------------------
st.sidebar.image("https://upload.wikimedia.org/wikipedia/commons/a/aa/HSBC_logo_%282018%29.svg", width=180)
st.sidebar.markdown("### **Merchant Radar Controls**")
st.sidebar.markdown("Governance Engine: **v4.2 (Active)**")

tier_filter = st.sidebar.multiselect(
    "Filter by Portfolio Tier:",
    options=df_rankings["portfolio_tier"].unique().tolist(),
    default=[
        "TIER_1_TOP_PRIORITY_DISCOVERY",
        "TIER_2_DEFENSIVE_COUNTER",
        "TIER_3_RENEWAL_AUDIT"
    ]
)

category_filter = st.sidebar.multiselect(
    "Filter by Macro Category:",
    options=df_rankings["macro_category"].unique().tolist(),
    default=df_rankings["macro_category"].unique().tolist()
)

cb_toggle = st.sidebar.radio(
    "Corridor Scope:",
    ["All Portfolios (97)", "Domestic HK Only", "Cross-Border Travel Only"]
)

# Apply Sidebar Filters
filtered_df = df_rankings[
    (df_rankings["portfolio_tier"].isin(tier_filter)) &
    (df_rankings["macro_category"].isin(category_filter))
]

if cb_toggle == "Domestic HK Only":
    filtered_df = filtered_df[filtered_df["is_cross_border"] == 0]
elif cb_toggle == "Cross-Border Travel Only":
    filtered_df = filtered_df[filtered_df["is_cross_border"] == 1]

# -----------------------------------------------------------------------------
# MAIN HEADER & KPI RIBBON
# -----------------------------------------------------------------------------
st.title("💳 HSBC Red Card: Merchant Partnership Radar")
st.markdown(
    "**Strategic Intelligence, Rival Counter-Poaching & Liability Optimization Engine**"
)

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
total_candidates = len(df_rankings)
top_discovery = len(df_rankings[df_rankings["portfolio_tier"] == "TIER_1_TOP_PRIORITY_DISCOVERY"])
defensive_alerts = len(df_rankings[df_rankings["portfolio_tier"] == "TIER_2_DEFENSIVE_COUNTER"])
incumbent_audits = len(df_rankings[df_rankings["portfolio_tier"] == "TIER_3_RENEWAL_AUDIT"])
protected_blocks = len(df_rankings[df_rankings["portfolio_tier"] == "TIER_4_PROTECTED_BLOCK"])

kpi1.metric("Audited Portfolio", f"{total_candidates} Brands", help="Unified cross-pillar candidates")
kpi2.metric("Top Whitespace", f"{top_discovery} Anchors", "+8% RC Candidates", delta_color="normal")
kpi3.metric("Defensive Alerts", f"{defensive_alerts} Threats", "BOC / Hang Seng", delta_color="inverse")
kpi4.metric("Renewal Reviews", f"{incumbent_audits} Incumbents", "Contract Audits")
kpi5.metric("Protected Blocks", f"{protected_blocks} Excluded", "HSBC easy Protected")

st.divider()

# -----------------------------------------------------------------------------
# EXECUTIVE TABS
# -----------------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 Master Priority Rankings",
    "✈️ Outbound Travel Corridors",
    "🛡️ Competitive Defense Radar",
    "💰 Liability & Breakage Simulator"
])

# -----------------------------------------------------------------------------
# TAB 1: MASTER PRIORITY RANKINGS
# -----------------------------------------------------------------------------
with tab1:
    st.subheader("Executive Allocation Matrix")
    st.caption("Prioritized partnership roster ranked by balanced affinity, search momentum, and intra-portfolio governance.")

    display_cols = [
        "overall_rank", "entity_name", "macro_category", "subtype",
        "s_balanced", "m_cannibalization", "b_defensive", "b_cross_border",
        "s_final_priority", "portfolio_tier", "governance_action"
    ]
    st.dataframe(
        filtered_df[display_cols].style.format({
            "s_balanced": "{:.2f}",
            "m_cannibalization": "{:.2f}",
            "b_defensive": "+{:.1f}",
            "b_cross_border": "+{:.1f}",
            "s_final_priority": "{:.2f}"
        }),
        use_container_width=True,
        height=450
    )

    st.markdown("##### Strategic Action Summary")
    c1, c2 = st.columns(2)
    with c1:
        st.info(
            "**Tier 1 Discovery Strategy**: Accelerate contract sourcing with top uncontested merchants "
            "(Big C, Don Quijote, Haidilao, Matsumoto Kiyoshi). Cross-border merchants self-fund through 1.95% FX fees."
        )
    with c2:
        st.warning(
            "**Tier 2 Retention Strategy**: Match BOC Chill Card and Hang Seng MMPOWER offers on Uniqlo, Broadway, and LOG-ON "
            "to prevent active cardholder attrition in everyday lifestyle spending."
        )

# -----------------------------------------------------------------------------
# TAB 2: OUTBOUND TRAVEL CORRIDORS
# -----------------------------------------------------------------------------
with tab2:
    st.subheader("Cross-Border Travel Intelligence (Japan, Korea, Taiwan, Thailand)")
    st.caption("Travel merchants capturing outbound Hong Kong consumer spend and foreign transaction margin.")

    corridor_select = st.selectbox(
        "Select Travel Destination:",
        ["All Corridors", "Japan", "South Korea", "Taiwan", "Thailand"]
    )

    travel_view = df_travel if corridor_select == "All Corridors" else df_travel[df_travel["country_name"] == corridor_select]

    col_t1, col_t2 = st.columns([2, 1])
    with col_t1:
        t_cols = [
            "merchant_name", "country_name", "category",
            "ubiquity_tier_score", "hk_search_baseline",
            "s_affinity_score", "s_momentum_score", "s_balanced_score",
            "aov_band_hkd"
        ]
        st.dataframe(
            travel_view[t_cols].style.format({
                "ubiquity_tier_score": "{:.0f}",
                "hk_search_baseline": "{:.1f}",
                "s_affinity_score": "{:.2f}",
                "s_momentum_score": "{:.2f}",
                "s_balanced_score": "{:.2f}"
            }),
            use_container_width=True,
            height=380
        )
    with col_t2:
        st.markdown("##### Corridor Margin Profile")
        st.write("• **Interchange**: ~1.80%")
        st.write("• **FX Mark-up**: 1.95%")
        st.write("• **Total Fee Recovery**: **3.75%**")
        st.write("• **Net Effective Rebate**: **3.05%**")
        st.success(
            "Cross-border transactions reduce the bank's net subsidy by 44% compared to domestic dining."
        )

# -----------------------------------------------------------------------------
# TAB 3: COMPETITIVE DEFENSE RADAR
# -----------------------------------------------------------------------------
with tab3:
    st.subheader("Rival Poaching Defense Dashboard")
    st.caption("Active competitor campaigns targeting key HSBC Red retail categories (BOC Chill Card & Hang Seng MMPOWER).")

    df_poached = df_rankings[df_rankings["is_competitor_poached"] == 1]
    
    st.dataframe(
        df_poached[[
            "overall_rank", "entity_name", "macro_category",
            "s_balanced", "s_final_priority", "poaching_cards", "governance_action"
        ]],
        use_container_width=True
    )

    st.markdown("#### Defensive Counter Strategy")
    st.write(
        "Competitors are heavily targeting **Uniqlo** (Chill 10%, MMPOWER 5%) and **Broadway** (Chill 10%). "
        "Awarding a **+5.00 Defensive Bounty** prioritizes these anchors for temporary targeted 8% rebate surges, "
        "preserving card top-of-wallet status during weekend retail cycles."
    )

# -----------------------------------------------------------------------------
# TAB 4: FINANCIAL LIABILITY & BREAKAGE SIMULATOR
# -----------------------------------------------------------------------------
with tab4:
    st.subheader("Dynamic RewardCash Liability & Breakage Simulator")
    st.caption("Adjust portfolio parameters to model monthly budget exposure, breakage, and fee recovery.")

    sim_col1, sim_col2, sim_col3 = st.columns(3)
    with sim_col1:
        sim_tranche = st.slider("Active Cardholder Tranche Size:", 5000, 50000, 10000, step=2500)
    with sim_col2:
        sim_breakage = st.slider("RewardCash Breakage Rate (%):", 5.0, 25.0, 15.0, step=1.0) / 100.0
    with sim_col3:
        sim_cap = st.slider("Monthly Eligible Spend Cap (HK$):", 800, 2000, 1250, step=50)

    # Dynamic calculation
    monthly_vol = sim_tranche * sim_cap
    gross_rebate = monthly_vol * 0.08
    net_redeemed = gross_rebate * (1.0 - sim_breakage)
    
    domestic_recovery = monthly_vol * 0.0135
    cb_recovery = monthly_vol * 0.0375
    
    net_dom_cost = net_redeemed - domestic_recovery
    net_cb_cost = net_redeemed - cb_recovery

    st.markdown("---")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Campaign Spend Volume", f"HK${monthly_vol:,.0f}")
    m2.metric("Gross 8% Rebate Liability", f"HK${gross_rebate:,.0f}")
    m3.metric("Breakage-Adjusted Liability", f"HK${net_redeemed:,.0f}", f"-{sim_breakage*100:.0f}% Expired")
    m4.metric("Cross-Border Net Cost", f"HK${net_cb_cost:,.0f}", f"{(net_cb_cost/monthly_vol)*100:.2f}% Eff. Rate")

    st.markdown("##### Baseline Liability Model Projections (Top 20 Prioritized Roster)")
    st.dataframe(
        df_liability[[
            "overall_rank", "entity_name", "macro_category", "portfolio_tier",
            "monthly_spend_volume_hkd", "net_redeemed_liability_hkd",
            "bank_fee_recovery_hkd", "net_cost_per_card_hkd", "commercial_margin_classification"
        ]].style.format({
            "monthly_spend_volume_hkd": "HK${:,.0f}",
            "net_redeemed_liability_hkd": "HK${:,.0f}",
            "bank_fee_recovery_hkd": "HK${:,.0f}",
            "net_cost_per_card_hkd": "HK${:.2f}"
        }),
        use_container_width=True
    )