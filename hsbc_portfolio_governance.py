# hsbc_portfolio_governance.py
"""
Day 12 (Part 2 - Unified): HSBC Portfolio Governance & Cannibalization Linker.

PURPOSE:
--------
Evaluates all 97 candidate merchants (57 Domestic + 40 Cross-Border Travel)
against the Firecrawl-scraped portfolio from 'data/hsbc_internal_portfolio.csv'.
Applies:
- Tokenized entity matching with domain stopword filtering
- Cannibalization multiplier (M_Cannibalization)
- Defensive override bounty (+5.00) for poached entities
- Cross-border FX margin bounty (+4.00) for overseas travel entities
- 4 Strategic Governance Filter Actions

Outputs: data/portfolio_governance_audit.csv (97 audited rows)
"""

import os
import re
import sqlite3
from typing import Any, Dict, List, Optional, Set, Tuple
import pandas as pd

DB_PATH = "data/merchants.db"
INTERNAL_PORTFOLIO_CSV = "data/hsbc_internal_portfolio.csv"
UNIFIED_MOMENTUM_CSV = "data/unified_momentum_scored.csv"
OVERSEAS_ROSTER_CSV = "data/overseas_travel_roster.csv"

# Domain stopwords to prevent false-positive token collisions
STOPWORDS: Set[str] = {
    "store", "shop", "station", "express", "restaurant", "cafe", "coffee",
    "bakery", "hotel", "hotels", "group", "hong", "kong", "hk", "limited",
    "ltd", "inc", "co", "company", "intl", "international", "plaza", "centre",
    "center", "mall", "market", "supermarket", "mart", "house", "club",
    "bar", "kitchen", "dining", "food", "retail", "beauty", "cosmetics"
}


def load_internal_portfolio() -> pd.DataFrame:
    """Loads HSBC internal card partnerships extracted via Firecrawl."""
    if not os.path.exists(INTERNAL_PORTFOLIO_CSV):
        raise FileNotFoundError(
            f"[-] Missing '{INTERNAL_PORTFOLIO_CSV}'. Run scrape_hsbc_with_firecrawl.py first."
        )
    return pd.read_csv(INTERNAL_PORTFOLIO_CSV)


def normalize_tokens(text: str) -> Set[str]:
    """Extracts distinctive brand tokens, discarding generic retail stopwords."""
    clean = re.sub(r"[^\w\s]", " ", str(text).lower())
    tokens = {t.strip() for t in clean.split() if len(t.strip()) > 2}
    return tokens - STOPWORDS


def check_hsbc_conflict(
    entity_name: str, 
    entity_zh: str, 
    portfolio_df: pd.DataFrame
) -> Optional[Dict[str, Any]]:
    """
    Checks if a candidate merchant matches any active HSBC card program.
    Uses strict brand-token matching to eliminate false generic collisions.
    """
    clean_target = entity_name.split("(")[0].strip().lower()
    entity_tokens = normalize_tokens(clean_target)

    for _, row in portfolio_df.iterrows():
        p_name = str(row["merchant_name"]).strip()
        p_zh = str(row.get("merchant_name_zh", "")).strip() if pd.notna(row.get("merchant_name_zh")) else ""
        clean_p = p_name.split("(")[0].strip().lower()
        p_tokens = normalize_tokens(clean_p)

        matched = False

        # 1. Exact match on clean brand name
        if clean_target == clean_p:
            matched = True

        # 2. Chinese exact or high-confidence substring (>= 2 distinctive characters)
        elif entity_zh and p_zh:
            clean_zh_ent = re.sub(r"[店門專中心香港台灣日本韓國泰國\(\)展覽節會]", "", entity_zh).strip()
            clean_zh_p = re.sub(r"[店門專中心香港台灣日本韓國泰國\(\)展覽節會]", "", p_zh).strip()
            if len(clean_zh_ent) >= 2 and (clean_zh_ent in clean_zh_p or clean_zh_p in clean_zh_ent):
                matched = True

        # 3. Distinctive Brand Token Match (only non-stopwords, length >= 4)
        elif entity_tokens and p_tokens:
            common = entity_tokens & p_tokens
            # Exclude short acronyms like 'acg', 'hk' from triggering false brand collisions
            distinctive_common = {t for t in common if len(t) >= 4 and t not in {"game", "games", "fair", "fest"}}
            if distinctive_common:
                matched = True

        # 4. Strict word boundary matching for phrases >= 5 chars
        elif len(clean_p) >= 5 and re.search(r"\b" + re.escape(clean_p) + r"\b", clean_target):
            matched = True
        elif len(clean_target) >= 5 and re.search(r"\b" + re.escape(clean_target) + r"\b", clean_p):
            matched = True

        if matched:
            return {str(k): v for k, v in row.to_dict().items()}

    return None


def calculate_governance_state(
    entity_name: str,
    entity_zh: str,
    is_poached: int,
    portfolio_df: pd.DataFrame
) -> Tuple[float, str, str, str]:
    """
    Computes M_Cannibalization and assigns the 4-State Filter Action.
    Returns: (m_cannibalization, governance_action, conflict_card, conflict_reason)
    """
    conflict = check_hsbc_conflict(entity_name, entity_zh, portfolio_df)

    # STATE 4: UNCONTESTED DISCOVERY (Clean whitespace)
    if conflict is None:
        if is_poached:
            return 1.00, "URGENT_DEFENSIVE_COUNTER", "None", "Uncontested brand actively poached by rivals"
        return 1.00, "RECOMMENDED_NEW_PARTNER", "None", "Clean whitespace; zero internal portfolio friction"

    card_product = str(conflict.get("card_product", ""))
    conflict_level = str(conflict.get("conflict_level", ""))
    offer_desc = str(conflict.get("description", ""))

    # STATE 1: HARD BLOCK (easy Card / EveryMile / Premier)
    if conflict_level == "HARD_BLOCK" or card_product in ["HSBC_EASY", "HSBC_EVERYMILE", "HSBC_PREMIER"]:
        return 0.00, "EXCLUDE_PROTECT_ECOSYSTEM", card_product, f"Protects {card_product} co-brand agreement ({offer_desc})"

    # STATE 2: INCUMBENT RENEWAL AUDIT (HSBC Red Existing Roster)
    if card_product == "HSBC_RED_INCUMBENT":
        if is_poached:
            return 0.95, "URGENT_DEFENSIVE_COUNTER", card_product, f"Incumbent Red partner poached by rivals ({offer_desc})"
        return 0.85, "ROUTE_TO_RENEWAL_AUDIT", card_product, f"Active Red partner up for contract review ({offer_desc})"

    # STATE 3: VISA SIGNATURE / BROAD POOL
    if card_product == "HSBC_VISA_SIGNATURE":
        if is_poached:
            return 0.95, "URGENT_DEFENSIVE_COUNTER", card_product, "Visa Signature pool merchant poached by rivals; defensive override active"
        return 0.90, "ROUTE_TO_RENEWAL_AUDIT", card_product, "Overlaps with Visa Signature category pool"

    # Default fallback
    return 1.00, "RECOMMENDED_NEW_PARTNER", "None", "Standard unpenalized routing"


def load_all_candidates_with_poaching() -> pd.DataFrame:
    """Loads all 97 scored merchants and merges poaching flags from SQLite."""
    conn = sqlite3.connect(DB_PATH)
    try:
        poaching_df = pd.read_sql_query(
            "SELECT entity_name, is_competitor_poached, poaching_cards FROM domestic_pulse_metrics;",
            conn
        )
    finally:
        conn.close()

    poach_map = dict(zip(poaching_df["entity_name"], poaching_df["is_competitor_poached"]))
    cards_map = dict(zip(poaching_df["entity_name"], poaching_df["poaching_cards"]))

    if os.path.exists(UNIFIED_MOMENTUM_CSV):
        df_unified = pd.read_csv(UNIFIED_MOMENTUM_CSV)
    else:
        raise FileNotFoundError(f"[-] Missing '{UNIFIED_MOMENTUM_CSV}'. Run fetch_momentum_scores.py first.")

    df_unified["is_competitor_poached"] = df_unified["entity_name"].map(poach_map).fillna(0).astype(int)
    df_unified["poaching_cards"] = df_unified["entity_name"].map(cards_map).fillna("")

    return df_unified


def audit_portfolio_governance():
    """Runs governance audit across all 97 domestic and outbound travel merchants."""
    portfolio_df = load_internal_portfolio()
    candidates_df = load_all_candidates_with_poaching()

    results = []
    for _, row in candidates_df.iterrows():
        entity = str(row["entity_name"]).strip()
        zh = str(row.get("entity_zh", "")).strip() if pd.notna(row.get("entity_zh")) else ""
        is_poached = int(row["is_competitor_poached"])
        is_travel = int(row.get("is_cross_border", 0))
        composite = float(row["composite_priority_score"])

        m_cannibal, action, conflict_card, reason = calculate_governance_state(
            entity, zh, is_poached, portfolio_df
        )

        # Defensive bounty (+5.00) if poached and not hard-blocked
        b_defensive = 5.00 if is_poached and m_cannibal > 0.0 else 0.00
        
        # Cross-border FX margin bounty (+4.00) if overseas and not hard-blocked
        b_cross_border = 4.00 if is_travel and m_cannibal > 0.0 else 0.00

        # Master Strategic Priority Formula
        final_priority = round((composite * m_cannibal) + b_defensive + b_cross_border, 2)

        results.append({
            "entity_name": entity,
            "entity_zh": zh,
            "macro_category": row["macro_category"],
            "subtype": row["subtype"],
            "is_cross_border": is_travel,
            "s_balanced": composite,
            "m_cannibalization": m_cannibal,
            "b_defensive": b_defensive,
            "b_cross_border": b_cross_border,
            "s_final_priority": final_priority,
            "governance_action": action,
            "conflict_card": conflict_card,
            "conflict_reason": reason,
            "is_competitor_poached": is_poached,
            "poaching_cards": row["poaching_cards"]
        })

    governance_df = pd.DataFrame(results)
    governance_df = governance_df.sort_values(by="s_final_priority", ascending=False).reset_index(drop=True)

    output_path = "data/portfolio_governance_audit.csv"
    governance_df.to_csv(output_path, index=False)

    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - UNIFIED PORTFOLIO GOVERNANCE AUDIT (97 MERCHANTS)")
    print("=" * 80)
    print(f"[+] Total Merchants Evaluated : {len(governance_df)}")
    print(f"[+] Output saved to           : '{output_path}'\n")

    print("--- GOVERNANCE ACTION DISTRIBUTION ---")
    action_counts = governance_df["governance_action"].value_counts()
    for act, count in action_counts.items():
        print(f"• {act:<30} : {count:>2} merchants")

    print("\n--- TOP 10 RECOMMENDATIONS (DISCOVERY & DEFENSIVE PRIORITY) ---")
    active_recs = governance_df[governance_df["governance_action"].isin(
        ["RECOMMENDED_NEW_PARTNER", "URGENT_DEFENSIVE_COUNTER"]
    )]
    cols_to_show = [
        "entity_name", "macro_category", "s_balanced",
        "m_cannibalization", "b_cross_border", "s_final_priority", "governance_action"
    ]
    print(active_recs[cols_to_show].head(10).to_string(index=False))

    print("\n--- INCUMBENT BRANDS ROUTED TO RENEWAL AUDIT ---")
    incumbents = governance_df[governance_df["governance_action"] == "ROUTE_TO_RENEWAL_AUDIT"]
    if not incumbents.empty:
        print(incumbents[["entity_name", "macro_category", "s_balanced", "s_final_priority", "conflict_card", "conflict_reason"]].to_string(index=False))

    print("\n--- PROTECTED BRANDS EXCLUDED FROM ROSTER (HARD BLOCKS) ---")
    blocked = governance_df[governance_df["governance_action"] == "EXCLUDE_PROTECT_ECOSYSTEM"]
    if not blocked.empty:
        print(blocked[["entity_name", "macro_category", "conflict_card", "conflict_reason"]].to_string(index=False))


def main():
    audit_portfolio_governance()


if __name__ == "__main__":
    main()