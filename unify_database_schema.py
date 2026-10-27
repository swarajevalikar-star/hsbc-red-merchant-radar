# unify_database_schema.py
"""
Day 13: Central SQLite Database Schema Unification & Cross-Portfolio Storage.

PURPOSE:
--------
1. Creates and populates 'overseas_travel_metrics' (40 cross-border merchants).
2. Creates and populates 'portfolio_governance_audit' (97 unified evaluations).
3. Establishes relational views for reporting and dashboard queries:
   - 'v_top_discovery_candidates' (Uncontested brands ready for sourcing)
   - 'v_defensive_retention_priorities' (Poached brands needing counter-offers)
   - 'v_incumbent_renewal_audit' (Existing Red partners for contract review)
"""

import os
import sqlite3
import pandas as pd

DB_PATH = "data/merchants.db"
TRAVEL_CSV = "data/overseas_travel_roster.csv"
GOVERNANCE_CSV = "data/portfolio_governance_audit.csv"


def init_unified_tables(conn: sqlite3.Connection):
    """Creates dedicated tables and views for travel metrics and governance audits."""
    cursor = conn.cursor()

    # 1. Overseas Travel Metrics Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS overseas_travel_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        merchant_name TEXT NOT NULL,
        merchant_name_local TEXT,
        country_code TEXT NOT NULL,
        country_name TEXT NOT NULL,
        category TEXT NOT NULL,
        ubiquity_tier_score REAL NOT NULL,
        hk_search_baseline REAL NOT NULL,
        s_affinity_score REAL NOT NULL,
        s_momentum_score REAL DEFAULT 50.0,
        s_balanced_score REAL DEFAULT 70.0,
        aov_band_hkd TEXT NOT NULL,
        strategic_importance TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(merchant_name, country_code)
    );
    """)

    # 2. Portfolio Governance Audit Table (97 rows)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS portfolio_governance_audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_name TEXT NOT NULL UNIQUE,
        entity_zh TEXT,
        macro_category TEXT NOT NULL,
        subtype TEXT,
        is_cross_border INTEGER DEFAULT 0,
        s_balanced REAL NOT NULL,
        m_cannibalization REAL NOT NULL,
        b_defensive REAL NOT NULL,
        b_cross_border REAL NOT NULL,
        s_final_priority REAL NOT NULL,
        governance_action TEXT NOT NULL,
        conflict_card TEXT,
        conflict_reason TEXT,
        is_competitor_poached INTEGER NOT NULL,
        poaching_cards TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 3. Create Analytical Views
    cursor.execute("DROP VIEW IF EXISTS v_top_discovery_candidates;")
    cursor.execute("""
    CREATE VIEW v_top_discovery_candidates AS
    SELECT 
        entity_name,
        macro_category,
        subtype,
        is_cross_border,
        s_balanced,
        b_cross_border,
        s_final_priority
    FROM portfolio_governance_audit
    WHERE governance_action = 'RECOMMENDED_NEW_PARTNER'
    ORDER BY s_final_priority DESC;
    """)

    cursor.execute("DROP VIEW IF EXISTS v_defensive_retention_priorities;")
    cursor.execute("""
    CREATE VIEW v_defensive_retention_priorities AS
    SELECT 
        entity_name,
        macro_category,
        s_balanced,
        b_defensive,
        s_final_priority,
        poaching_cards
    FROM portfolio_governance_audit
    WHERE governance_action = 'URGENT_DEFENSIVE_COUNTER'
    ORDER BY s_final_priority DESC;
    """)

    cursor.execute("DROP VIEW IF EXISTS v_incumbent_renewal_audit;")
    cursor.execute("""
    CREATE VIEW v_incumbent_renewal_audit AS
    SELECT 
        entity_name,
        macro_category,
        s_balanced,
        m_cannibalization,
        s_final_priority,
        conflict_card,
        conflict_reason
    FROM portfolio_governance_audit
    WHERE governance_action = 'ROUTE_TO_RENEWAL_AUDIT'
    ORDER BY s_final_priority DESC;
    """)

    conn.commit()


def sync_overseas_travel(conn: sqlite3.Connection) -> int:
    """Loads and upserts data/overseas_travel_roster.csv."""
    if not os.path.exists(TRAVEL_CSV):
        print(f"[!] Warning: Missing '{TRAVEL_CSV}'. Skipping travel sync.")
        return 0

    df = pd.read_csv(TRAVEL_CSV)
    cursor = conn.cursor()
    inserted = 0

    for _, row in df.iterrows():
        cursor.execute("""
        INSERT INTO overseas_travel_metrics (
            merchant_name, merchant_name_local, country_code, country_name,
            category, ubiquity_tier_score, hk_search_baseline, s_affinity_score,
            s_momentum_score, s_balanced_score, aov_band_hkd, strategic_importance
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(merchant_name, country_code) DO UPDATE SET
            ubiquity_tier_score = excluded.ubiquity_tier_score,
            hk_search_baseline = excluded.hk_search_baseline,
            s_affinity_score = excluded.s_affinity_score,
            s_momentum_score = excluded.s_momentum_score,
            s_balanced_score = excluded.s_balanced_score,
            aov_band_hkd = excluded.aov_band_hkd,
            strategic_importance = excluded.strategic_importance;
        """, (
            str(row["merchant_name"]),
            str(row.get("merchant_name_local", "")),
            str(row["country_code"]),
            str(row["country_name"]),
            str(row["category"]),
            float(row["ubiquity_tier_score"]),
            float(row["hk_search_baseline"]),
            float(row["s_affinity_score"]),
            float(row.get("s_momentum_score", 50.0)),
            float(row.get("s_balanced_score", 70.0)),
            str(row["aov_band_hkd"]),
            str(row.get("strategic_importance", ""))
        ))
        inserted += 1

    conn.commit()
    return inserted


def sync_governance_audit(conn: sqlite3.Connection) -> int:
    """Loads and upserts data/portfolio_governance_audit.csv."""
    if not os.path.exists(GOVERNANCE_CSV):
        print(f"[!] Warning: Missing '{GOVERNANCE_CSV}'. Skipping governance sync.")
        return 0

    df = pd.read_csv(GOVERNANCE_CSV)
    cursor = conn.cursor()
    inserted = 0

    for _, row in df.iterrows():
        cursor.execute("""
        INSERT INTO portfolio_governance_audit (
            entity_name, entity_zh, macro_category, subtype, is_cross_border,
            s_balanced, m_cannibalization, b_defensive, b_cross_border,
            s_final_priority, governance_action, conflict_card, conflict_reason,
            is_competitor_poached, poaching_cards
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(entity_name) DO UPDATE SET
            macro_category = excluded.macro_category,
            subtype = excluded.subtype,
            is_cross_border = excluded.is_cross_border,
            s_balanced = excluded.s_balanced,
            m_cannibalization = excluded.m_cannibalization,
            b_defensive = excluded.b_defensive,
            b_cross_border = excluded.b_cross_border,
            s_final_priority = excluded.s_final_priority,
            governance_action = excluded.governance_action,
            conflict_card = excluded.conflict_card,
            conflict_reason = excluded.conflict_reason,
            is_competitor_poached = excluded.is_competitor_poached,
            poaching_cards = excluded.poaching_cards,
            updated_at = CURRENT_TIMESTAMP;
        """, (
            str(row["entity_name"]),
            str(row.get("entity_zh", "")),
            str(row["macro_category"]),
            str(row.get("subtype", "")),
            int(row.get("is_cross_border", 0)),
            float(row["s_balanced"]),
            float(row["m_cannibalization"]),
            float(row["b_defensive"]),
            float(row["b_cross_border"]),
            float(row["s_final_priority"]),
            str(row["governance_action"]),
            str(row.get("conflict_card", "None")),
            str(row.get("conflict_reason", "")),
            int(row["is_competitor_poached"]),
            str(row.get("poaching_cards", ""))
        ))
        inserted += 1

    conn.commit()
    return inserted


def verify_database_state(conn: sqlite3.Connection):
    """Prints verification summary across tables and analytical views."""
    cursor = conn.cursor()

    print("\n--- DATABASE TABLE COUNTS ---")
    tables = [
        "competitor_promotions",
        "domestic_pulse_metrics",
        "seasonal_events",
        "overseas_travel_metrics",
        "portfolio_governance_audit"
    ]
    for tbl in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {tbl}")
            count = cursor.fetchone()[0]
            print(f"• {tbl:<28}: {count:>3} rows")
        except sqlite3.OperationalError:
            print(f"• {tbl:<28}: [Table not found]")

    print("\n--- VIEW: TOP 5 UNCONTESTED DISCOVERY TARGETS (v_top_discovery_candidates) ---")
    df_discovery = pd.read_sql_query(
        "SELECT entity_name, macro_category, s_balanced, s_final_priority FROM v_top_discovery_candidates LIMIT 5;",
        conn
    )
    print(df_discovery.to_string(index=False))

    print("\n--- VIEW: DEFENSIVE COUNTER PRIORITIES (v_defensive_retention_priorities) ---")
    df_defense = pd.read_sql_query(
        "SELECT entity_name, macro_category, s_final_priority, poaching_cards FROM v_defensive_retention_priorities LIMIT 5;",
        conn
    )
    print(df_defense.to_string(index=False))

    print("\n--- VIEW: ACTIVE RED INCUMBENTS (v_incumbent_renewal_audit) ---")
    df_incumbents = pd.read_sql_query(
        "SELECT entity_name, macro_category, s_final_priority, conflict_reason FROM v_incumbent_renewal_audit LIMIT 5;",
        conn
    )
    print(df_incumbents.to_string(index=False))


def main():
    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - DAY 13: UNIFIED SQLITE STORAGE & SCHEMA VIEWS")
    print("=" * 80)

    conn = sqlite3.connect(DB_PATH)
    try:
        init_unified_tables(conn)
        travel_count = sync_overseas_travel(conn)
        print(f"[+] Synced {travel_count} records into 'overseas_travel_metrics'.")

        gov_count = sync_governance_audit(conn)
        print(f"[+] Synced {gov_count} records into 'portfolio_governance_audit'.")

        verify_database_state(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()