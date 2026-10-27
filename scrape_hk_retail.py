# scrape_hk_retail.py
"""
Pillar 2B: Domestic Hong Kong Omnichannel Marts & Multi-Factor S_Affinity Engine.

PURPOSE:
--------
Calculates the baseline market gravity (S_Affinity) for the top 30 offline
omnichannel merchants across Hong Kong (10 brands per pillar).

FORMULA:
--------
S_Affinity = min(100.0, BaseScale * M_Category * M_PriceBand)

Where:
1. BaseScale = min(100.0, (HK_Store_Count / 25.0) * 100.0)
   - Benchmarked against 25 branches (full territory saturation).
2. M_Category:
   - Weights merchant interchange yield, consumer dwell time, and defensive
     necessity against challenger card offers (0.95 to 1.20).
3. M_PriceBand:
   - Evaluates estimated median AOV against monthly promotional spend caps
     to reward repeat swipe habituation (0.95 to 1.05).
"""

import os
import re
from tokenize import group
from typing import Any, Dict, List, Tuple
import pandas as pd


# =============================================================================
# 1. MERCHANT REGISTRY: 30 MARQUEE OMNICHANNEL SEEDS (10 PER CATEGORY)
# =============================================================================
# Curated based on physical POS footprint, HK mall network presence,
# and competitive battlegrounds (MMPOWER, BOC Chill Card).
RETAIL_SEEDS: List[Dict[str, Any]] = [
    # -------------------------------------------------------------------------
    # PILLAR 1: FAST FASHION, APPAREL & ATHLEISURE (10 Merchants)
    # -------------------------------------------------------------------------
    {
        "merchant_name": "Uniqlo",
        "merchant_name_zh": "優衣庫",
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Fast Fashion",
        "primary_districts": "Territory-wide (35 stores across HK)",
        "price_band_hkd": "$200-$600",
        "hk_store_count": 35,
    },
    {
        "merchant_name": "GU",
        "merchant_name_zh": "極優",
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Fast Fashion",
        "primary_districts": "Tsim Sha Tsui, Causeway Bay, Mong Kok, Sha Tin",
        "price_band_hkd": "$100-$400",
        "hk_store_count": 10,
    },
    {
        "merchant_name": "lululemon",
        "merchant_name_zh": None,
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Athleisure",
        "primary_districts": "Central (IFC), CWB (Hysan), TST (Harbour City), Sha Tin",
        "price_band_hkd": "$600-$1,500",
        "hk_store_count": 9,
    },
    {
        "merchant_name": "Zara",
        "merchant_name_zh": None,
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Fast Fashion",
        "primary_districts": "Central, Causeway Bay, Tsim Sha Tsui, Sha Tin",
        "price_band_hkd": "$300-$1,000",
        "hk_store_count": 11,
    },
    {
        "merchant_name": "Decathlon",
        "merchant_name_zh": "迪卡儂",
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Sporting Goods",
        "primary_districts": "Mong Kok, Causeway Bay, Tseung Kwan O, Central",
        "price_band_hkd": "$150-$800",
        "hk_store_count": 8,
    },
    {
        "merchant_name": "H&M",
        "merchant_name_zh": None,
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Fast Fashion",
        "primary_districts": "Causeway Bay, Mong Kok, Tsuen Wan, Kowloon Bay",
        "price_band_hkd": "$150-$600",
        "hk_store_count": 8,
    },
    {
        "merchant_name": "Salomon",
        "merchant_name_zh": None,
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Outdoor & Athleisure",
        "primary_districts": "Causeway Bay, K11 Art Mall, Mong Kok",
        "price_band_hkd": "$800-$2,000",
        "hk_store_count": 4,
    },
    {
        "merchant_name": "Nike Kicks Lounge",
        "merchant_name_zh": "耐克",
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Athletic Footwear",
        "primary_districts": "Mong Kok (Sneaker St), TST, CWB",
        "price_band_hkd": "$500-$1,800",
        "hk_store_count": 22,
    },
    {
        "merchant_name": "Adidas Brand Centre",
        "merchant_name_zh": "阿迪達斯",
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Athletic Footwear",
        "primary_districts": "Central, Tsim Sha Tsui, Mong Kok, Sha Tin",
        "price_band_hkd": "$400-$1,600",
        "hk_store_count": 18,
    },
    {
        "merchant_name": "COS",
        "merchant_name_zh": None,
        "category": "Fast Fashion & Apparel",
        "retail_subtype": "Contemporary Fashion",
        "primary_districts": "Central (Queen's Rd), Harbour City, Festival Walk",
        "price_band_hkd": "$600-$2,500",
        "hk_store_count": 5,
    },

    # -------------------------------------------------------------------------
    # PILLAR 2: CONSUMER TECH, GADGETS & HOME MARTS (10 Merchants)
    # -------------------------------------------------------------------------
    {
        "merchant_name": "Apple Store",
        "merchant_name_zh": "蘋果零售店",
        "category": "Consumer Tech & Home",
        "retail_subtype": "Consumer Tech",
        "primary_districts": "IFC, Causeway Bay, Festival Walk, Canton Rd, APM, Sha Tin",
        "price_band_hkd": "$1,000-$15,000",
        "hk_store_count": 6,
    },
    {
        "merchant_name": "Fortress",
        "merchant_name_zh": "豐澤",
        "category": "Consumer Tech & Home",
        "retail_subtype": "Consumer Electronics",
        "primary_districts": "Territory-wide (All major MTR malls)",
        "price_band_hkd": "$500-$8,000",
        "hk_store_count": 70,
    },
    {
        "merchant_name": "Broadway",
        "merchant_name_zh": "百老滙",
        "category": "Consumer Tech & Home",
        "retail_subtype": "Consumer Electronics",
        "primary_districts": "Mong Kok, Causeway Bay, Tsim Sha Tsui, Sha Tin",
        "price_band_hkd": "$500-$8,000",
        "hk_store_count": 30,
    },
    {
        "merchant_name": "CASETiFY",
        "merchant_name_zh": None,
        "category": "Consumer Tech & Home",
        "retail_subtype": "Tech Lifestyle",
        "primary_districts": "Landmark, K11 Musea, New Town Plaza, Langham Place",
        "price_band_hkd": "$350-$800",
        "hk_store_count": 8,
    },
    {
        "merchant_name": "IKEA",
        "merchant_name_zh": "宜家家居",
        "category": "Consumer Tech & Home",
        "retail_subtype": "Home & Living Mart",
        "primary_districts": "Causeway Bay, Kowloon Bay, Sha Tin, Tsuen Wan",
        "price_band_hkd": "$100-$3,000",
        "hk_store_count": 4,
    },
    {
        "merchant_name": "MUJI",
        "merchant_name_zh": "無印良品",
        "category": "Consumer Tech & Home",
        "retail_subtype": "Lifestyle & Home Mart",
        "primary_districts": "Lee Gardens, Harbour City, Olympian City, Telford",
        "price_band_hkd": "$100-$800",
        "hk_store_count": 19,
    },
    {
        "merchant_name": "Nitori",
        "merchant_name_zh": "宜得利家居",
        "category": "Consumer Tech & Home",
        "retail_subtype": "Home & Furniture Mart",
        "primary_districts": "MegaBox (Kowloon Bay), Lok Fu",
        "price_band_hkd": "$80-$1,500",
        "hk_store_count": 2,
    },
    {
        "merchant_name": "LOG-ON",
        "merchant_name_zh": None,
        "category": "Consumer Tech & Home",
        "retail_subtype": "Gadgets & Stationery",
        "primary_districts": "Times Square, Harbour City, Festival Walk, APM",
        "price_band_hkd": "$150-$1,000",
        "hk_store_count": 13,
    },
    {
        "merchant_name": "Sony Store",
        "merchant_name_zh": "索尼專門店",
        "category": "Consumer Tech & Home",
        "retail_subtype": "Audio & Camera Tech",
        "primary_districts": "Causeway Bay, Mong Kok, Tsim Sha Tsui",
        "price_band_hkd": "$800-$12,000",
        "hk_store_count": 4,
    },
    {
        "merchant_name": "Bose Store",
        "merchant_name_zh": "博士音響",
        "category": "Consumer Tech & Home",
        "retail_subtype": "Premium Audio",
        "primary_districts": "Ocean Terminal, Times Square, New Town Plaza",
        "price_band_hkd": "$1,000-$3,500",
        "hk_store_count": 5,
    },

    # -------------------------------------------------------------------------
    # PILLAR 3: DAILY MARTS, BEAUTY & DRUGSTORES (10 Merchants)
    # -------------------------------------------------------------------------
    {
        "merchant_name": "Don Don Donki",
        "merchant_name_zh": "驚安之殿堂",
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Japanese Mart",
        "primary_districts": "TST, Causeway Bay, Central, Mong Kok, Tsuen Wan",
        "price_band_hkd": "$150-$600",
        "hk_store_count": 10,
    },
    {
        "merchant_name": "Mannings",
        "merchant_name_zh": "萬寧",
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Beauty & Health",
        "primary_districts": "Territory-wide (300+ stores)",
        "price_band_hkd": "$80-$400",
        "hk_store_count": 300,
    },
    {
        "merchant_name": "Watsons",
        "merchant_name_zh": "屈臣氏",
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Beauty & Health",
        "primary_districts": "Territory-wide (180+ stores)",
        "price_band_hkd": "$80-$400",
        "hk_store_count": 180,
    },
    {
        "merchant_name": "SaSa",
        "merchant_name_zh": "莎莎",
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Cosmetics & Beauty",
        "primary_districts": "Tourist hubs & major residential malls",
        "price_band_hkd": "$100-$600",
        "hk_store_count": 75,
    },
    {
        "merchant_name": "Matsumoto Kiyoshi HK",
        "merchant_name_zh": "松本清",
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Japanese Drugstore",
        "primary_districts": "Causeway Bay, Tsim Sha Tsui, Sha Tin, Mong Kok",
        "price_band_hkd": "$100-$500",
        "hk_store_count": 9,
    },
    {
        "merchant_name": "PARKnSHOP",
        "merchant_name_zh": "百佳超級市場",
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Supermarket Mart",
        "primary_districts": "Territory-wide (260+ stores)",
        "price_band_hkd": "$100-$500",
        "hk_store_count": 260,
    },
    {
        "merchant_name": "Wellcome",
        "merchant_name_zh": "惠康超級市場",
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Supermarket Mart",
        "primary_districts": "Territory-wide (280+ stores)",
        "price_band_hkd": "$100-$500",
        "hk_store_count": 280,
    },
    {
        "merchant_name": "city'super",
        "merchant_name_zh": None,
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Premium Gourmet Mart",
        "primary_districts": "IFC, Times Square, Harbour City, Airside",
        "price_band_hkd": "$250-$1,200",
        "hk_store_count": 5,
    },
    {
        "merchant_name": "Sephora HK",
        "merchant_name_zh": "絲芙蘭",
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Prestige Beauty",
        "primary_districts": "IFC, Windsor House, K11 Musea, New Town Plaza",
        "price_band_hkd": "$300-$1,500",
        "hk_store_count": 4,
    },
    {
        "merchant_name": "@cosme STORE",
        "merchant_name_zh": None,
        "category": "Daily Marts & Drugstores",
        "retail_subtype": "Japanese Cosmetics",
        "primary_districts": "Star House (TST), Langham Place, Tseung Kwan O",
        "price_band_hkd": "$120-$600",
        "hk_store_count": 6,
    },
]


# =============================================================================
# 2. CALCULATION ENGINES: INDIVIDUAL MULTIPLIERS & BASE SCALE
# =============================================================================

def calculate_base_scale(store_count: int) -> float:
    """
    Computes BaseScale based on physical branch saturation.
    Benchmark = 25 stores (full footprint across all major HK districts).
    Caps at 100.0.
    """
    return round(min(100.0, (store_count / 25.0) * 100.0), 2)


def get_category_multiplier(subtype: str) -> float:
    """
    Weights merchant format, interchange fee profile, and competitive urgency:
    - 1.20: High-AOV Consumer Tech (Apple, Sony)
    - 1.15: Premium Marts & Tech Lifestyle (Donki, CASETiFY, city'super)
    - 1.10: Discretionary Athleisure & Prestige Beauty (lululemon, Sephora)
    - 1.05: Core High-Frequency Fast Fashion & Home (Uniqlo, GU, Zara, MUJI)
    - 1.00: Neutral Retail Benchmark (Decathlon, Nitori)
    - 0.95: Low-Margin Supermarkets & Drugstores (Mannings, Wellcome)
            (Controls rewards liability for massive non-discretionary chains)
    """
    category_multipliers = {
        "Consumer Tech": 1.20,
        "Consumer Electronics": 1.10,
        "Tech Lifestyle": 1.15,
        "Premium Gourmet Mart": 1.15,
        "Japanese Mart": 1.15,
        "Athleisure": 1.10,
        "Prestige Beauty": 1.10,
        "Audio & Camera Tech": 1.10,
        "Premium Audio": 1.10,
        "Japanese Drugstore": 1.10,
        "Fast Fashion": 1.05,
        "Contemporary Fashion": 1.05,
        "Outdoor & Athleisure": 1.05,
        "Athletic Footwear": 1.05,
        "Lifestyle & Home Mart": 1.05,
        "Japanese Cosmetics": 1.05,
        "Home & Living Mart": 1.05,
        "Sporting Goods": 1.00,
        "Home & Furniture Mart": 1.00,
        "Gadgets & Stationery": 1.00,
        "Cosmetics & Beauty": 1.00,
        "Supermarket Mart": 0.95,
        "Beauty & Health": 0.95,
    }
    return category_multipliers.get(subtype, 1.00)


def extract_median_aov(price_band_str: str) -> float:
    """
    Parses a string like '$200-$600' or '$1,000-$15,000' and computes the
    midpoint estimated Average Order Value (AOV) in HKD.
    """
    numbers = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", price_band_str)]
    if not numbers:
        return 300.0  # Fallback to standard HK retail basket
    return round(sum(numbers) / len(numbers), 2)


def get_price_band_multiplier(median_aov: float) -> Tuple[float, str]:
    """
    Evaluates median AOV against monthly credit card reward cap economics:
    - Micro-Ticket (< $200): Multiplier = 0.95 (High processing drag, low yield)
    - Sweet Spot ($200 - $1,500): Multiplier = 1.05 (Ideal: 3-5 repeat monthly swipes)
    - High-Ticket (> $1,500): Multiplier = 1.00 (Neutral: blows out cap in 1 swipe)
    Returns: (multiplier_float, rationale_str)
    """
    if median_aov < 200.0:
        return 0.95, "Micro-ticket drag"
    elif 200.0 <= median_aov <= 1500.0:
        return 1.05, "Habituation sweet-spot"
    else:
        return 1.00, "High-ticket cap blowout"


def compute_affinity_score(base_scale: float, m_category: float, m_price: float) -> float:
    """Computes final S_Affinity composite clamped strictly to [0.0, 100.0]."""
    raw_affinity = base_scale * m_category * m_price
    return round(min(100.0, raw_affinity), 2)


# =============================================================================
# 3. PIPELINE ORCHESTRATION & EXPORT
# =============================================================================

def main():
    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - PILLAR 2B: OMNICHANNEL MULTI-FACTOR S_AFFINITY")
    print("=" * 80)

    records = []

    for item in RETAIL_SEEDS:
        name = item["merchant_name"]
        cat = item["category"]
        subtype = item["retail_subtype"]
        stores = item["hk_store_count"]
        price_band = item["price_band_hkd"]

        # 1. Base Scale Component
        base_scale = calculate_base_scale(stores)

        # 2. Category / Margin Multiplier
        m_category = get_category_multiplier(subtype)

        # 3. AOV & Reward Cap Habituation Multiplier
        median_aov = extract_median_aov(price_band)
        m_price, price_rationale = get_price_band_multiplier(median_aov)

        # 4. Composite S_Affinity
        s_affinity = compute_affinity_score(base_scale, m_category, m_price)

        records.append({
            "merchant_name": name,
            "merchant_name_zh": item.get("merchant_name_zh"),
            "category": cat,
            "subtype": subtype,
            "primary_districts": item["primary_districts"],
            "hk_store_count": stores,
            "base_scale": base_scale,
            "m_category": m_category,
            "price_band_hkd": price_band,
            "median_aov_hkd": median_aov,
            "m_price_band": m_price,
            "price_rationale": price_rationale,
            "s_affinity_score": s_affinity
        })

    os.makedirs("data", exist_ok=True)
    output_path = "data/retail_pulse_merchants.csv"

    df = pd.DataFrame(records)
    # Sort by Category then S_Affinity descending
    df = df.sort_values(by=["category", "s_affinity_score"], ascending=[True, False])
    df.to_csv(output_path, index=False)

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1000)

    print(f"\n[+] SUCCESS: Processed {len(df)} merchants across 3 categories.")
    print(f"[+] Output saved to: '{output_path}'\n")

    # Display clean factor breakdown per category
    display_cols = [
        "merchant_name",
        "subtype",
        "hk_store_count",
        "base_scale",
        "m_category",
        "median_aov_hkd",
        "m_price_band",
        "s_affinity_score"
    ]

    for category_name, group in df.groupby("category"):
        print(f"\n--- {str(category_name).upper()} ({len(group)} Brands) ---")
        print(group[display_cols].to_string(index=False))


if __name__ == "__main__":
    main()