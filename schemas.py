# schemas.py
"""
Data contract models for the HSBC Red Card Competitor Intelligence Engine.
Defines the schema for Firecrawl LLM-based extraction and internal analytics.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class DesignatedMerchant(BaseModel):
    """
    Represents an individual designated merchant and its specific rebate rules.
    """
    merchant_name: str = Field(
        ...,
        description="Standard English brand or store name (e.g., 'Uniqlo', 'Bakehouse', 'Sushiro', 'Decathlon')"
    )
    merchant_name_zh: Optional[str] = Field(
        None,
        description="Traditional Chinese brand name if listed on HK portal (e.g., '壽司郎', '大快活')"
    )
    category: str = Field(
        ...,
        description="Standard category: Dining, Cafe/Bakery, Fashion/Retail, Travel, Supermarket, Entertainment, or Electronics"
    )
    rebate_percentage: float = Field(
        ...,
        description="Promotional rebate or cashback percentage as a float (e.g., enter 5.0 for 5%, 8.0 for 8%)"
    )
    monthly_cap_hkd: Optional[float] = Field(
        None,
        description="Monthly rebate cap or monthly eligible spend ceiling in HKD (e.g., 1000.0). Null if uncapped"
    )
    min_spend_requirement_hkd: Optional[float] = Field(
        None,
        description="Minimum total card spend required in the statement cycle to trigger this rate (e.g., 5000.0)"
    )
    eligibility_clause: Optional[str] = Field(
        None,
        description="Key spend conditions (e.g., 'Contactless / Mobile payment only', 'Online checkout only')"
    )


class CompetitorCardPromotion(BaseModel):
    """
    Represents a competitor credit card's promotional package and designated merchant roster.
    """
    bank_name: str = Field(
        ...,
        description="Name of the issuing bank (e.g., 'Hang Seng Bank', 'BOC Hong Kong', 'Mox Bank')"
    )
    card_name: str = Field(
        ...,
        description="Official card product name (e.g., 'MMPOWER World Mastercard', 'Cheers Card', 'sim Credit Card')"
    )
    promotional_period: Optional[str] = Field(
        None,
        description="Validity window of the promotion (e.g., 'Valid until 31 Dec 2026')"
    )
    designated_merchants: List[DesignatedMerchant] = Field(
        default_factory=list,
        description="List of all designated merchants offering elevated cashback/rewards for this card"
    )


    # Append to schemas.py
from typing import List, Optional
from pydantic import BaseModel, Field

class DiningPulseMerchant(BaseModel):
    merchant_name: str = Field(description="Name of restaurant, bakery, or cafe chain (e.g., Bakehouse, Sushiro, Hashtag B)")
    merchant_name_zh: Optional[str] = Field(None, description="Traditional Chinese name (e.g., 壽司郎)")
    primary_district: Optional[str] = Field(None, description="Key district presence (e.g., Central, Causeway Bay, TST)")
    category_subtype: Optional[str] = Field(None, description="Format (Bakery/Cafe, Fast Casual, Japanese, Hotpot)")
    price_band_hkd: Optional[str] = Field(None, description="Average spend per head (e.g., Below $50, $51-$100, $101-$200)")
    approx_bookmarks: Optional[int] = Field(0, description="Total bookmark count representing saved intent")
    branch_count_est: Optional[int] = Field(1, description="Estimated number of operational branches in Hong Kong")


class DiningPulseCollection(BaseModel):
    collection_title: str = Field(description="Title of curated food or lifestyle ranking collection")
    merchants: List[DiningPulseMerchant] = Field(default_factory=list, description="List of trending dining merchants")