# events_radar.py
"""
Pillar 2C: Seasonal Consumer Event Radar & Operational Lead Time (TTE) Modeler.

PURPOSE:
--------
Identifies and models recurring, high-velocity consumer exhibitions and festivals
in Hong Kong. Evaluates operational feasibility using Time-to-Event (TTE) to determine
whether a designated 8% partnership is viable or if an ad-hoc Reward+ spend challenge
must be deployed.

TTE ROUTING ENGINE:
-------------------
- TTE >= 45 Days:
    Operational Route = DESIGNATED_8_PERCENT_PARTNERSHIP
    (Sufficient lead time for MID terminal acquisition, MCC config, legal & compliance).
- 30 <= TTE < 45 Days:
    Operational Route = ACCELERATED_FAST_TRACK
    (Feasible only for existing merchant relationships / pre-whitelisted MIDs).
- TTE < 30 Days:
    Operational Route = REWARD_PLUS_SPEND_CHALLENGE
    (Bypasses merchant terminal whitelisting; triggers location-based spend milestones).
"""

import os
from datetime import datetime, date
from typing import Any, Dict, List, Tuple
import pandas as pd


# =============================================================================
# 1. EVENT REGISTRY: TOP 6 RECURRING HONG KONG MEGA-EXHIBITIONS
# =============================================================================
# Estimated dates reflect the annual Hong Kong Convention and Exhibition Centre (HKCEC),
# AsiaWorld-Expo (AWE), and Central Harbourfront recurring calendars.
EVENT_SEEDS: List[Dict[str, Any]] = [
    {
        "event_id": "EVT_HK_ACGHK",
        "event_name": "Ani-Com & Games HK (ACGHK)",
        "event_name_zh": "香港動漫電玩節",
        "venue": "Hong Kong Convention and Exhibition Centre (HKCEC)",
        "district": "Wan Chai",
        "target_start_date": "2027-07-23",
        "duration_days": 5,
        "historical_footfall": 750000,
        "spend_category": "Anime, Gaming Tech & Collectibles",
        "typical_ticket_band_hkd": "$500-$4,000",
        "strategic_importance": "Massive Gen Z/Millennial wallet share; high-ticket collectible card swipes."
    },
    {
        "event_id": "EVT_HK_BOOKFAIR",
        "event_name": "Hong Kong Book Fair",
        "event_name_zh": "香港書展",
        "venue": "Hong Kong Convention and Exhibition Centre (HKCEC)",
        "district": "Wan Chai",
        "target_start_date": "2027-07-14",
        "duration_days": 7,
        "historical_footfall": 990000,
        "spend_category": "Books, Stationery & EdTech",
        "typical_ticket_band_hkd": "$300-$1,800",
        "strategic_importance": "Highest footfall consumer expo in HK; cross-demographic family spending."
    },
    {
        "event_id": "EVT_HK_FOODEXPO",
        "event_name": "HKTDC Food Expo",
        "event_name_zh": "美食博覽",
        "venue": "Hong Kong Convention and Exhibition Centre (HKCEC)",
        "district": "Wan Chai",
        "target_start_date": "2027-08-12",
        "duration_days": 5,
        "historical_footfall": 500000,
        "spend_category": "Gourmet Food, Wine & Delicacies",
        "typical_ticket_band_hkd": "$400-$2,500",
        "strategic_importance": "Non-stop physical card-swiping; bulk buying of premium food & imported snacks."
    },
    {
        "event_id": "EVT_HK_COMPUTERSHOW",
        "event_name": "Hong Kong Computer & Communications Festival",
        "event_name_zh": "香港電腦通訊節",
        "venue": "Hong Kong Convention and Exhibition Centre (HKCEC)",
        "district": "Wan Chai",
        "target_start_date": "2027-08-20",
        "duration_days": 4,
        "historical_footfall": 400000,
        "spend_category": "Consumer Hardware, Laptops & Peripherals",
        "typical_ticket_band_hkd": "$800-$12,000",
        "strategic_importance": "Extremely high AOV tech hardware purchases; intense competitor rebate battleground."
    },
    {
        "event_id": "EVT_HK_WINEDINE",
        "event_name": "Hong Kong Wine & Dine Festival",
        "event_name_zh": "香港美酒佳餚巡禮",
        "venue": "Central Harbourfront Event Space",
        "district": "Central",
        "target_start_date": "2026-10-23",
        "duration_days": 4,
        "historical_footfall": 140000,
        "spend_category": "Fine Wine, Tasting Tokens & Gourmet Dining",
        "typical_ticket_band_hkd": "$500-$3,000",
        "strategic_importance": "Affluent cardholder concentration; premium dining alignment for HSBC brand halo."
    },
    {
        "event_id": "EVT_HK_BRANDS_EXPO",
        "event_name": "Hong Kong Brands and Products Expo",
        "event_name_zh": "工展會",
        "venue": "Victoria Park",
        "district": "Causeway Bay",
        "target_start_date": "2026-12-12",
        "duration_days": 24,
        "historical_footfall": 1300000,
        "spend_category": "Household Essentials, Food & Gifts",
        "typical_ticket_band_hkd": "$300-$2,000",
        "strategic_importance": "Year-end holiday retail shopping volume; multi-week sustained transaction frequency."
    }
]


# =============================================================================
# 2. OPERATIONAL ROUTING & AFFINITY LOGIC
# =============================================================================

def calculate_time_to_event(target_date_str: str, reference_date: date) -> int:
    """Computes days remaining until the event start date."""
    event_dt = datetime.strptime(target_date_str, "%Y-%m-%d").date()
    delta = (event_dt - reference_date).days
    return delta


def determine_operational_route(tte_days: int) -> Tuple[str, str, str]:
    """
    Evaluates operational feasibility based on Time-to-Event (TTE).
    Returns: (Operational_Route, Feasibility_Level, Action_Recommendation)
    """
    if tte_days >= 45:
        route = "DESIGNATED_8_PERCENT_PARTNERSHIP"
        feasibility = "HIGH"
        recommendation = (
            "Target for full 8% Designated Merchant perk. Sufficient window to acquire "
            "organizer & key anchor MIDs, validate MCCs, and configure TSYS / Cardlink."
        )
    elif 30 <= tte_days < 45:
        route = "ACCELERATED_FAST_TRACK"
        feasibility = "MEDIUM"
        recommendation = (
            "Feasible only if partnering with pre-existing anchor exhibitors with verified MIDs. "
            "Fast-track marketing and compliance approvals required."
        )
    elif 0 <= tte_days < 30:
        route = "REWARD_PLUS_SPEND_CHALLENGE"
        feasibility = "LOW (IT Infeasible for Designated)"
        recommendation = (
            "Bypass merchant MID whitelisting. Launch targeted Reward+ spend challenge: "
            "'Spend HK$600+ across Wan Chai / Central district venues during event weekend to earn $50 RC.'"
        )
    else:
        route = "EVENT_CONCLUDED"
        feasibility = "EXPIRED"
        recommendation = "Event already passed. Archive metrics for next cycle planning."

    return route, feasibility, recommendation


def calculate_event_affinity(footfall: int, duration_days: int) -> float:
    """
    Computes baseline S_Affinity for seasonal events.
    - Footfall benchmark: 1,000,000 visitors (e.g., Book Fair, Brands Expo).
    - Velocity benchmark: Daily footfall intensity (footfall / duration).
    """
    total_scale = min(100.0, (footfall / 1000000.0) * 100.0)
    daily_intensity = footfall / max(1, duration_days)
    intensity_scale = min(100.0, (daily_intensity / 150000.0) * 100.0)

    # 60% weight on total cardholder pool, 40% weight on daily transaction crush
    affinity = round(0.60 * total_scale + 0.40 * intensity_scale, 2)
    return affinity


# =============================================================================
# 3. PIPELINE ORCHESTRATION & EXPORT
# =============================================================================

def main():
    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - PILLAR 2C: SEASONAL EVENT RADAR & TTE MODELER")
    print("=" * 80)

    # Reference date is set to the system's operational run date
    today = date.today()
    print(f"[*] Radar Assessment Date: {today.strftime('%Y-%m-%d')}\n")

    records = []
    for evt in EVENT_SEEDS:
        name = evt["event_name"]
        target_date = evt["target_start_date"]
        footfall = evt["historical_footfall"]
        duration = evt["duration_days"]

        # 1. Compute Time-to-Event
        tte = calculate_time_to_event(target_date, today)

        # 2. Operational Feasibility Routing
        route, feasibility, recommendation = determine_operational_route(tte)

        # 3. Baseline Event Affinity
        s_affinity = calculate_event_affinity(footfall, duration)

        records.append({
            "event_id": evt["event_id"],
            "event_name": name,
            "event_name_zh": evt.get("event_name_zh"),
            "district": evt["district"],
            "venue": evt["venue"],
            "target_start_date": target_date,
            "duration_days": duration,
            "time_to_event_days": tte,
            "operational_route": route,
            "feasibility_level": feasibility,
            "s_affinity_score": s_affinity,
            "spend_category": evt["spend_category"],
            "price_band_hkd": evt["typical_ticket_band_hkd"],
            "strategic_importance": evt["strategic_importance"],
            "action_recommendation": recommendation
        })

    os.makedirs("data", exist_ok=True)
    output_path = "data/seasonal_events_radar.csv"

    df = pd.DataFrame(records)
    # Sort by Time-to-Event ascending (closest upcoming events first)
    df = df.sort_values(by="time_to_event_days", ascending=True)
    df.to_csv(output_path, index=False)

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1000)

    print(f"[+] SUCCESS: Processed {len(df)} major HK consumer events.")
    print(f"[+] Output saved to: '{output_path}'\n")

    display_cols = [
        "event_name",
        "target_start_date",
        "time_to_event_days",
        "operational_route",
        "s_affinity_score",
        "district"
    ]

    print("--- UPCOMING SEASONAL EVENT PIPELINE (SORTED BY TTE) ---")
    print(df[display_cols].to_string(index=False))


if __name__ == "__main__":
    main()