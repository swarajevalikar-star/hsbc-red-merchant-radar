# build_travel_roster.py
"""
Pillar 3: Cross-Border Outbound Travel Roster Builder.

PURPOSE:
--------
Constructs a curated 40-merchant roster across Hong Kong's top 4 outbound
travel destinations: Japan (JP), South Korea (KR), Taiwan (TW), and Thailand (TH).
Calculates overseas affinity based on brand ubiquity and search salience among HK travelers.

FORMULATION:
------------
S_Affinity(Overseas) = 0.50 * SearchBaseline_HK + 0.50 * UbiquityTier
"""

import os
from typing import Any, Dict, List
import pandas as pd

# =============================================================================
# 1. OUTBOUND TRAVEL MERCHANTS REGISTRY (40 ENTITIES: 10 PER DESTINATION)
# =============================================================================

TRAVEL_SEEDS: List[Dict[str, Any]] = [
    # -------------------------------------------------------------------------
    # JAPAN (JP) - Primary Leisure & High-AOV Shopping Corridor
    # -------------------------------------------------------------------------
    {
        "merchant_name": "Don Quijote (Japan)",
        "merchant_name_local": "ドン・キホーテ",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Discount Hypermarket",
        "ubiquity_tier_score": 100.0,  # Tier 1: Ubiquitous national footprint
        "hk_search_baseline": 95.0,
        "aov_band_hkd": "$500-$3,000",
        "strategic_importance": "Core duty-free destination for HK tourists; late-night shopping volume."
    },
    {
        "merchant_name": "Bic Camera",
        "merchant_name_local": "ビックカメラ",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Consumer Electronics & Duty Free",
        "ubiquity_tier_score": 70.0,   # Tier 2: Major transit/hub anchor
        "hk_search_baseline": 85.0,
        "aov_band_hkd": "$1,000-$8,000",
        "strategic_importance": "High-ticket hardware purchases; major battleground for cardholder coupons."
    },
    {
        "merchant_name": "Yodobashi Camera",
        "merchant_name_local": "ヨドバシカメラ",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Consumer Electronics",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 75.0,
        "aov_band_hkd": "$1,000-$8,000",
        "strategic_importance": "Key destination for gaming, cameras, and consumer tech."
    },
    {
        "merchant_name": "Matsumoto Kiyoshi (Japan)",
        "merchant_name_local": "マツモトキヨシ",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Drugstore & Cosmetics",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 80.0,
        "aov_band_hkd": "$300-$1,500",
        "strategic_importance": "Everyday health/beauty essentials; high transaction frequency."
    },
    {
        "merchant_name": "Sundrug",
        "merchant_name_local": "サンドラッグ",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Drugstore & Healthcare",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 70.0,
        "aov_band_hkd": "$300-$1,200",
        "strategic_importance": "Known for competitive pricing on medicine and supplements among HK travelers."
    },
    {
        "merchant_name": "Matsuya Ginza",
        "merchant_name_local": "松屋銀座",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Department Store",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 65.0,
        "aov_band_hkd": "$1,500-$15,000",
        "strategic_importance": "Prestige luxury department store in Tokyo; affluent cardholder capture."
    },
    {
        "merchant_name": "Isetan Shinjuku",
        "merchant_name_local": "伊勢丹新宿店",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Prestige Department Store",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 75.0,
        "aov_band_hkd": "$2,000-$20,000",
        "strategic_importance": "Flagship fashion/cosmetics revenue driver with high luxury spend density."
    },
    {
        "merchant_name": "Hands (Tokyu Hands)",
        "merchant_name_local": "ハンズ",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Lifestyle & Stationery",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 60.0,
        "aov_band_hkd": "$200-$1,000",
        "strategic_importance": "Specialty lifestyle goods, DIY, stationery, and travel accessories."
    },
    {
        "merchant_name": "Alpen TOKYO",
        "merchant_name_local": "アルペントーキョー",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Outdoor & Sporting Goods",
        "ubiquity_tier_score": 40.0,   # Tier 3: Destination flagship
        "hk_search_baseline": 70.0,
        "aov_band_hkd": "$800-$5,000",
        "strategic_importance": "Massive multi-story ski, trail, and outdoor flagship visited by HK active travelers."
    },
    {
        "merchant_name": "Tokyo Banana (Selected Outlets)",
        "merchant_name_local": "東京ばな奈",
        "country_code": "JP",
        "country_name": "Japan",
        "category": "Souvenir & Confectionery",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 80.0,
        "aov_band_hkd": "$150-$600",
        "strategic_importance": "Default airport/station gift purchase prior to departing Japan."
    },

    # -------------------------------------------------------------------------
    # SOUTH KOREA (KR) - K-Beauty, Fashion & High-Street Retail
    # -------------------------------------------------------------------------
    {
        "merchant_name": "Olive Young",
        "merchant_name_local": "올리브영",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Cosmetics & Skincare",
        "ubiquity_tier_score": 100.0,  # Tier 1: 1,300+ stores across KR
        "hk_search_baseline": 95.0,
        "aov_band_hkd": "$300-$2,000",
        "strategic_importance": "Primary retail spend anchor in Korea for HK visitors; high basket volume."
    },
    {
        "merchant_name": "The Hyundai Seoul",
        "merchant_name_local": "더현대 서울",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Modern Lifestyle Mall",
        "ubiquity_tier_score": 40.0,   # Destination single flagship
        "hk_search_baseline": 90.0,
        "aov_band_hkd": "$800-$6,000",
        "strategic_importance": "Top experiential shopping destination in Seoul for Gen Z and Millennials."
    },
    {
        "merchant_name": "Shinsegae Department Store",
        "merchant_name_local": "신세계백화점",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Luxury Department Store",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 75.0,
        "aov_band_hkd": "$1,500-$15,000",
        "strategic_importance": "Major duty-free and luxury flagship destination in Myeongdong and Gangnam."
    },
    {
        "merchant_name": "Lotte Duty Free",
        "merchant_name_local": "롯데면세점",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Duty Free Retailing",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 70.0,
        "aov_band_hkd": "$1,000-$10,000",
        "strategic_importance": "High-volume cosmetic and luxury travel retail hub."
    },
    {
        "merchant_name": "Gentle Monster Flagship",
        "merchant_name_local": "젠틀몬스터",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Eyewear & Designer",
        "ubiquity_tier_score": 40.0,
        "hk_search_baseline": 85.0,
        "aov_band_hkd": "$1,800-$3,500",
        "strategic_importance": "Strong brand affinity among HK trendsetters; high-margin physical store purchases."
    },
    {
        "merchant_name": "Musinsa Standard",
        "merchant_name_local": "무신사 스탠다드",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Apparel & Fast Fashion",
        "ubiquity_tier_score": 40.0,
        "hk_search_baseline": 75.0,
        "aov_band_hkd": "$300-$1,500",
        "strategic_importance": "Rapidly growing K-fashion destination in Hongdae, Seongsu, and Gangnam."
    },
    {
        "merchant_name": "Tamburins",
        "merchant_name_local": "탬버린즈",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Fragrance & Lifestyle",
        "ubiquity_tier_score": 40.0,
        "hk_search_baseline": 80.0,
        "aov_band_hkd": "$400-$1,800",
        "strategic_importance": "Cult fragrance brand with high gift basket conversion."
    },
    {
        "merchant_name": "Daiso (Korea)",
        "merchant_name_local": "다이소",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Value Retailing & Mart",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 70.0,
        "aov_band_hkd": "$100-$500",
        "strategic_importance": "Viral budget cosmetic lines driving extreme daily footfall."
    },
    {
        "merchant_name": "EMart",
        "merchant_name_local": "이마트",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Hypermarket Mart",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 65.0,
        "aov_band_hkd": "$400-$2,000",
        "strategic_importance": "Bulk packaged food, snacks, and Korean grocery souvenirs."
    },
    {
        "merchant_name": "Ader Error",
        "merchant_name_local": "아더에러",
        "country_code": "KR",
        "country_name": "South Korea",
        "category": "Streetwear & Designer",
        "ubiquity_tier_score": 40.0,
        "hk_search_baseline": 65.0,
        "aov_band_hkd": "$1,000-$4,000",
        "strategic_importance": "Niche designer streetwear with strong youth demographic appeal."
    },

    # -------------------------------------------------------------------------
    # TAIWAN (TW) - Short-Haul Weekend Travel, Gourmet & Department Stores
    # -------------------------------------------------------------------------
    {
        "merchant_name": "Carrefour (Taiwan)",
        "merchant_name_local": "家樂福",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Hypermarket & Souvenirs",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 85.0,
        "aov_band_hkd": "$300-$1,500",
        "strategic_importance": "The primary retail mart in Ximending for packaged food and souvenirs."
    },
    {
        "merchant_name": "Shin Kong Mitsukoshi",
        "merchant_name_local": "新光三越",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Department Store",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 80.0,
        "aov_band_hkd": "$800-$5,000",
        "strategic_importance": "Leading department store chain across Taipei, Taichung, and Tainan."
    },
    {
        "merchant_name": "Eslite Spectrum",
        "merchant_name_local": "誠品生活",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Bookstore & Cultural Mall",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 85.0,
        "aov_band_hkd": "$300-$2,000",
        "strategic_importance": "Major cultural retail anchor with strong lifestyle appeal to HK travelers."
    },
    {
        "merchant_name": "POYA",
        "merchant_name_local": "寶雅",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Beauty & Daily Mart",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 70.0,
        "aov_band_hkd": "$200-$800",
        "strategic_importance": "Widespread local beauty and lifestyle drugstore network."
    },
    {
        "merchant_name": "SOGO (Taiwan)",
        "merchant_name_local": "遠東SOGO",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Department Store",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 70.0,
        "aov_band_hkd": "$800-$6,000",
        "strategic_importance": "Established retail hub in central Taipei transit nodes (Zhongxiao Fuxing)."
    },
    {
        "merchant_name": "Chia Te Bakery",
        "merchant_name_local": "佳德糕餅",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Confectionery & Bakery",
        "ubiquity_tier_score": 40.0,   # Single flagship, high queue density
        "hk_search_baseline": 90.0,
        "aov_band_hkd": "$300-$1,200",
        "strategic_importance": "Iconic pineapple cake bakery with high volume from HK tourists."
    },
    {
        "merchant_name": "Cosmed",
        "merchant_name_local": "康是美",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Pharmacy & Skincare",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 65.0,
        "aov_band_hkd": "$150-$700",
        "strategic_importance": "Ubiquitous drugstore presence throughout Taiwan."
    },
    {
        "merchant_name": "Far Eastern Department Store",
        "merchant_name_local": "遠東百貨",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Department Store",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 60.0,
        "aov_band_hkd": "$600-$4,000",
        "strategic_importance": "Major regional retail presence including Xinyi A13."
    },
    {
        "merchant_name": "Sugar & Spice",
        "merchant_name_local": "糖村",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Confectionery Souvenirs",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 75.0,
        "aov_band_hkd": "$200-$800",
        "strategic_importance": "Top-tier French nougat gift purchases."
    },
    {
        "merchant_name": "Breeze Center",
        "merchant_name_local": "微風廣場",
        "country_code": "TW",
        "country_name": "Taiwan",
        "category": "Luxury Shopping Mall",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 65.0,
        "aov_band_hkd": "$1,000-$10,000",
        "strategic_importance": "Luxury fashion and gourmet food halls in Taipei's Xinyi district."
    },

    # -------------------------------------------------------------------------
    # THAILAND (TH) - Hypermarkets, Malls & Lifestyle Wellness
    # -------------------------------------------------------------------------
    {
        "merchant_name": "Big C Supercenter",
        "merchant_name_local": "บิ๊กซี",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Hypermarket & Souvenirs",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 95.0,
        "aov_band_hkd": "$300-$1,800",
        "strategic_importance": "The default souvenir and snack haul mart (Ratchadamri flagship)."
    },
    {
        "merchant_name": "Siam Paragon",
        "merchant_name_local": "สยามพารากอน",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Luxury Megamall",
        "ubiquity_tier_score": 40.0,   # Destination flagship mall
        "hk_search_baseline": 90.0,
        "aov_band_hkd": "$800-$15,000",
        "strategic_importance": "Centerpiece of Bangkok retail with high tourist credit volume."
    },
    {
        "merchant_name": "CentralWorld",
        "merchant_name_local": "เซ็นทรัลเวิลด์",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Lifestyle Megamall",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 85.0,
        "aov_band_hkd": "$500-$5,000",
        "strategic_importance": "Massive lifestyle mall complex with broad food and retail options."
    },
    {
        "merchant_name": "ICONSIAM",
        "merchant_name_local": "ไอคอนสยาม",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Riverside Megamall & SookSiam",
        "ubiquity_tier_score": 40.0,
        "hk_search_baseline": 90.0,
        "aov_band_hkd": "$400-$6,000",
        "strategic_importance": "Major tourist magnet combining indoor floating market with luxury wings."
    },
    {
        "merchant_name": "Gourmet Market",
        "merchant_name_local": "กูร์เมต์ มาร์เก็ต",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Premium Supermarket",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 75.0,
        "aov_band_hkd": "$300-$1,500",
        "strategic_importance": "Affluent grocery purchases inside Siam Paragon and EmQuartier."
    },
    {
        "merchant_name": "Eveandboy",
        "merchant_name_local": "อีฟแอนด์บอย",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Beauty & Multi-brand Cosmetics",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 70.0,
        "aov_band_hkd": "$200-$1,000",
        "strategic_importance": "Fast-growing Thai beauty retailer attracting significant youth tourism spend."
    },
    {
        "merchant_name": "Karmakamet",
        "merchant_name_local": "คาโมคาเมท",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Aromatherapy & Lifestyle",
        "ubiquity_tier_score": 40.0,
        "hk_search_baseline": 75.0,
        "aov_band_hkd": "$400-$1,800",
        "strategic_importance": "Prestige aromatic and home fragrance brand favored by HK visitors."
    },
    {
        "merchant_name": "Lotus's (Thailand)",
        "merchant_name_local": "โลตัส",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Hypermarket Mart",
        "ubiquity_tier_score": 100.0,
        "hk_search_baseline": 65.0,
        "aov_band_hkd": "$250-$1,200",
        "strategic_importance": "Large national hypermarket network with wide geographical reach."
    },
    {
        "merchant_name": "Let's Relax Spa",
        "merchant_name_local": "เล็ทส์ รีแลกซ์ สปา",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Wellness & Massage Chain",
        "ubiquity_tier_score": 70.0,
        "hk_search_baseline": 80.0,
        "aov_band_hkd": "$300-$1,500",
        "strategic_importance": "Well-known boutique spa chain with consistent cross-branch card acceptance."
    },
    {
        "merchant_name": "EmQuartier / EmSphere",
        "merchant_name_local": "เอ็มควอเทียร์",
        "country_code": "TH",
        "country_name": "Thailand",
        "category": "Modern Lifestyle Hub",
        "ubiquity_tier_score": 40.0,
        "hk_search_baseline": 80.0,
        "aov_band_hkd": "$600-$6,000",
        "strategic_importance": "Prime shopping district in Sukhumvit catering to trendy international spenders."
    }
]


# =============================================================================
# 2. SCORING & PIPELINE EXECUTION
# =============================================================================

def calculate_overseas_affinity(search_baseline: float, ubiquity_tier: float) -> float:
    """
    Computes S_Affinity for cross-border travel merchants.
    50% weight on Hong Kong traveler search salience,
    50% weight on physical ubiquity and branch accessibility.
    """
    raw_affinity = (0.50 * search_baseline) + (0.50 * ubiquity_tier)
    return round(raw_affinity, 2)


def main():
    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - DAY 11: CROSS-BORDER OUTBOUND TRAVEL ROSTER")
    print("=" * 80)

    records = []
    for item in TRAVEL_SEEDS:
        affinity = calculate_overseas_affinity(
            search_baseline=item["hk_search_baseline"],
            ubiquity_tier=item["ubiquity_tier_score"]
        )

        records.append({
            "merchant_name": item["merchant_name"],
            "merchant_name_local": item["merchant_name_local"],
            "country_code": item["country_code"],
            "country_name": item["country_name"],
            "category": item["category"],
            "ubiquity_tier_score": item["ubiquity_tier_score"],
            "hk_search_baseline": item["hk_search_baseline"],
            "s_affinity_score": affinity,
            "aov_band_hkd": item["aov_band_hkd"],
            "strategic_importance": item["strategic_importance"]
        })

    df = pd.DataFrame(records)
    # Sort by country and then S_Affinity descending
    df = df.sort_values(by=["country_code", "s_affinity_score"], ascending=[True, False]).reset_index(drop=True)

    os.makedirs("data", exist_ok=True)
    output_path = "data/overseas_travel_roster.csv"
    df.to_csv(output_path, index=False)

    print(f"[+] SUCCESS: Processed {len(df)} overseas travel merchants across 4 corridors.")
    print(f"[+] Output saved to: '{output_path}'\n")

    # Corridor Breakdown Summary
    summary = df.groupby("country_name")["s_affinity_score"].agg(["count", "mean", "max"]).reset_index()
    summary.columns = ["Corridor", "Merchant Count", "Avg S_Affinity", "Top S_Affinity"]
    print("--- CORRIDOR PERFORMANCE SUMMARY ---")
    print(summary.to_string(index=False))

    print("\n--- TOP 2 CANDIDATES PER CORRIDOR ---")
    top_per_corridor = df.groupby("country_name").head(2)[
        ["country_name", "merchant_name", "category", "s_affinity_score"]
    ]
    print(top_per_corridor.to_string(index=False))


if __name__ == "__main__":
    main()