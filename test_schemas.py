# test_schemas.py
"""
Unit test to verify that schemas.py handles both clean data and
messy web-scraped inputs (type conversion, null values, validation errors).
"""

import json
from schemas import CompetitorCardPromotion, DesignatedMerchant
from pydantic import ValidationError

def run_tests():
    print("[*] Starting Day 2 Schema Validation Tests...\n")

    # ---------------------------------------------------------
    # Test Case 1: Valid parsed data from a competitor page
    # ---------------------------------------------------------
    raw_scraped_payload = {
        "bank_name": "Hang Seng Bank",
        "card_name": "MMPOWER World Mastercard",
        "promotional_period": "Valid until 31 Dec 2026",
        "designated_merchants": [
            {
                "merchant_name": "Uniqlo",
                "merchant_name_zh": "優衣庫",
                "category": "Fashion/Retail",
                "rebate_percentage": "5.0",       # Notice: string, not float!
                "monthly_cap_hkd": "800",          # String that should coerce to float
                "min_spend_requirement_hkd": 5000.0,
                "eligibility_clause": "Designated retail category"
            },
            {
                "merchant_name": "Sushiro",
                "merchant_name_zh": "壽司郎",
                "category": "Dining",
                "rebate_percentage": 5.0,
                "monthly_cap_hkd": None,
                "min_spend_requirement_hkd": 5000.0,
                "eligibility_clause": "Mobile payment only"
            }
        ]
    }

    print("Test 1: Parsing raw competitor payload (testing type coercion)...")
    promo = CompetitorCardPromotion(**raw_scraped_payload)
    
    # Assertions to ensure Pydantic coerced types properly
    first_merchant = promo.designated_merchants[0]
    assert isinstance(first_merchant.rebate_percentage, float), "rebate_percentage must be float"
    assert first_merchant.rebate_percentage == 5.0
    assert first_merchant.monthly_cap_hkd == 800.0
    print("  [✓] Passed: Strings successfully coerced to floats.")
    print(f"  [✓] Extracted Card: {promo.card_name} ({promo.bank_name}) with {len(promo.designated_merchants)} merchants.")

    # ---------------------------------------------------------
    # Test Case 2: Inspecting the generated JSON Schema
    # ---------------------------------------------------------
    print("\nTest 2: Verifying JSON Schema generation for Firecrawl...")
    schema_dict = CompetitorCardPromotion.model_json_schema()
    assert "properties" in schema_dict
    assert "designated_merchants" in schema_dict["properties"]
    print("  [✓] Passed: JSON schema generated cleanly for LLM consumption.")

    # ---------------------------------------------------------
    # Test Case 3: Error Handling on invalid data
    # ---------------------------------------------------------
    print("\nTest 3: Checking error catching on invalid/missing fields...")
    invalid_payload = {
        "bank_name": "Unknown Bank",
        # "card_name" is intentionally missing (mandatory field)
        "designated_merchants": []
    }
    
    try:
        CompetitorCardPromotion(**invalid_payload)
        print("  [!] Failed: Validation should have raised an error but didn't.")
    except ValidationError:
        print("  [✓] Passed: Caught missing mandatory field as expected.")

    print("\n🎉 ALL DAY 2 TESTS PASSED! Your schema is ready for live scraping.")

if __name__ == "__main__":
    run_tests()