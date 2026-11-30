# HSBC Red Merchant Radar — Detailed Technical Code Draft

## 1. Purpose and Scope

**HSBC Red Merchant Radar** is a Python-based merchant-partnership intelligence and decision-support project for Hong Kong. It combines live web extraction, curated merchant registries, Google Trends-style momentum signals, HSBC and competitor portfolio knowledge, SQLite storage, business scoring, liability modeling, and a Streamlit executive dashboard.

The repository is designed as a staged analytical pipeline rather than a conventional application with one public API. Most stages:

1. Extract or construct source records.
2. Export them to a CSV under `data/`.
3. Apply scoring or cross-matching logic.
4. Persist the result to `data/merchants.db`.
5. Feed the database or CSV artifacts into the next stage or the Streamlit UI.

This document is a draft/reference capture of the repository as currently implemented. It documents the intended formulas and also records implementation details, data contracts, dependencies, and operational caveats.

---

## 2. Repository Layout

| Path | Purpose |
|---|---|
| `app.py` | Streamlit decision console; reads three SQLite tables and presents rankings, travel, competitive-defense, and liability views. |
| `schemas.py` | Pydantic models for structured Firecrawl JSON extraction and LLM-facing JSON Schema generation. |
| `db_manager.py` | Initializes the base SQLite database and the competitor-promotion table. |
| `scrape_competitors.py` | Scrapes three competitor card programs and writes the competitor merchant CSV. |
| `sync_competitors_to_db.py` | Normalizes and upserts competitor CSV rows into SQLite. |
| `scrape_dining_pulse.py` | Scrapes dining/café hubs and calculates dining S-Affinity. |
| `scrape_hk_retail.py` | Builds a curated 30-brand domestic retail roster and calculates retail S-Affinity. |
| `events_radar.py` | Models Hong Kong events, time-to-event, operational routing, and event affinity. |
| `build_travel_roster.py` | Builds the 40-record overseas travel merchant roster for four corridors. |
| `scrape_hsbc_with_firecrawl.py` | Live-scrapes five HSBC card products and creates the internal partnership/portfolio conflict CSV. |
| `fetch_momentum_scores.py` | Loads domestic/travel/event candidates, calculates momentum, and creates unified momentum exports. |
| `sync_domestic_to_db.py` | Creates domestic pulse/event tables and links domestic entities to competitor offers. |
| `hsbc_portfolio_governance.py` | Checks candidates against the HSBC internal portfolio and calculates governance-adjusted priority. |
| `unify_database_schema.py` | Creates travel/governance tables and analytical SQLite views, then loads CSVs. |
| `generate_master_priority_scores.py` | Adds portfolio tiers and overall/tier ranks, then creates the master ranking table. |
| `calculate_liability_model.py` | Calculates reward liability, fee recovery, net cost, and effective cost percentages. |
| `test_schemas.py` | Standalone Pydantic schema validation checks. |
| `data/` | CSV intermediates/final datasets and `merchants.db`. |
| `.env` | Runtime secret storage for `FIRECRAWL_API_KEY`; ignored by Git. |
| `.gitignore` | Excludes the virtual environment, `.env`, SQLite3 extensions, and caches. |

The repository contains a `venv/` directory in the local workspace, but it is excluded from Git and is not source code. There is no committed dependency manifest such as `requirements.txt` or `pyproject.toml`; dependencies must be inferred or installed separately.

---

## 3. Technology Stack

- **Language:** Python 3
- **Data manipulation:** pandas
- **Database:** SQLite 3 through the Python `sqlite3` module
- **Web extraction:** Firecrawl SDK (`Firecrawl` or `FirecrawlApp`)
- **Structured extraction:** Pydantic 2-style `.model_json_schema()` and Pydantic models
- **Trend data:** `pytrends` (`TrendReq`) when available
- **Environment variables:** `python-dotenv`, with manual fallback in the HSBC harvester
- **Dashboard:** Streamlit
- **Database models:** Mostly direct SQL rather than an ORM
- **Data exchange:** CSV between analytical stages and SQLite for executive tables

Additional implementation characteristics:

- Many scripts use direct `print()` console reporting.
- CSV and SQLite exports are generally rebuilt/upserted on repeated runs.
- Relative paths assume the process starts in the repository root.
- Several values are curated heuristics or estimated benchmarks, not live data sources.
- Randomized fallback momentum is reproducibility-non-deterministic unless the process is seeded externally; no random seed is set.

---

## 4. End-to-End Pipeline

```text
scrape_competitors.py
        |
        v
competitor_designated_merchants.csv
        |
        v
sync_competitors_to_db.py -> competitor_promotions

scrape_dining_pulse.py ------+
                              |
scrape_hk_retail.py ---------+-> fetch_momentum_scores.py
                              |           |
curated events_radar.py ------+           +-> domestic/unified/travel CSV updates
                              |
build_travel_roster.py -------+
                                          |
                                          v
sync_domestic_to_db.py ----------> domestic_pulse_metrics + seasonal_events
                                          |
scrape_hsbc_with_firecrawl.py -> hsbc_internal_portfolio.csv
                                          |
                                          v
hsbc_portfolio_governance.py -> portfolio_governance_audit.csv
                                          |
                                          v
unify_database_schema.py --------> overseas_travel_metrics
                                  portfolio_governance_audit
                                          |
                                          v
generate_master_priority_scores.py -> master_partnership_rankings
                                          |
                                          v
calculate_liability_model.py -> partnership_liability_projections
                                          |
                                          v
app.py (Streamlit) reads master ranking, travel, and liability tables
```

### Recommended execution order

1. `python db_manager.py`
2. `python scrape_competitors.py`
3. `python sync_competitors_to_db.py`
4. `python scrape_dining_pulse.py`
5. `python scrape_hk_retail.py`
6. `python events_radar.py`
7. `python build_travel_roster.py`
8. `python scrape_hsbc_with_firecrawl.py`
9. `python fetch_momentum_scores.py`
10. `python sync_domestic_to_db.py`
11. `python hsbc_portfolio_governance.py`
12. `python unify_database_schema.py`
13. `python generate_master_priority_scores.py`
14. `python calculate_liability_model.py`
15. `streamlit run app.py`

The exact order matters because later stages require CSV or SQLite artifacts created earlier. The `scrape_*` stages require network access and may require Firecrawl credits. The `fetch_momentum_scores.py` stage requires `pytrends`, or it can switch to a simulated fallback engine.

---

## 5. Core Scoring and Business Formulas

### 5.1 Dining S-Affinity

`scrape_dining_pulse.py` computes:

- Bookmark component: `min(100, bookmarks / 40,000 × 100)`
- Branch component: `min(100, branch_count / 15 × 100)`
- Branch count is capped at 25.
- Missing bookmarks default to 10,000.
- Missing branch count defaults to 1.

```text
S_Affinity = 60% × BookmarkComponent + 40% × BranchComponent
```

The result is rounded to two decimals. Records are deduplicated by exact `merchant_name`.

### 5.2 Retail S-Affinity

`scrape_hk_retail.py` uses:

```text
BaseScale = min(100, store_count / 25 × 100)
S_Affinity = min(100, BaseScale × M_Category × M_PriceBand)
```

- Store benchmark: 25 stores means BaseScale 100.
- Category multipliers range from 0.95 to 1.20.
- Median AOV is extracted as the midpoint of numeric values found in a price-band string.
- Price-band multipliers:
  - Median AOV below HK$200: 0.95
  - HK$200–HK$1,500 inclusive: 1.05
  - Above HK$1,500: 1.00

No AOV numbers found in the string falls back to HK$300.

### 5.3 Travel S-Affinity

`build_travel_roster.py` computes:

```text
S_Affinity = 50% × HK_Search_Baseline + 50% × Ubiquity_Tier_Score
```

Both inputs are benchmark scores, not independently normalized live values in this stage. The data is sorted by country code and affinity.

### 5.4 Seasonal Event S-Affinity

`events_radar.py` computes:

- Total scale: `min(100, footfall / 1,000,000 × 100)`
- Daily intensity: `footfall / duration_days`
- Intensity scale: `min(100, daily_intensity / 150,000 × 100)`

```text
S_Affinity = 60% × TotalScale + 40% × IntensityScale
```

Time-to-event is:

```text
TTE_Days = Target_Start_Date − Current_System_Date
```

Routes:

- TTE ≥ 45: `DESIGNATED_8_PERCENT_PARTNERSHIP`, feasibility `HIGH`
- 30 ≤ TTE < 45: `ACCELERATED_FAST_TRACK`, feasibility `MEDIUM`
- 0 ≤ TTE < 30: `REWARD_PLUS_SPEND_CHALLENGE`, feasibility `LOW (IT Infeasible for Designated)`
- TTE < 0: `EVENT_CONCLUDED`, feasibility `EXPIRED`

### 5.5 Search Momentum

`fetch_momentum_scores.py` uses a rolling Hong Kong Google Trends payload for the past three months. It queries batches of up to four keywords.

For a 90-day interest series:

```text
Trend90dAverage = mean(last 90 values)
Trend7dAverage = mean(last 7 values)
VelocityRatio = (Trend7dAverage − Trend90dAverage) / Trend90dAverage
S_Momentum = 50 + VelocityRatio × 100
```

The momentum is clamped to `[0, 100]`. Empty or all-zero series, a non-positive baseline, missing keyword columns, or API failure trigger simulated fallback momentum or a 50.0 neutral value.

The randomized fallback differs by known viral brands, seasonal events, outbound travel, technology/fast-fashion categories, and stable staples. It uses `random.uniform()` and no seed.

### 5.6 Balanced Composite Score

For the combined unified portfolio:

```text
Composite_Priority_Score = 60% × S_Affinity + 40% × S_Momentum
```

For travel records, this composite is written to `overseas_travel_roster.csv` as `s_balanced_score`.

### 5.7 Governance Cannibalization and Final Priority

`hsbc_portfolio_governance.py` assigns `M_Cannibalization` and an action:

| Internal portfolio condition | `M_Cannibalization` | Action |
|---|---:|---|
| No internal HSBC conflict | 1.00 | Recommended new partner, or urgent defensive counter if poached |
| `HSBC_RED_INCUMBENT`, not poached | 0.85 | Renewal audit |
| `HSBC_RED_INCUMBENT`, poached | 0.95 | Defensive counter |
| `HSBC_VISA_SIGNATURE`, not poached | 0.90 | Renewal audit |
| `HSBC_VISA_SIGNATURE`, poached | 0.95 | Defensive counter |
| `HSBC_EASY`, `HSBC_EVERYMILE`, or `HSBC_PREMIER` | 0.00 | Protect ecosystem/hard block |

If poached and not hard-blocked: `B_Defensive = 5.00`; otherwise 0.

If cross-border and not hard-blocked: `B_Cross_Border = 4.00`; otherwise 0.

```text
S_Final_Priority = Composite_Priority_Score × M_Cannibalization
                    + B_Defensive
                    + B_Cross_Border
```

Conflict matching uses exact cleaned names, Chinese substring overlap, distinctive English token overlap (tokens of at least four characters), and strict phrase word boundaries. The match intentionally limits short/acronym false positives.

### 5.8 Portfolio Tier Assignment

`generate_master_priority_scores.py` assigns:

- Hard-blocked: `TIER_4_PROTECTED_BLOCK`
- Renewal audit: `TIER_3_RENEWAL_AUDIT`
- Defensive counter: `TIER_2_DEFENSIVE_COUNTER`
- Recommended partner with final score ≥85: `TIER_1_TOP_PRIORITY_DISCOVERY`
- Recommended partner with final score ≥70: `TIER_1_SECONDARY_DISCOVERY`
- Other recommended partners: `TIER_1_PIPELINE_CANDIDATE`

Overall rank is a minimum-method dense-ish rank in descending final score. Tier rank is ranked within `governance_action`, not portfolio tier.

### 5.9 Liability Model

The static liability model in `calculate_liability_model.py` assumes:

- Monthly eligible spend cap: HK$1,250
- Rebate rate: 8%
- Breakage/non-redemption rate: 15%
- Domestic interchange recovery: 1.35%
- Cross-border recovery: 3.75% total, described as 1.95% FX plus 1.80% interchange
- Active-cardholder tranche: 10,000

```text
MonthlySpendVolume = 10,000 × 1,250 = HK$12,500,000
GrossRebateLiability = MonthlySpendVolume × 8%
NetRedeemedLiability = GrossRebateLiability × (1 − 15%)
FeeRecovery = MonthlySpendVolume × FeeRate
NetProgramCost = NetRedeemedLiability − FeeRecovery
NetCostPerCard = NetProgramCost / 10,000
EffectiveNetCostPercent = NetProgramCost / MonthlySpendVolume × 100
```

Cross-border candidates receive `SELF_FUNDING_HIGH_MARGIN`; domestic candidates receive `STRATEGIC_SUBSIDY` by this implementation. The Streamlit liability simulator lets the user change tranche size, breakage, and monthly spend cap while retaining the 8% rebate and fixed recovery rates.

---

## 6. File-by-File Technical Details

## 6.1 `schemas.py`

**Purpose:** Defines Pydantic contracts shared by Firecrawl JSON extraction and tests.

**Classes:**

- `DesignatedMerchant`
  - `merchant_name`: required string
  - `merchant_name_zh`: optional string
  - `category`: required string
  - `rebate_percentage`: required float
  - `monthly_cap_hkd`: optional float
  - `min_spend_requirement_hkd`: optional float
  - `eligibility_clause`: optional string
- `CompetitorCardPromotion`
  - `bank_name`, `card_name`, and merchant list
  - `promotional_period` optional
  - `designated_merchants` defaults to an empty list
- `DiningPulseMerchant`
  - Name, Chinese name, district, subtype, price band, bookmark count, and branch estimate
- `DiningPulseCollection`
  - Collection title and list of dining merchants

Pydantic performs coercion; for example, numeric strings become floats. `.model_json_schema()` is passed to Firecrawl as the extraction schema. The file contains a repeated import block but only one effective set of the types.

## 6.2 `db_manager.py`

**Purpose:** Creates the base SQLite database at `data/merchants.db`.

**DB path behavior:** `DB_PATH = os.path.join("data", "merchants.db")`; `get_db_connection()` creates the `data` directory if absent.

**Configuration:**

- `PRAGMA foreign_keys = ON`
- `sqlite3.Row` row factory

**Table:** `competitor_promotions`, with an uniqueness constraint on `(competitor_card, normalized_merchant_name)`.

**Indexes:**

- `idx_comp_norm_merchant` on normalized merchant name
- `idx_comp_card` on card name

Running the file directly initializes the database. It does not initialize later-stage tables.

## 6.3 `scrape_competitors.py`

**Purpose:** Scrapes the MMPOWER, sim, and BOC Chill card offer hubs using Firecrawl and exports a flattened CSV.

**Dependencies:** `FIRECRAWL_API_KEY`, `FirecrawlApp`, `schemas.CompetitorCardPromotion`, pandas, dotenv.

**Targets:** Three hard-coded card configurations with a URL, extraction prompt, and fallback rebate/cap/minimum-spend values.

**Flow:**

1. Validate API key and initialize Firecrawl.
2. For each target, request JSON using the Pydantic-generated schema.
3. Handle dictionary and SDK object response shapes.
4. Flatten designated merchants into one row per card/merchant.
5. Convert missing values to target-specific defaults.
6. Remove duplicate `(competitor_card, merchant_name)` rows.
7. Export `data/competitor_designated_merchants.csv`.

The 3-second delay applies between targets. Network and extraction exceptions return an empty dict without stopping later targets.

## 6.4 `sync_competitors_to_db.py`

**Purpose:** ETL for `competitor_designated_merchants.csv`.

**Normalization algorithm:**

- Strip whitespace and common noise suffixes such as `Hong Kong`, `HK`, `Store`, `Online`, `App`, `Cinema`, and `Cinemas`.
- Collapse whitespace.
- Convert to uppercase.
- Fall back to `UNKNOWN` for missing/non-string values.

**Flow:**

- Reads CSV.
- Calls `get_db_connection()`.
- Uses an SQLite named-parameter `INSERT ... ON CONFLICT DO UPDATE` upsert.
- Records are keyed by `(competitor_card, normalized_merchant_name)`.
- Reports total and card breakdown.
- `inspect_db_overlap()` identifies normalized brands present on multiple cards.

Running this file syncs CSVs but does not call overlap inspection.

## 6.5 `scrape_dining_pulse.py`

**Purpose:** Scrapes two OpenRice collection pages and creates the dining S-Affinity roster.

**Schema:** `DiningPulseCollection`.

**Flow:**

1. Scrape each target with JSON extraction.
2. Read nested `merchants` from multiple response shapes.
3. Normalize missing values and branch/bookmark counts.
4. Compute dining S-Affinity.
5. Deduplicate exact merchant names.
6. Export `data/dining_pulse_merchants.csv`.

Main extracted fields include English/Chinese name, district, subtype, price band, bookmarks, branch count, and affinity.

## 6.6 `scrape_hk_retail.py`

**Purpose:** Creates a 30-merchant domestic omni-channel retail seed dataset, divided into 10 merchants across three curated categories.

**Registry fields:** English/Chinese name, category, subtype, districts, store count, and AOV/price band.

**Functions:**

- `calculate_base_scale()`
- `get_category_multiplier()`
- `extract_median_aov()`
- `get_price_band_multiplier()`
- `compute_affinity_score()`

**Output:** `data/retail_pulse_merchants.csv`, sorted by category and affinity descending. It retains factor breakdown columns for transparency.

`from tokenize import group` is unused and can be considered dead/import cleanup. The file is largely static curated data rather than a live scraper.

## 6.7 `events_radar.py`

**Purpose:** Models six recurring Hong Kong consumer events.

**Functions:**

- `calculate_time_to_event()` calculates target date minus the runtime date.
- `determine_operational_route()` maps TTE to a designated/fast-track/spend-challenge action.
- `calculate_event_affinity()` computes total footfall and daily-intensity affinity.
- `main()` constructs the event CSV and sorted pipeline display.

**Output:** `data/seasonal_events_radar.csv`.

Event dates are hard-coded future dates, so affinity and routing change as the runtime date advances. `today = date.today()` makes results date-sensitive.

## 6.8 `build_travel_roster.py`

**Purpose:** Builds a static cross-border merchant roster for Japan, South Korea, Taiwan, and Thailand.

**Function:** `calculate_overseas_affinity(search_baseline, ubiquity_tier)`.

**Formula:** `0.50 × HK search baseline + 0.50 × ubiquity score`.

**Output:** `data/overseas_travel_roster.csv`, sorted by country code and affinity. The data is curated from a 40-record merchant registry and includes local names, categories, AOV band, and strategic importance.

## 6.9 `scrape_hsbc_with_firecrawl.py`

**Purpose:** Live harvest of the internal HSBC partnership portfolio to identify protected/incumbent categories.

**Pydantic classes:**

- `MerchantItem`: English/Chinese name, category, benefit summary
- `CardPartnershipExtract`: merchant list

**Configured card products:**

- `HSBC_RED_INCUMBENT` — incumbent audit
- `HSBC_EASY` — hard block
- `HSBC_EVERYMILE` — hard block
- `HSBC_VISA_SIGNATURE` — soft pool
- `HSBC_PREMIER` — hard block

**Flow:**

1. Read API key from environment or manual `.env` fallback.
2. Initialize modern `Firecrawl` SDK or legacy `FirecrawlApp`.
3. Find `scrape` or `scrape_url` dynamically.
4. Try modern `formats`/JSON mode, then legacy `extract` mode.
5. Flatten and deduplicate `(card_product, merchant_name)` rows.
6. Export `data/hsbc_internal_portfolio.csv`.

One API key prefix/suffix is printed to console. Although this is partial masking, it is not necessary for logs and may be considered sensitive metadata.

## 6.10 `fetch_momentum_scores.py`

**Purpose:** Universal momentum and balanced-composite engine.

**Main input loaders:**

- Dining CSV
- Retail CSV
- Event CSV
- Travel CSV

It standardizes columns to `entity_name`, `entity_zh`, `macro_category`, `subtype`, `s_affinity_score`, and `is_cross_border`, concatenates the sources, and deduplicates exact names.

**Trend logic:** Batch Google Trends queries of four names, with a 2.5–4-second random delay. A 429/exception switches to fallback for all remaining batches.

**Outputs:**

- `data/domestic_momentum_scored.csv`
- `data/unified_momentum_scored.csv`
- Adds `s_momentum_score` and `s_balanced_score` to `data/overseas_travel_roster.csv`

The fallback “stable staples” returns 48–54, creating a neutral/search-risk band rather than an observed market value.

## 6.11 `sync_domestic_to_db.py`

**Purpose:** Creates and populates domestic-only SQLite structures.

**Tables:**

- `domestic_pulse_metrics`
- `seasonal_events`

**CSV inputs:**

- `domestic_momentum_scored.csv`
- `seasonal_events_radar.csv`

**Cross-pillar competitor linker:**

1. Queries `competitor_promotions`.
2. Normalizes entity and competitor names with regex stopword-like tokenization.
3. Matches substring, normalized-name/token overlap, or Chinese substring overlap.
4. Sets `is_competitor_poached` and comma-joined card names.

Both sync methods use `INSERT ... ON CONFLICT DO UPDATE` semantics and update `last_updated`/timestamps.

## 6.12 `hsbc_portfolio_governance.py`

**Purpose:** Core governance audit combining internal HSBC conflicts, competitor poaching, affinity/momentum, and cross-border bonuses.

**Inputs:**

- `data/hsbc_internal_portfolio.csv`
- `data/unified_momentum_scored.csv`
- `domestic_pulse_metrics` in SQLite

**Logic:**

1. Load HSBC internal portfolio.
2. Load all unified candidates and map domestic poaching flags/cards from SQLite.
3. Match each candidate against internal merchant names by exact, Chinese, token, or phrase rules.
4. Assign conflict action and multiplier.
5. Add defensive/cross-border bonuses.
6. Calculate final priority.
7. Export `data/portfolio_governance_audit.csv`.

The implemented audit covers 97 merchants in the current dataset.

## 6.13 `unify_database_schema.py`

**Purpose:** Creates the cross-border and governance database layer and analytical views.

**Tables:**

- `overseas_travel_metrics`
- `portfolio_governance_audit`

**Views:**

- `v_top_discovery_candidates`
- `v_defensive_retention_priorities`
- `v_incumbent_renewal_audit`

**Flow:**

1. Create/upsert travel metrics.
2. Create/upsert governance audit rows.
3. Print table counts and sample view output.
4. Verify required tables if present.

The travel/gov table definitions are deliberately duplicated or synchronized from CSV, not built as foreign-key relations.

## 6.14 `generate_master_priority_scores.py`

**Purpose:** Finalizes ranking and adds executive portfolio tiers.

**Flow:**

1. Read `portfolio_governance_audit` from SQLite, sorted by final priority.
2. Assign portfolio tier.
3. Rank all rows by final priority and rank within governance action.
4. Export `data/master_partnership_recommendations.csv`.
5. Drop and recreate `master_partnership_rankings`.
6. Append the pandas DataFrame back to SQLite.

The table drop/recreate makes this stage deterministic but removes previous table metadata/schema indices for this table before re-insertion.

## 6.15 `calculate_liability_model.py`

**Purpose:** Converts ranked candidates into monthly liability projections.

**Loads:** Tiers 1–3 only from `master_partnership_rankings`.

**Creates:**

- `data/partnership_liability_projections.csv`
- `partnership_liability_projections` SQLite table

It calculates gross liability, redeemed liability, fee recovery, net cost, cost per card, and effective percentage for each candidate. The table is dropped and recreated before reloading.

## 6.16 `app.py`

**Purpose:** Streamlit executive cockpit.

**Database reads:**

- `master_partnership_rankings`
- `overseas_travel_metrics`
- `partnership_liability_projections`

**Caching:** `@st.cache_data(ttl=60)` caches the three DataFrames for 60 seconds.

**Main controls:**

- Sidebar portfolio-tier multiselect
- Macro-category multiselect
- Corridor scope radio
- Travel destination select
- Liability tranche/breakage/spend-cap sliders

**Tabs:**

1. Master ranking matrix
2. Outbound travel corridors
3. Competitive defense radar
4. Liability/breakage simulator

The KPI totals are based on the full ranking table rather than the sidebar-filtered table. The top-20 liability table is only a slice of the persisted model.

## 6.17 `test_schemas.py`

**Purpose:** Standalone Pydantic validation verification.

**Tests:**

- Numeric strings are coerced to float.
- JSON Schema contains `designated_merchants`.
- Missing required `card_name` raises `ValidationError`.

It is not currently a pytest-style test suite (it defines `run_tests()` and uses asserts). It is runnable with `python test_schemas.py`.

---

## 7. SQLite Data Model

## 7.1 `competitor_promotions`

Stores competitor bank/card offers and designated merchants. Unique key: `(competitor_card, normalized_merchant_name)`.

Key columns:

- Competitor bank/card
- English/Chinese merchant name
- Normalized name
- Category
- Rebate percentage
- Monthly cap
- Minimum spend
- Promotional period
- Conditions
- Creation/update timestamps

## 7.2 `domestic_pulse_metrics`

Stores domestic dining/retail/event consolidated momentum data. Unique key: `entity_name`.

It also records whether a domestic entity is poached and which competitor cards are associated.

## 7.3 `seasonal_events`

Stores the event radar record set with event ID, venue/district, date, TTE, operational route, feasibility, affinity, and recommendation.

## 7.4 `overseas_travel_metrics`

Stores overseas travel merchant signals. Unique key: `(merchant_name, country_code)`.

It includes search baseline, ubiquity, affinity, momentum, balanced score, and AOV band.

## 7.5 `portfolio_governance_audit`

Stores the 97-row governance result. Unique key: `entity_name`.

Key fields include internal conflict level, cannibalization, defensive/cross-border bounties, final priority, governance action, and poaching details.

## 7.6 `master_partnership_rankings`

The app-facing executive master table. It extends the governance audit with:

- `portfolio_tier`
- `overall_rank`
- `tier_rank`

## 7.7 `partnership_liability_projections`

Stores one liability projection per top-tier candidate. It includes volumes, gross/net liability, fee recovery, net cost, effective cost rate, and margin classification.

## 7.8 Analytical views

- `v_top_discovery_candidates`: uncontested `RECOMMENDED_NEW_PARTNER` entities, priority-descending
- `v_defensive_retention_priorities`: `URGENT_DEFENSIVE_COUNTER` entities
- `v_incumbent_renewal_audit`: `ROUTE_TO_RENEWAL_AUDIT` entities

---

## 8. CSV Artifact Contracts

| File | Current row count | Producer | Primary downstream consumer |
|---|---:|---|---|
| `competitor_designated_merchants.csv` | 25 | `scrape_competitors.py` | `sync_competitors_to_db.py` |
| `dining_pulse_merchants.csv` | 21 | `scrape_dining_pulse.py` | `fetch_momentum_scores.py` |
| `retail_pulse_merchants.csv` | 30 | `scrape_hk_retail.py` | `fetch_momentum_scores.py` |
| `seasonal_events_radar.csv` | 6 | `events_radar.py` | `fetch_momentum_scores.py`, `sync_domestic_to_db.py` |
| `overseas_travel_roster.csv` | 40 | `build_travel_roster.py`, updated by `fetch_momentum_scores.py` | `fetch_momentum_scores.py`, `unify_database_schema.py`, Streamlit |
| `hsbc_internal_portfolio.csv` | 43 | `scrape_hsbc_with_firecrawl.py` | `hsbc_portfolio_governance.py` |
| `domestic_momentum_scored.csv` | 57 | `fetch_momentum_scores.py` | `sync_domestic_to_db.py` |
| `unified_momentum_scored.csv` | 97 | `fetch_momentum_scores.py` | `hsbc_portfolio_governance.py` |
| `portfolio_governance_audit.csv` | 97 | `hsbc_portfolio_governance.py` | `unify_database_schema.py`, `generate_master_priority_scores.py` |
| `master_partnership_recommendations.csv` | 97 | `generate_master_priority_scores.py` | `calculate_liability_model.py` |
| `partnership_liability_projections.csv` | 20 | `calculate_liability_model.py` | Streamlit |

The row counts above describe the current checked-in/generated artifacts and may change after live scraping or recalculation.

---

## 9. Important Cross-File Connections

- `schemas.py` → competitor/dining extractors through Pydantic JSON schema.
- `scrape_competitors.py` → competitor CSV → `sync_competitors_to_db.py` → `competitor_promotions`.
- `competitor_promotions` → `sync_domestic_to_db.py` cross-linker for poaching flags.
- Dining CSV + retail CSV + event CSV + travel CSV → `fetch_momentum_scores.py`.
- `fetch_momentum_scores.py` → `domestic_momentum_scored.csv`, travel roster updates, and `unified_momentum_scored.csv`.
- `scrape_hsbc_with_firecrawl.py` → internal HSBC CSV → governance conflict matching.
- Domestic momentum and competitor poaching flags → governance candidate loading.
- Unified momentum + HSBC conflict CSV + poaching flags → governance audit.
- Governance audit CSV/SQLite → master ranking engine.
- Master ranking SQLite → liability model.
- Three SQLite tables → Streamlit dashboard.
- `unify_database_schema.py` supplies travel/governance tables and analytical views consumed directly or used for verification.

The dashboard does not execute the pipeline; it assumes the generated SQLite tables already exist and have been refreshed.

---

## 10. Configuration and Operational Requirements

- Python must be launched from the repository root because source paths are relative (`data/...`).
- `.env` must contain `FIRECRAWL_API_KEY` for live scraping scripts.
- Network access is required for Firecrawl and Google Trends.
- `sqlite3`, pandas, Streamlit, Pydantic, and the Firecrawl SDK must be available.
- `pytrends` is required for live Google Trends; otherwise momentum falls back after initialization/import failure may occur. Note: `from pytrends.request import TrendReq` is unconditional at import time, so `pytrends` must be installed before running that script.
- The dashboard image is loaded remotely from a Wikimedia URL; the rest of its data is local SQLite.
- Firecrawl extraction, Google Trends scraping, and website layouts may change over time.
- Commercial assumptions are encoded in code and may need model-owner review; they should not be treated as an official HSBC financial forecast.

---

## 11. Technical Caveats and Maintenance Notes

1. **No formal dependency manifest:** Reproducibility depends on the local `venv/` or manually maintained package versions.
2. **Curated/static datasets:** Retail and travel values are registries/heuristics, not continuously verified operational feeds.
3. **Live extraction variability:** Firecrawl output may vary because it depends on website structure and extraction quality.
4. **Fallback momentum is simulated:** It is explicitly a resilience mechanism, not a real observed trend.
5. **Dates are runtime-dependent:** Event TTE values and routing expire as `date.today()` advances.
6. **Matching is heuristic:** Token and substring matching can miss brands or create false positives in edge cases.
7. **No database migrations:** Multiple stages use drop/recreate for master/liability tables rather than schema migrations.
8. **No foreign keys across analytical tables:** The SQLite tables are primarily synchronized data marts, not a normalized relational graph.
9. **No end-to-end orchestrator:** Scripts must be run in the correct sequence manually.
10. **No stable test runner:** Only `test_schemas.py` is present as a standalone validation script; there are no pytest/nose test configurations visible.
11. **Potentially stale hard-coded claims:** App captions and static text mention exact candidate brands and margin figures that may need recalculation.
12. **Partial exception handling:** Scrapers continue after target failures, but missing downstream files can stop or degrade later stages.
13. **Relative output paths:** Running scripts outside the repository root can create different data locations or fail to find input files.
14. **Randomized output:** The fallback momentum engine makes reruns differ unless all live trend calls succeed.
15. **Commercial disclaimers:** The liability and priority formulas are analytical prototypes and require validation against real transaction, interchange, breakage, and card economics.
16. **Security:** `.env` is correctly ignored, but API key usage should remain server/local only. Never commit credentials or expose API logs publicly.

---

## 12. Suggested Future Documentation Additions

- Add `requirements.txt` or `pyproject.toml` with pinned/runtime packages.
- Add an orchestrator (`run_pipeline.py`) with per-stage dependencies and status checks.
- Separate live data, simulated data, and curated assumptions in source metadata.
- Add reproducible tests for every formula and scorer.
- Move hard-coded run date/budget assumptions to configuration/environment variables.
- Add database migrations and foreign-key relationships where applicable.
- Add data freshness timestamps for every CSV and table.
- Record Firecrawl and Google Trends response provenance for auditability.
- Add logging instead of only print statements.
- Add a formal README for setup and execution.

---

## 13. Baseline Validation Snapshot

The checked SQLite database currently contains:

- 25 competitor promotion rows
- 57 domestic pulse rows
- 97 master ranking rows
- 40 overseas travel rows
- 20 liability projection rows
- 97 portfolio governance rows
- 6 seasonal event rows

It also contains the three analytical views:

- `v_top_discovery_candidates`
- `v_defensive_retention_priorities`
- `v_incumbent_renewal_audit`

This snapshot is an artifact inventory, not a guarantee that live sources have not changed since the files were generated.
