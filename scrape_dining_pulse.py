# scrape_dining_pulse.py
"""
Pillar 2A: High-Frequency Dining & F&B Consumer Pulse Ingestion.
Harvests 16-22 high-velocity dining chains, viral bakeries, and beverage staples
across Hong Kong for S_Affinity baseline calculation.
"""

import os
from typing import Any, Dict
import pandas as pd
from dotenv import load_dotenv
from firecrawl import FirecrawlApp
from schemas import DiningPulseCollection

load_dotenv()

API_KEY = os.getenv("FIRECRAWL_API_KEY")
if not API_KEY:
    raise ValueError("[!] FIRECRAWL_API_KEY is missing from your .env file!")

app = FirecrawlApp(api_key=API_KEY)

# ==============================================================================
# 2 CURATED TARGET HUBS: MARQUEE DINING + ICONIC URBAN CASUAL/CAFES
# ==============================================================================
DINING_TARGETS = [
    {
        "name": "Hong Kong Marquee Dining & Viral Chains",
        "url": "https://www.openrice.com/en/hongkong/restaurants?tabIndex=0&sortBy=mostBookmarked",
        "prompt": (
            "Extract 10-12 top-tier, popular, high-traffic restaurant chains, viral bakeries, and cafes in Hong Kong "
            "(e.g., Bakehouse, Sushiro, Haidilao, Hashtag B, % Arabica, Shake Shack, Torikizoku, TamJai, "
            "Dazzling Cafe, The Matcha Tokyo). "
            "For each merchant: "
            "- merchant_name: English name "
            "- merchant_name_zh: Traditional Chinese name if available "
            "- primary_district: Key district (Central, TST, Causeway Bay, Mong Kok) "
            "- category_subtype: Format (Bakery/Cafe, Japanese, Hotpot, Fast Casual) "
            "- price_band_hkd: Average spend (Below $50, $51-$100, $101-$200) "
            "- approx_bookmarks: Total bookmarks/saves (5,000 to 50,000+) "
            "- branch_count_est: Number of physical store branches in HK (1 to 25)"
        )
    },
    {
        "name": "Hong Kong High-Frequency Coffee, Beverage & Casual Staples",
        "url": "https://www.openrice.com/en/hongkong/restaurants?cuisineId=2000&sortBy=mostBookmarked",
        "prompt": (
            "Extract 10-12 high-frequency dining staples, popular dessert/cafe brands, and fast-casual chains "
            "(e.g., Matchali, Cupping Room, Fineprint, Tai Cheong Bakery, Kam Wah Cafe, Australia Dairy Company, "
            "Yat Lok Roast Goose, Sing Heung Yuen, Genki Sushi, Gyu-Kaku). "
            "For each merchant: "
            "- merchant_name: English name "
            "- merchant_name_zh: Traditional Chinese name if available "
            "- primary_district: Key district "
            "- category_subtype: Format (Bakery/Cafe, Local Cha Chaan Teng, Japanese, Fast Casual) "
            "- price_band_hkd: Average spend "
            "- approx_bookmarks: Total bookmarks/saves "
            "- branch_count_est: Number of physical store branches in HK"
        )
    }
]


def harvest_dining_pulse(target: dict) -> Dict[str, Any]:
    print(f"\n[*] Harvesting Dining Footfall Hub: {target['name']}")
    print(f"[*] Target URL: {target['url']}")

    try:
        scrape_result = app.scrape_url(
            target["url"],
            formats=[{
                "type": "json",
                "schema": DiningPulseCollection.model_json_schema(),
                "prompt": target["prompt"]
            }]
        )

        if isinstance(scrape_result, dict):
            raw_json = scrape_result.get("json", scrape_result)
        elif hasattr(scrape_result, "json"):
            json_attr = getattr(scrape_result, "json")
            raw_json = json_attr() if callable(json_attr) else json_attr
        else:
            raw_json = getattr(scrape_result, "data", {})

        return raw_json if isinstance(raw_json, dict) else {}

    except Exception as e:
        print(f"[!] Error during harvest: {e}")
        return {}


def main():
    print("=" * 70)
    print("HSBC RED MERCHANT RADAR - PILLAR 2A: DINING CONSUMER DEMAND")
    print("=" * 70)

    records = []
    for target in DINING_TARGETS:
        result = harvest_dining_pulse(target)
        merchants = result.get("merchants", [])
        print(f"[✓] Extracted {len(merchants)} merchants from {target['name']}!")

        for m in merchants:
            name = m.get("merchant_name", "").strip()
            if not name:
                continue

            bookmarks = int(m.get("approx_bookmarks") or 10000)
            raw_branches = int(m.get("branch_count_est") or 1)
            branches = min(raw_branches, 25)

            # S_Affinity baseline calculation:
            # 60% bookmark demand (benchmarked to 40,000 saves)
            # 40% physical footprint (benchmarked to 15 branches)
            bookmark_component = min(100.0, (bookmarks / 40000.0) * 100.0)
            branch_component = min(100.0, (branches / 15.0) * 100.0)
            s_affinity = round(0.60 * bookmark_component + 0.40 * branch_component, 2)

            records.append({
                "merchant_name": name,
                "merchant_name_zh": m.get("merchant_name_zh"),
                "category": "Dining & Daily F&B",
                "subtype": m.get("category_subtype") or "Dining",
                "district": m.get("primary_district") or "Hong Kong",
                "price_band": m.get("price_band_hkd") or "$51-$100",
                "approx_bookmarks": bookmarks,
                "branch_count_est": branches,
                "s_affinity_score": s_affinity
            })

    os.makedirs("data", exist_ok=True)
    output_path = "data/dining_pulse_merchants.csv"

    df = pd.DataFrame(records)
    if not df.empty:
        # Deduplicate identical names across hubs
        df = df.drop_duplicates(subset=["merchant_name"])
        df.to_csv(output_path, index=False)

        # Set clean column display formatting
        pd.set_option("display.max_columns", None)
        pd.set_option("display.width", 1000)

        print("\n" + "=" * 70)
        print(f"[+] HARVEST COMPLETE: Saved {len(df)} marquee dining records to '{output_path}'")
        print("=" * 70)
        print("\nExtracted Brands with Computed S_Affinity:")
        print(df[["merchant_name", "subtype", "approx_bookmarks", "branch_count_est", "s_affinity_score"]].to_string(index=False))
    else:
        print("\n[!] No records extracted. Check connection or prompt parameters.")


if __name__ == "__main__":
    main()