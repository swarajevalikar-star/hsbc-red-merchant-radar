# calculate_liability_model.py
"""
Day 15: Reward Cap & Liability Breakage Financial Modeling Engine.

PURPOSE:
--------
Calculates the commercial viability and financial liability of running 8%
RewardCash promotions across the top prioritized merchant tiers.
Incorporates:
- Monthly eligible spend cap: HK$1,250 / cardholder (Max HK$100 RC payout)
- Breakage rate: 15% (unredeemed/expired liability)
- Domestic merchant interchange recovery (~1.35%)
- Cross-border FX fee recovery (1.95%) + cross-border interchange (~1.80%) = 3.75%
- Net cost per 10,000 active transacting cardholders / month

Outputs:
- SQLite table: partnership_liability_projections
- CSV file: data/partnership_liability_projections.csv
"""

import os
import sqlite3
import pandas as pd

DB_PATH = "data/merchants.db"
OUTPUT_CSV = "data/partnership_liability_projections.csv"

# Financial Model Constants (HSBC Hong Kong Portfolio Benchmarks)
MONTHLY_SPEND_CAP_HKD = 1250.0   # Monthly cap for designated 8% RewardCash
REBATE_RATE = 0.08              # 8% RewardCash payout
BREAKAGE_RATE = 0.15            # 15% points breakage / non-redemption
DOMESTIC_INTERCHANGE_RATE = 0.0135  # 1.35% merchant interchange recovery
CROSS_BORDER_RECOVERY_RATE = 0.0375 # 1.95% FX fee + 1.80% interchange
ACTIVE_CARDHOLDER_TRANCHE = 10000   # Standard campaign tranche size (10,000 cards)


def load_priority_candidates(conn: sqlite3.Connection) -> pd.DataFrame:
    """Loads top discovery, defensive, and incumbent candidates from SQLite."""
    query = """
    SELECT 
        overall_rank,
        entity_name,
        macro_category,
        subtype,
        is_cross_border,
        s_final_priority,
        portfolio_tier,
        governance_action
    FROM master_partnership_rankings
    WHERE portfolio_tier IN (
        'TIER_1_TOP_PRIORITY_DISCOVERY',
        'TIER_2_DEFENSIVE_COUNTER',
        'TIER_3_RENEWAL_AUDIT'
    )
    ORDER BY overall_rank ASC;
    """
    return pd.read_sql_query(query, conn)


def calculate_liability_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Computes gross and net rebate liabilities, fee recoveries, and net program costs."""
    results = []

    for _, row in df.iterrows():
        is_cb = int(row["is_cross_border"])
        
        # 1. Volume & Gross Liability
        monthly_spend_volume = ACTIVE_CARDHOLDER_TRANCHE * MONTHLY_SPEND_CAP_HKD
        gross_rebate_liability = monthly_spend_volume * REBATE_RATE
        
        # 2. Breakage Adjustment (liability actually redeemed)
        net_redeemed_liability = gross_rebate_liability * (1.0 - BREAKAGE_RATE)
        
        # 3. Bank Revenue Offsets (Interchange + FX Fees)
        fee_rate = CROSS_BORDER_RECOVERY_RATE if is_cb else DOMESTIC_INTERCHANGE_RATE
        bank_fee_recovery = monthly_spend_volume * fee_rate
        
        # 4. Net Program Cost to HSBC
        net_program_cost = net_redeemed_liability - bank_fee_recovery
        net_cost_per_cardholder = net_program_cost / ACTIVE_CARDHOLDER_TRANCHE
        effective_net_rebate_pct = (net_program_cost / monthly_spend_volume) * 100.0

        results.append({
            "overall_rank": row["overall_rank"],
            "entity_name": row["entity_name"],
            "macro_category": row["macro_category"],
            "portfolio_tier": row["portfolio_tier"],
            "is_cross_border": is_cb,
            "monthly_spend_volume_hkd": round(monthly_spend_volume, 2),
            "gross_rebate_liability_hkd": round(gross_rebate_liability, 2),
            "net_redeemed_liability_hkd": round(net_redeemed_liability, 2),
            "bank_fee_recovery_hkd": round(bank_fee_recovery, 2),
            "net_program_cost_hkd": round(net_program_cost, 2),
            "net_cost_per_card_hkd": round(net_cost_per_cardholder, 2),
            "effective_net_cost_pct": round(effective_net_rebate_pct, 2),
            "commercial_margin_classification": "SELF_FUNDING_HIGH_MARGIN" if is_cb else "STRATEGIC_SUBSIDY"
        })

    return pd.DataFrame(results)


def main():
    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - DAY 15: REWARD CAP & LIABILITY MODELING")
    print("=" * 80)

    conn = sqlite3.connect(DB_PATH)
    try:
        df_candidates = load_priority_candidates(conn)
        print(f"[*] Loaded {len(df_candidates)} priority merchants across Tiers 1, 2, and 3.")

        df_liability = calculate_liability_metrics(df_candidates)

        # Export CSV
        os.makedirs("data", exist_ok=True)
        df_liability.to_csv(OUTPUT_CSV, index=False)
        print(f"[+] Exported projections to: '{OUTPUT_CSV}'")

        # Persist to SQLite
        cursor = conn.cursor()
        cursor.execute("DROP TABLE IF EXISTS partnership_liability_projections;")
        cursor.execute("""
        CREATE TABLE partnership_liability_projections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            overall_rank INTEGER NOT NULL,
            entity_name TEXT NOT NULL UNIQUE,
            macro_category TEXT NOT NULL,
            portfolio_tier TEXT NOT NULL,
            is_cross_border INTEGER NOT NULL,
            monthly_spend_volume_hkd REAL NOT NULL,
            gross_rebate_liability_hkd REAL NOT NULL,
            net_redeemed_liability_hkd REAL NOT NULL,
            bank_fee_recovery_hkd REAL NOT NULL,
            net_program_cost_hkd REAL NOT NULL,
            net_cost_per_card_hkd REAL NOT NULL,
            effective_net_cost_pct REAL NOT NULL,
            commercial_margin_classification TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        df_liability.to_sql("partnership_liability_projections", conn, if_exists="append", index=False)
        conn.commit()
        print("[+] Persisted SQLite table: 'partnership_liability_projections'.\n")

        print("--- FINANCIAL LIABILITY SUMMARY (PER 10,000 ACTIVE TRANSACTORS / MONTH) ---")
        display_cols = [
            "overall_rank", "entity_name", "portfolio_tier", "is_cross_border",
            "net_redeemed_liability_hkd", "bank_fee_recovery_hkd",
            "net_cost_per_card_hkd", "effective_net_cost_pct"
        ]
        print(df_liability[display_cols].to_string(index=False))

        print("\n--- COMMERCIAL MARGIN COMPARISON ---")
        margin_summary = df_liability.groupby("commercial_margin_classification").agg(
            merchant_count=("entity_name", "count"),
            avg_net_cost_per_card=("net_cost_per_card_hkd", "mean"),
            avg_effective_cost_pct=("effective_net_cost_pct", "mean")
        ).reset_index()
        print(margin_summary.to_string(index=False))

    finally:
        conn.close()


if __name__ == "__main__":
    main()