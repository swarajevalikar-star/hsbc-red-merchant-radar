# sync_competitors_to_db.py
"""
Pillar 1 ETL: Ingests competitor designated merchants from CSV,
applies entity normalization, and executes idempotent SQLite upserts.
"""

import os
import re
import pandas as pd
from db_manager import get_db_connection, DB_PATH

CSV_PATH = os.path.join("data", "competitor_designated_merchants.csv")


def normalize_merchant_name(name: str) -> str:
    """
    Standardizes raw scraped merchant names into canonical keys:
    - Strips leading/trailing punctuation and whitespace
    - Removes common Hong Kong entity noise suffixes ('HK', 'Hong Kong', 'Store', 'Online')
    - Converts to clean uppercase for consistent cross-table matching
    """
    if not name or not isinstance(name, str):
        return "UNKNOWN"

    cleaned = name.strip()

    # Remove trailing noise words frequently scraped from marketing titles
    noise_patterns = [
        r"\s+hong\s+kong\b",
        r"\s+hk\b",
        r"\s+store\b",
        r"\s+online\b",
        r"\s+app\b",
        r"\s+cinema\b",
        r"\s+cinemas\b"
    ]
    for pattern in noise_patterns:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

    # Standardize internal whitespace and uppercase
    cleaned = re.sub(r"\s+", " ", cleaned).strip().upper()
    return cleaned


def sync_csv_to_db(csv_path: str = CSV_PATH, db_path: str = DB_PATH) -> None:
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"[!] CSV not found at '{csv_path}'. Run scrape_competitors.py first!")

    df = pd.read_csv(csv_path)
    print(f"[*] Loaded {len(df)} records from '{csv_path}'")

    # Apply normalization
    df["normalized_merchant_name"] = df["merchant_name"].apply(normalize_merchant_name)

    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    upsert_sql = """
        INSERT INTO competitor_promotions (
            competitor_bank,
            competitor_card,
            merchant_name,
            merchant_name_zh,
            normalized_merchant_name,
            category,
            rebate_pct,
            monthly_cap_hkd,
            min_spend_hkd,
            promotional_period,
            conditions,
            updated_at
        ) VALUES (
            :competitor_bank,
            :competitor_card,
            :merchant_name,
            :merchant_name_zh,
            :normalized_merchant_name,
            :category,
            :rebate_pct,
            :monthly_cap_hkd,
            :min_spend_hkd,
            :promotional_period,
            :conditions,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT(competitor_card, normalized_merchant_name) DO UPDATE SET
            rebate_pct = excluded.rebate_pct,
            monthly_cap_hkd = excluded.monthly_cap_hkd,
            min_spend_hkd = excluded.min_spend_hkd,
            category = excluded.category,
            promotional_period = excluded.promotional_period,
            conditions = excluded.conditions,
            updated_at = CURRENT_TIMESTAMP;
    """

    records_synced = 0
    for _, row in df.iterrows():
        # Defensive value extraction with explicit type safety for Pyright / static checkers
        cap_val = row.get("monthly_cap_hkd")
        min_spend_val = row.get("min_spend_hkd")
        zh_name_val = row.get("merchant_name_zh")
        cond_val = row.get("conditions")

        params = {
            "competitor_bank": str(row.get("competitor_bank", "")),
            "competitor_card": str(row.get("competitor_card", "")),
            "merchant_name": str(row.get("merchant_name", "")),
            "merchant_name_zh": str(zh_name_val) if zh_name_val is not None and pd.notna(zh_name_val) else None,
            "normalized_merchant_name": row["normalized_merchant_name"],
            "category": str(row.get("category", "General")),
            "rebate_pct": float(row.get("rebate_pct", 0.0)),
            "monthly_cap_hkd": float(cap_val) if cap_val is not None and pd.notna(cap_val) else None,
            "min_spend_hkd": float(min_spend_val) if min_spend_val is not None and pd.notna(min_spend_val) else None,
            "promotional_period": str(row.get("promotional_period", "Ongoing")),
            "conditions": str(cond_val) if cond_val is not None and pd.notna(cond_val) else None,
        }
        cursor.execute(upsert_sql, params)
        records_synced += 1

    conn.commit()

    # Verification queries
    cursor.execute("SELECT COUNT(*) AS total FROM competitor_promotions;")
    total_in_db = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT competitor_card, COUNT(*) AS count 
        FROM competitor_promotions 
        GROUP BY competitor_card;
    """)
    card_breakdown = cursor.fetchall()

    conn.close()

    print("\n" + "=" * 65)
    print(f"[+] SYNC COMPLETE: {records_synced} processed. Database contains {total_in_db} records.")
    print("=" * 65)
    print("Record Breakdown by Card in SQLite:")
    for row in card_breakdown:
        print(f" - {row['competitor_card']}: {row['count']} merchants")


def inspect_db_overlap(db_path: str = DB_PATH) -> None:
    """
    Identifies high-value merchants shared across multiple competitor cards.
    This directly surfaces defensive priority targets!
    """
    conn = get_db_connection(db_path)
    query = """
        SELECT 
            normalized_merchant_name,
            COUNT(DISTINCT competitor_card) AS competitor_count,
            GROUP_CONCAT(competitor_card || ' (' || rebate_pct || '%)', ', ') AS offers
        FROM competitor_promotions
        GROUP BY normalized_merchant_name
        HAVING competitor_count > 1
        ORDER BY competitor_count DESC;
    """
    df_overlap = pd.read_sql_query(query, conn)
    conn.close()

    print("\n" + "=" * 65)
    print("CROSS-COMPETITOR OVERLAP ANALYSIS (DEFENSIVE GAP SIGNALS)")
    print("=" * 65)
    if not df_overlap.empty:
        print(df_overlap.to_string(index=False))
    else:
        print("[i] No multi-card overlapping brands found yet.")


if __name__ == "__main__":
    print("=" * 65)
    print("SYNCING COMPETITOR CSV TO SQLITE (DAY 4 - STEP 2)")
    print("=" * 65)
    sync_csv_to_db()
    inspect_db_overlap()