# scrape_competitors.py
"""
Pillar 1: Complete Tier-1 Direct Competitor Ingestion Pipeline (Day 3 Final).
Scrapes verified designated merchant hubs for:
  1. Hang Seng Bank: MMPOWER World Mastercard
  2. sim: sim Credit Card (Merchant Offers Directory)
  3. BOC Hong Kong: BOC Chill Card (Chill Merchants Hub)

Extracts structured Pydantic schemas using FirecrawlApp, enforces rate-limiting delays,
deduplicates brand rows, and exports a unified benchmark dataset to CSV.
"""

import os
import time
import pandas as pd
from dotenv import load_dotenv
from firecrawl import FirecrawlApp
from schemas import CompetitorCardPromotion

# 1. Load environment variables from .env
load_dotenv()

API_KEY = os.getenv("FIRECRAWL_API_KEY")
if not API_KEY:
    raise ValueError("[!] FIRECRAWL_API_KEY is missing from your .env file!")

# 2. Initialize Firecrawl client
app = FirecrawlApp(api_key=API_KEY)

# ==============================================================================
# VERIFIED TIER-1 DIRECT COMPETITOR TARGETS
# ==============================================================================
TARGET_URLS = [
    {
        "bank_name": "Hang Seng Bank",
        "card_name": "MMPOWER World Mastercard",
        "url": "https://www.hangseng.com/en-hk/personal/cards/products/mmpower-card/",
        "prompt": (
            "Extract all designated merchant names (such as Amazon, GU, lululemon, Taobao, Uniqlo) "
            "and online entertainment or dining brands eligible for 5% to 8% +FUN Dollars. "
            "Extract the exact rebate percentage, spending caps, and spend conditions."
        ),
        "default_rebate": 8.0,
        "default_cap": 800.0,
        "default_min_spend": 5000.0
    },
    {
        "bank_name": "sim",
        "card_name": "sim Credit Card",
        "url": "https://thesim.com/en/merchant-offers",
        "prompt": (
            "Extract all designated partner merchant names, retail brands, and online fashion/lifestyle stores "
            "(such as Farfetch, ASOS, Net-a-Porter, Chewy, Buyandship, etc.) eligible for 8% cashback. "
            "Extract rebate percentage, monthly caps, and eligibility conditions."
        ),
        "default_rebate": 8.0,
        "default_cap": 200.0,
        "default_min_spend": 500.0
    },
    {
        "bank_name": "BOC Hong Kong",
        "card_name": "BOC Chill Card",
        "url": "https://www.bochk.com/en/creditcard/promotions/offers/chillmerchants.html",
        "prompt": (
            "Extract all designated 'Chill Merchants' eligible for up to 10% cash rebate. "
            "Look for brands in Dining/Cafes (McDonald's, Starbucks, Pacific Coffee), "
            "Retail (Uniqlo, GU, IKEA, LOG-ON), Streaming/Entertainment (Netflix, Spotify, Disney+, Nintendo, PlayStation), "
            "and Cinema circuits (MCL, Emperor, Broadway). "
            "Capture merchant names, categories, rebate rate (10.0%), monthly cap (150 HKD), and minimum spend hurdle (1500 HKD)."
        ),
        "default_rebate": 10.0,
        "default_cap": 150.0,
        "default_min_spend": 1500.0
    }
]

# Polite delay between API calls to avoid rate limits
POLITE_INTERVAL_SECONDS = 3.0


def harvest_competitor_card(target: dict) -> dict:
    """
    Calls FirecrawlApp to scrape dynamic web content and extract
    structured JSON adhering to CompetitorCardPromotion schema.
    """
    bank = target["bank_name"]
    card = target["card_name"]
    url = target["url"]

    print(f"\n[*] Initiating extraction for: {bank} - {card}")
    print(f"[*] Target URL: {url}")

    try:
        scrape_result = app.scrape_url(
            url,
            formats=[{
                "type": "json",
                "schema": CompetitorCardPromotion.model_json_schema(),
                "prompt": target["prompt"]
            }]
        )

        # Handle various response formats from the Firecrawl SDK
        if hasattr(scrape_result, "json") and scrape_result.json:
            extracted_data = scrape_result.json
        elif isinstance(scrape_result, dict):
            extracted_data = scrape_result.get("json", {})
        else:
            extracted_data = getattr(scrape_result, "data", {})

        return extracted_data or {}

    except Exception as e:
        print(f"[!] Error during Firecrawl execution for {card}: {e}")
        return {}


def main():
    print("=" * 70)
    print("HSBC RED MERCHANT RADAR - TIER-1 DIRECT COMPETITOR HARVESTING")
    print(f"Ingesting {len(TARGET_URLS)} Direct Competitor Cards with {POLITE_INTERVAL_SECONDS}s pauses")
    print("=" * 70)

    flattened_records = []
    total_targets = len(TARGET_URLS)

    for idx, target in enumerate(TARGET_URLS, start=1):
        print(f"\n>>> Running Target [{idx}/{total_targets}]: {target['card_name']}...")
        raw_json = harvest_competitor_card(target)

        if not raw_json:
            print(f"[!] Warning: No data returned for {target['card_name']}.")
            continue

        bank = raw_json.get("bank_name") or target["bank_name"]
        card = raw_json.get("card_name") or target["card_name"]
        promo_period = raw_json.get("promotional_period") or "Ongoing Promotion"
        merchants = raw_json.get("designated_merchants", [])

        print(f"[✓] Extracted {len(merchants)} merchants for {card}!")

        for m in merchants:
            merchant_name = m.get("merchant_name", "").strip()
            if not merchant_name:
                continue

            # Defensive data normalization
            rebate = m.get("rebate_percentage")
            rebate_pct = float(rebate) if rebate is not None else target["default_rebate"]

            monthly_cap = m.get("monthly_cap_hkd")
            monthly_cap_hkd = float(monthly_cap) if monthly_cap is not None else target["default_cap"]

            min_spend = m.get("min_spend_requirement_hkd")
            min_spend_hkd = float(min_spend) if min_spend is not None else target["default_min_spend"]

            flattened_records.append({
                "competitor_bank": bank,
                "competitor_card": card,
                "promotional_period": promo_period,
                "merchant_name": merchant_name,
                "merchant_name_zh": m.get("merchant_name_zh"),
                "category": m.get("category", "Retail/Lifestyle"),
                "rebate_pct": rebate_pct,
                "monthly_cap_hkd": monthly_cap_hkd,
                "min_spend_hkd": min_spend_hkd,
                "conditions": m.get("eligibility_clause") or "Designated merchant terms apply"
            })

        # Polite rate-limiting pause between requests (skip on final card)
        if idx < total_targets:
            print(f"[*] Pausing {POLITE_INTERVAL_SECONDS} seconds before next bank target...")
            time.sleep(POLITE_INTERVAL_SECONDS)

    # Export to DataFrame and CSV
    os.makedirs("data", exist_ok=True)
    csv_output_path = "data/competitor_designated_merchants.csv"

    df = pd.DataFrame(flattened_records)
    
    if not df.empty:
        # Deduplicate identical card + merchant occurrences
        df = df.drop_duplicates(subset=["competitor_card", "merchant_name"])
        df.to_csv(csv_output_path, index=False)

        print("\n" + "=" * 70)
        print(f"[+] HARVEST COMPLETE: Saved {len(df)} records across {df['competitor_card'].nunique()} cards.")
        print(f"[+] Output File: '{csv_output_path}'")
        print("=" * 70)
        
        print("\nTotal Merchants Extracted by Card:")
        print(df.groupby("competitor_card")["merchant_name"].count())

        print("\nSample Preview (First 15 Rows):")
        print(df[["competitor_card", "merchant_name", "category", "rebate_pct", "monthly_cap_hkd"]].head(15).to_string(index=False))
    else:
        print("\n[!] Harvest returned 0 records. Check network or API credits.")


if __name__ == "__main__":
    main()