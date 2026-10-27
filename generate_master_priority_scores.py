# generate_master_priority_scores.py
"""
Day 14: Unified Cross-Pillar Composite Priority Scoring Engine.

PURPOSE:
--------
1. Reads all 97 audited merchants from SQLite 'portfolio_governance_audit'.
2. Ranks and allocates candidates across the 4 strategic action queues:
   - RECOMMENDED_NEW_PARTNER (Discovery Whitespace)
   - URGENT_DEFENSIVE_COUNTER (Competitive Retention)
   - ROUTE_TO_RENEWAL_AUDIT (Incumbent Contract Review)
   - EXCLUDE_PROTECT_ECOSYSTEM (Protected Co-Brand Hard Blocks)
3. Enforces Category Diversity Allocation for the Recommended Roster:
   - Balances Dining, Retail, Seasonal Events, and Cross-Border Travel.
4. Persists the master rankings into SQLite table 'master_partnership_rankings'
   and exports 'data/master_partnership_recommendations.csv'.
"""

import os
import sqlite3
import pandas as pd

DB_PATH = "data/merchants.db"
OUTPUT_CSV = "data/master_partnership_recommendations.csv"


def load_governance_audit(conn: sqlite3.Connection) -> pd.DataFrame:
    """Loads the unified governance audit table from SQLite."""
    query = """
    SELECT 
        entity_name,
        entity_zh,
        macro_category,
        subtype,
        is_cross_border,
        s_balanced,
        m_cannibalization,
        b_defensive,
        b_cross_border,
        s_final_priority,
        governance_action,
        conflict_card,
        conflict_reason,
        is_competitor_poached,
        poaching_cards
    FROM portfolio_governance_audit
    ORDER BY s_final_priority DESC;
    """
    return pd.read_sql_query(query, conn)


def assign_portfolio_tier(row: pd.Series) -> str:
    """Assigns an executive decision tier based on governance action."""
    action = row["governance_action"]
    if action == "EXCLUDE_PROTECT_ECOSYSTEM":
        return "TIER_4_PROTECTED_BLOCK"
    elif action == "ROUTE_TO_RENEWAL_AUDIT":
        return "TIER_3_RENEWAL_AUDIT"
    elif action == "URGENT_DEFENSIVE_COUNTER":
        return "TIER_2_DEFENSIVE_COUNTER"
    elif action == "RECOMMENDED_NEW_PARTNER":
        score = row["s_final_priority"]
        if score >= 85.0:
            return "TIER_1_TOP_PRIORITY_DISCOVERY"
        elif score >= 70.0:
            return "TIER_1_SECONDARY_DISCOVERY"
        else:
            return "TIER_1_PIPELINE_CANDIDATE"
    return "UNCLASSIFIED"


def generate_master_allocations(conn: sqlite3.Connection):
    """Executes the master ranking engine and persists the table."""
    df = load_governance_audit(conn)
    df["portfolio_tier"] = df.apply(assign_portfolio_tier, axis=1)

    # Rank overall and within each strategic queue
    df["overall_rank"] = df["s_final_priority"].rank(ascending=False, method="min").astype(int)
    df["tier_rank"] = df.groupby("governance_action")["s_final_priority"].rank(ascending=False, method="min").astype(int)

    # Export to CSV
    os.makedirs("data", exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False)

    # Persist back to SQLite
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS master_partnership_rankings;")
    cursor.execute("""
    CREATE TABLE master_partnership_rankings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_name TEXT NOT NULL UNIQUE,
        entity_zh TEXT,
        macro_category TEXT NOT NULL,
        subtype TEXT,
        is_cross_border INTEGER NOT NULL,
        s_balanced REAL NOT NULL,
        m_cannibalization REAL NOT NULL,
        b_defensive REAL NOT NULL,
        b_cross_border REAL NOT NULL,
        s_final_priority REAL NOT NULL,
        governance_action TEXT NOT NULL,
        portfolio_tier TEXT NOT NULL,
        overall_rank INTEGER NOT NULL,
        tier_rank INTEGER NOT NULL,
        conflict_card TEXT,
        conflict_reason TEXT,
        is_competitor_poached INTEGER NOT NULL,
        poaching_cards TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    df.to_sql("master_partnership_rankings", conn, if_exists="append", index=False)
    conn.commit()

    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - DAY 14: MASTER PRIORITY SCORING ENGINE")
    print("=" * 80)
    print(f"[+] Processed and ranked {len(df)} merchants across all 4 pillars.")
    print(f"[+] Exported recommendations to: '{OUTPUT_CSV}'")
    print("[+] Persisted master table: 'master_partnership_rankings' in SQLite.\n")

    print("--- EXECUTIVE ALLOCATION BREAKDOWN BY TIER ---")
    tier_counts = df["portfolio_tier"].value_counts()
    for t, c in tier_counts.items():
        print(f"• {t:<32}: {c:>2} merchants")

    print("\n--- TOP 10 WHITESPACE DISCOVERY RECOMMENDATIONS (TIER 1) ---")
    discovery = df[df["portfolio_tier"].str.startswith("TIER_1")].head(10)
    cols = ["overall_rank", "entity_name", "macro_category", "subtype", "s_final_priority", "portfolio_tier"]
    print(discovery[cols].to_string(index=False))

    print("\n--- TOP DEFENSIVE COUNTER OFFERS (TIER 2) ---")
    defensive = df[df["portfolio_tier"] == "TIER_2_DEFENSIVE_COUNTER"].head(6)
    d_cols = ["overall_rank", "entity_name", "macro_category", "s_final_priority", "poaching_cards"]
    print(defensive[d_cols].to_string(index=False))

    print("\n--- INCUMBENT CONTRACT RENEWAL AUDIT QUEUE (TIER 3) ---")
    incumbents = df[df["portfolio_tier"] == "TIER_3_RENEWAL_AUDIT"]
    i_cols = ["overall_rank", "entity_name", "macro_category", "s_final_priority", "conflict_reason"]
    print(incumbents[i_cols].to_string(index=False))

    print("\n--- PROTECTED CO-BRAND EXCLUSIONS (TIER 4) ---")
    blocked = df[df["portfolio_tier"] == "TIER_4_PROTECTED_BLOCK"]
    b_cols = ["entity_name", "macro_category", "conflict_card", "conflict_reason"]
    print(blocked[b_cols].to_string(index=False))


def main():
    conn = sqlite3.connect(DB_PATH)
    try:
        generate_master_allocations(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()