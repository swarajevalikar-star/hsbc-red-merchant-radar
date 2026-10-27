# db_manager.py
"""
Pillar 1 Storage Layer: SQLite Database Manager.
Defines relational schemas, connection helpers, and table creation logic
with strict unique constraints and indexing for the HSBC Red Merchant Radar.
"""

import os
import sqlite3
from typing import Optional

DB_PATH = os.path.join("data", "merchants.db")


def get_db_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """
    Returns a configured SQLite connection with foreign keys enabled
    and row factory set to sqlite3.Row for dictionary-like column access.
    """
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn


def init_database(db_path: str = DB_PATH) -> None:
    """
    Initializes tables, unique constraints, and indices for competitor intelligence.
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # Table 1: Competitor designated merchant promotions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS competitor_promotions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            competitor_bank TEXT NOT NULL,
            competitor_card TEXT NOT NULL,
            merchant_name TEXT NOT NULL,
            merchant_name_zh TEXT,
            normalized_merchant_name TEXT NOT NULL,
            category TEXT DEFAULT 'General',
            rebate_pct REAL NOT NULL,
            monthly_cap_hkd REAL,
            min_spend_hkd REAL,
            promotional_period TEXT DEFAULT 'Ongoing',
            conditions TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(competitor_card, normalized_merchant_name)
        );
    """)

    # Index for fast lookup by normalized merchant name (essential for cross-matching)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_comp_norm_merchant 
        ON competitor_promotions (normalized_merchant_name);
    """)

    # Index for card-level queries
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_comp_card 
        ON competitor_promotions (competitor_card);
    """)

    conn.commit()
    conn.close()
    print(f"[✓] Database initialized successfully at '{db_path}'.")


if __name__ == "__main__":
    print("=" * 60)
    print("INITIALIZING SQLITE DATABASE (DAY 4 - STEP 1)")
    print("=" * 60)
    init_database()