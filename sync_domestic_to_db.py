# sync_domestic_to_db.py
"""
Day 10: SQLite Consumer Pulse Store & Cross-Pillar Linker.

PURPOSE:
--------
1. Persists domestic Hong Kong demand metrics into 'merchants.db'.
2. Ingests both 'domestic_momentum_scored.csv' and 'seasonal_events_radar.csv'.
3. Cross-Pillar Linker:
   Cross-references each entity against the 'competitor_promotions' table to flag
   whether rivals (Hang Seng MMPOWER, BOC Chill, sim) are actively offering
   rebates on that brand ('is_competitor_poached').
   Matches across 'merchant_name', 'normalized_merchant_name', and 'merchant_name_zh'.
"""

import os
import re
import sqlite3
from typing import Set, Tuple
import pandas as pd


DB_PATH = "data/merchants.db"
MOMENTUM_CSV = "data/domestic_momentum_scored.csv"
EVENTS_CSV = "data/seasonal_events_radar.csv"


def init_domestic_tables(conn: sqlite3.Connection):
    """Creates tables for domestic pulse metrics and seasonal events."""
    cursor = conn.cursor()

    # 1. Domestic Pulse Metrics Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS domestic_pulse_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_name TEXT UNIQUE NOT NULL,
        entity_zh TEXT,
        macro_category TEXT NOT NULL,
        subtype TEXT NOT NULL,
        s_affinity_score REAL NOT NULL,
        s_momentum_score REAL NOT NULL,
        composite_priority_score REAL NOT NULL,
        is_competitor_poached INTEGER DEFAULT 0,
        poaching_cards TEXT DEFAULT '',
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. Seasonal Events Radar Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS seasonal_events (
        event_id TEXT PRIMARY KEY,
        event_name TEXT NOT NULL,
        event_name_zh TEXT,
        venue TEXT NOT NULL,
        district TEXT NOT NULL,
        target_start_date TEXT NOT NULL,
        duration_days INTEGER NOT NULL,
        time_to_event_days INTEGER NOT NULL,
        operational_route TEXT NOT NULL,
        feasibility_level TEXT NOT NULL,
        s_affinity_score REAL NOT NULL,
        spend_category TEXT,
        price_band_hkd TEXT,
        strategic_importance TEXT,
        action_recommendation TEXT,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.commit()


def normalize_tokens(text: str) -> Set[str]:
    """Extracts clean alphanumeric tokens for fuzzy cross-matching."""
    clean = re.sub(r"[^\w\s]", " ", text.lower())
    tokens = {t.strip() for t in clean.split() if len(t.strip()) > 2}
    return tokens


def check_competitor_poaching(conn: sqlite3.Connection, entity_name: str, entity_zh: str = "") -> Tuple[int, str]:
    """
    Cross-pillar matcher against competitor_promotions:
    Checks direct substrings, token overlap, normalized merchant name,
    and Traditional Chinese name overlap.
    """
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='competitor_promotions';")
    if not cursor.fetchone():
        return 0, ""

    # Fetch competitor offers using exact column schema
    cursor.execute("""
        SELECT DISTINCT competitor_card, merchant_name, normalized_merchant_name, merchant_name_zh 
        FROM competitor_promotions 
        WHERE merchant_name IS NOT NULL;
    """)
    offers = cursor.fetchall()

    matched_cards = set()
    entity_name_clean = entity_name.lower().strip()
    entity_tokens = normalize_tokens(entity_name)

    for card_name, comp_name, comp_norm, comp_zh in offers:
        targets_en = [str(comp_name or "").strip(), str(comp_norm or "").strip()]
        target_zh = str(comp_zh or "").strip()

        matched = False

        # 1. Check English names (substring + token intersection)
        for target in targets_en:
            if not target:
                continue
            target_lower = target.lower()
            if entity_name_clean in target_lower or target_lower in entity_name_clean:
                matched = True
                break

            target_tokens = normalize_tokens(target)
            if entity_tokens and target_tokens and (entity_tokens & target_tokens):
                matched = True
                break

        # 2. Check Traditional Chinese name overlap
        if not matched and entity_zh and len(entity_zh) >= 2 and target_zh and len(target_zh) >= 2:
            if entity_zh in target_zh or target_zh in entity_zh:
                matched = True

        if matched and card_name:
            matched_cards.add(str(card_name))

    if matched_cards:
        return 1, ", ".join(sorted(matched_cards))
    return 0, ""


def sync_domestic_momentum(conn: sqlite3.Connection):
    """Syncs data/domestic_momentum_scored.csv into domestic_pulse_metrics."""
    if not os.path.exists(MOMENTUM_CSV):
        print(f"[-] Missing {MOMENTUM_CSV}. Run Day 9 script first.")
        return

    df = pd.read_csv(MOMENTUM_CSV)
    cursor = conn.cursor()
    synced_count = 0
    poached_count = 0

    for _, row in df.iterrows():
        entity = str(row["entity_name"]).strip()
        zh = str(row.get("entity_zh", "")).strip() if pd.notna(row.get("entity_zh")) else ""
        macro = str(row["macro_category"]).strip()
        sub = str(row["subtype"]).strip()
        affinity = float(row["s_affinity_score"])
        momentum = float(row["s_momentum_score"])
        composite = float(row["composite_priority_score"])

        # Cross-Pillar Linker Check
        is_poached, poaching_cards = check_competitor_poaching(conn, entity, zh)
        if is_poached:
            poached_count += 1

        cursor.execute("""
        INSERT INTO domestic_pulse_metrics (
            entity_name, entity_zh, macro_category, subtype,
            s_affinity_score, s_momentum_score, composite_priority_score,
            is_competitor_poached, poaching_cards, last_updated
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(entity_name) DO UPDATE SET
            entity_zh = excluded.entity_zh,
            macro_category = excluded.macro_category,
            subtype = excluded.subtype,
            s_affinity_score = excluded.s_affinity_score,
            s_momentum_score = excluded.s_momentum_score,
            composite_priority_score = excluded.composite_priority_score,
            is_competitor_poached = excluded.is_competitor_poached,
            poaching_cards = excluded.poaching_cards,
            last_updated = CURRENT_TIMESTAMP;
        """, (entity, zh, macro, sub, affinity, momentum, composite, is_poached, poaching_cards))
        synced_count += 1

    conn.commit()
    print(f"[+] Upserted {synced_count} records into 'domestic_pulse_metrics'.")
    print(f"[*] Cross-Pillar Linker flagged {poached_count} merchants actively poached by competitor cards.")


def sync_seasonal_events(conn: sqlite3.Connection):
    """Syncs data/seasonal_events_radar.csv into seasonal_events."""
    if not os.path.exists(EVENTS_CSV):
        print(f"[-] Missing {EVENTS_CSV}. Run Day 8 script first.")
        return

    df = pd.read_csv(EVENTS_CSV)
    cursor = conn.cursor()
    synced_count = 0

    for _, row in df.iterrows():
        cursor.execute("""
        INSERT INTO seasonal_events (
            event_id, event_name, event_name_zh, venue, district,
            target_start_date, duration_days, time_to_event_days,
            operational_route, feasibility_level, s_affinity_score,
            spend_category, price_band_hkd, strategic_importance,
            action_recommendation, last_updated
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(event_id) DO UPDATE SET
            event_name = excluded.event_name,
            event_name_zh = excluded.event_name_zh,
            venue = excluded.venue,
            district = excluded.district,
            target_start_date = excluded.target_start_date,
            duration_days = excluded.duration_days,
            time_to_event_days = excluded.time_to_event_days,
            operational_route = excluded.operational_route,
            feasibility_level = excluded.feasibility_level,
            s_affinity_score = excluded.s_affinity_score,
            spend_category = excluded.spend_category,
            price_band_hkd = excluded.price_band_hkd,
            strategic_importance = excluded.strategic_importance,
            action_recommendation = excluded.action_recommendation,
            last_updated = CURRENT_TIMESTAMP;
        """, (
            str(row["event_id"]),
            str(row["event_name"]),
            str(row.get("event_name_zh", "")),
            str(row["venue"]),
            str(row["district"]),
            str(row["target_start_date"]),
            int(row["duration_days"]),
            int(row["time_to_event_days"]),
            str(row["operational_route"]),
            str(row["feasibility_level"]),
            float(row["s_affinity_score"]),
            str(row.get("spend_category", "")),
            str(row.get("price_band_hkd", "")),
            str(row.get("strategic_importance", "")),
            str(row.get("action_recommendation", ""))
        ))
        synced_count += 1

    conn.commit()
    print(f"[+] Upserted {synced_count} records into 'seasonal_events'.")


def main():
    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - DAY 10: DATABASE SYNC & CROSS-PILLAR LINKER")
    print("=" * 80)

    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    try:
        init_domestic_tables(conn)
        sync_domestic_momentum(conn)
        sync_seasonal_events(conn)

        print("\n[+] Verification Query - Top Poached Competitor Threats:")
        df_poached = pd.read_sql_query("""
            SELECT entity_name, macro_category, composite_priority_score, poaching_cards
            FROM domestic_pulse_metrics
            WHERE is_competitor_poached = 1
            ORDER BY composite_priority_score DESC LIMIT 10
        """, conn)
        if not df_poached.empty:
            print(df_poached.to_string(index=False))
        else:
            print("[*] No poached merchants detected.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()