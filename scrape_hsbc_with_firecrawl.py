# scrape_hsbc_with_firecrawl.py
"""
Day 12: Pure Automated HSBC Internal Portfolio Harvester via Firecrawl.

PURPOSE:
--------
Scrapes live HSBC Hong Kong credit card product pages strictly via Firecrawl.
Extracts every designated, featured, and partner merchant mentioned across all 5 cards.
Removes arbitrary 'tier' labels; records the exact merchant-specific reward in 'description'.

Outputs: data/hsbc_internal_portfolio.csv
"""

import os
from typing import Any, Dict, List, Optional
import pandas as pd
from pydantic import BaseModel, Field

# -----------------------------------------------------------------------------
# 0. LOAD ENVIRONMENT VARIABLES FROM .env
# -----------------------------------------------------------------------------
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip().strip("'\"")

# -----------------------------------------------------------------------------
# 1. DEFINE EXTRACTION SCHEMAS (Pydantic - NO 'tier' FIELD)
# -----------------------------------------------------------------------------
class MerchantItem(BaseModel):
    merchant_name: str = Field(
        description="Exact English brand or merchant name mentioned on the page (e.g. Sushiro, TamJai, McDonald's, Bakehouse, PARKnSHOP, Cathay Pacific, Mannings, etc.)"
    )
    merchant_name_zh: Optional[str] = Field(
        default="", 
        description="Traditional Chinese merchant name if displayed alongside the brand (e.g. 壽司郎, 百佳, 萬寧, 麥當勞)"
    )
    category: str = Field(
        description="Merchant retail sector (e.g. Dining, Fast Food, Supermarket, Fast Fashion, Electronics, Travel, Aviation, Health & Beauty)"
    )
    benefit_summary: str = Field(
        description="Exact merchant-specific offer or reward description from the page (e.g. '8% RewardCash on first HK$1,250', 'Earn up to $30 in RewardCash with stamps', 'Member day 8% discount', 'HK$2 per mile')"
    )


class CardPartnershipExtract(BaseModel):
    merchants: List[MerchantItem] = Field(
        description="Comprehensive list of ALL individual merchants, retail brands, restaurants, and partners mentioned anywhere on the page"
    )


# -----------------------------------------------------------------------------
# 2. TARGET HSBC PORTALS CONFIGURATION
# -----------------------------------------------------------------------------
PORTAL_CONFIGS = [
    {
        "card_product": "HSBC_RED_INCUMBENT",
        "url": "https://www.hsbc.com.hk/credit-cards/products/red/",
        "conflict_level": "INCUMBENT_AUDIT",
        "prompt": (
            "Exhaustively extract EVERY SINGLE merchant, restaurant, fast food chain, bakery, brand, and retail partner "
            "mentioned anywhere on this page, including in hero banners, designated merchant sections, stamp promotions, "
            "always-on categories, bullet points, accordions, and terms and conditions. "
            "Look for brands like Sushiro, TamJai, TamJai SamGor, McDonald's, HK Express, Bakehouse, GU, Decathlon, NAMCO, "
            "and any other specific merchant names offering RewardCash perks, stamps, or discounts. "
            "Accurately capture their specific benefit in benefit_summary without assuming all merchants earn 8%."
        )
    },
    {
        "card_product": "HSBC_EASY",
        "url": "https://www.hsbc.com.hk/credit-cards/products/visa-platinum/",
        "conflict_level": "HARD_BLOCK",
        "prompt": (
            "Extract EVERY partner merchant, supermarket, pharmacy, electronics store, and retail brand offering "
            "MoneyBack points, member day discounts, or rebates mentioned on this page. "
            "Include PARKnSHOP, Watsons, Fortress, Watson's Wine, and any other mentioned retail brands. "
            "Capture their exact perk in benefit_summary."
        )
    },
    {
        "card_product": "HSBC_EVERYMILE",
        "url": "https://www.hsbc.com.hk/credit-cards/products/everymile/",
        "conflict_level": "HARD_BLOCK",
        "prompt": (
            "Extract ALL designated everyday merchants, airlines, travel platforms, coffee shops, ride-hailing services, "
            "and fuel stations mentioned for the HK$2 per mile or travel reward programs on this page. "
            "Look for Cathay Pacific, HK Express, Starbucks, Shell, Klook, Agoda, and all other named partners. "
            "Capture the exact spend rate in benefit_summary."
        )
    },
    {
        "card_product": "HSBC_VISA_SIGNATURE",
        "url": "https://www.hsbc.com.hk/credit-cards/products/visa-signature/",
        "conflict_level": "SOFT_VS_POOL",
        "prompt": (
            "Extract all featured merchant names, department stores, retail chains, and dining partners "
            "mentioned on this page under Red Hot Rewards of Your Choice, promotional offers, or dining privileges "
            "(e.g., Mannings, SOGO, cinema chains, hotel restaurants)."
        )
    },
    {
        "card_product": "HSBC_PREMIER",
        "url": "https://www.hsbc.com.hk/credit-cards/products/premier-mastercard/",
        "conflict_level": "HARD_BLOCK",
        "prompt": (
            "Extract all luxury hotel dining partners, fine dining restaurants, VIP airport lounge partners, "
            "golf clubs, and luxury brands explicitly mentioned for exclusive cardholder privileges on this page."
        )
    }
]


# -----------------------------------------------------------------------------
# 3. EXTRACTION LOGIC
# -----------------------------------------------------------------------------
def run_firecrawl_harvester():
    print("=" * 80)
    print("HSBC RED MERCHANT RADAR - DAY 12: PURE LIVE FIRECRAWL HARVESTER")
    print("=" * 80)

    api_key = os.getenv("FIRECRAWL_API_KEY")
    if not api_key:
        print("[-] FATAL: FIRECRAWL_API_KEY is not set in your environment or .env file.")
        print("[-] Please ensure your .env contains: FIRECRAWL_API_KEY=fc-...")
        return

    print(f"[+] Loaded FIRECRAWL_API_KEY: {api_key[:6]}...{api_key[-4:]}")

    try:
        from firecrawl import Firecrawl
        app = Firecrawl(api_key=api_key)
    except (ImportError, AttributeError):
        from firecrawl import FirecrawlApp
        app = FirecrawlApp(api_key=api_key)

    all_extracted_records: List[Dict[str, Any]] = []

    scrape_fn = getattr(app, "scrape", getattr(app, "scrape_url", None))
    if scrape_fn is None:
        raise AttributeError("[-] Unable to find scrape method on the Firecrawl client instance.")

    schema = CardPartnershipExtract.model_json_schema()

    for cfg in PORTAL_CONFIGS:
        card = cfg["card_product"]
        url = cfg["url"]
        print(f"\n[*] Crawling & Extracting: {card}")
        print(f"    URL: {url}")

        try:
            try:
                # Modern v2 SDK syntax
                response = scrape_fn(
                    url,
                    formats=[{
                        "type": "json",
                        "prompt": cfg["prompt"],
                        "schema": schema
                    }]
                )
            except (TypeError, ValueError):
                # Fallback syntax
                response = scrape_fn(
                    url,
                    extract={
                        "prompt": cfg["prompt"],
                        "schema": schema
                    }
                )

            # Unpack response
            extracted_json = None
            if hasattr(response, "extract") and response.extract:
                extracted_json = response.extract
            elif hasattr(response, "json") and response.json:
                extracted_json = response.json
            elif isinstance(response, dict):
                extracted_json = response.get("extract") or response.get("json") or response

            merchants = []
            if isinstance(extracted_json, dict):
                merchants = extracted_json.get("merchants", [])
            elif isinstance(extracted_json, list):
                merchants = extracted_json

            print(f"    [+] Extracted {len(merchants)} merchants from {card}.")

            for m in merchants:
                if isinstance(m, dict):
                    name_en = str(m.get("merchant_name", "")).strip()
                    name_zh = str(m.get("merchant_name_zh", "")).strip()
                    category = str(m.get("category", "")).strip()
                    desc = str(m.get("benefit_summary", "")).strip()
                else:
                    name_en = str(getattr(m, "merchant_name", "")).strip()
                    name_zh = str(getattr(m, "merchant_name_zh", "")).strip()
                    category = str(getattr(m, "category", "")).strip()
                    desc = str(getattr(m, "benefit_summary", "")).strip()

                if not name_en:
                    continue

                all_extracted_records.append({
                    "card_product": card,
                    "merchant_name": name_en,
                    "merchant_name_zh": name_zh,
                    "category": category,
                    "conflict_level": cfg["conflict_level"],
                    "description": desc,
                    "source_verified": "LIVE_FIRECRAWL_EXTRACTION"
                })

        except Exception as e:
            print(f"    [!] Error during extraction for {card}: {e}")

    if not all_extracted_records:
        print("\n[-] No records were extracted. Check URL accessibility or API credit limits.")
        return

    df = pd.DataFrame(all_extracted_records)
    # Deduplicate by card and merchant
    df = df.drop_duplicates(subset=["card_product", "merchant_name"]).reset_index(drop=True)

    os.makedirs("data", exist_ok=True)
    out_path = "data/hsbc_internal_portfolio.csv"
    df.to_csv(out_path, index=False)

    print("\n" + "=" * 80)
    print(f"[+] SUCCESS: Compiled {len(df)} internal HSBC merchant records via live scraping.")
    print(f"[+] Output saved directly to: '{out_path}'")
    print("=" * 80)

    summary = df.groupby(["card_product", "conflict_level"])["merchant_name"].count().reset_index()
    summary.columns = ["Card Product", "Conflict Level", "Scraped Merchant Count"]
    print("\n--- SCRAPED PORTFOLIO DISTRIBUTION ---")
    print(summary.to_string(index=False))

    print("\n--- SAMPLE SCRAPED MERCHANTS & ACCURATE DESCRIPTIONS ---")
    print(df[["card_product", "merchant_name", "category", "description"]].head(12).to_string(index=False))


if __name__ == "__main__":
    run_firecrawl_harvester()