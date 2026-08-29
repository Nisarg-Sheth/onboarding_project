# GI/GL, Heart-Point & Food Data Integration Exploration

## 1. Purpose

This document records the exploratory data analysis (EDA) for the food-data, GI/GL and heart-related components of DietAegis.

The purpose of this analysis is to determine:

- what each available data source can provide;
- which fields are usable for Iteration 1;
- which data is currently missing;
- which sources should be used for generic and branded foods;
- whether an additional ground-truth GI source is required;
- how GI data could be matched with existing nutrition records;
- which columns should be retained in a normalised backend food record;
- which fields may later support the project-defined Heart Point calculation;
- and which datasets may later be useful for model development.

This is an exploratory artifact rather than a final data-management plan.

Findings and decisions will be updated as sources are investigated and validated.


## 2. Iteration 1 Scope Boundary

The current Iteration 1 requirement is intentionally limited to:

**Text input → food search → database lookup → nutrition retrieval → GI lookup where available → GL / basic heart-related calculation → result**

Iteration 1 does **not** currently depend on:

- barcode scanning;
- food-image recognition;
- nutrition-label image extraction;
- AI-based portion estimation;
- AI-generated GI values;
- CGM integration;
- glucose-response/iAUC prediction;
- embedding-based GI estimation for unmatched foods;
- or advanced personalised AI recommendations.

These may be explored in later iterations but should not block the Iteration 1 implementation.

Therefore, the current EDA focuses primarily on whether the available structured datasets can support a reliable text-search and lookup workflow.


## 3. Initial EDA Questions

| EDA Question | Current Finding | Implication for Iteration 1 |
|---|---|---|
| Can GI be reliably derived from nutrition values alone? | No. GI is normally determined through standardised testing and cannot be reliably inferred from nutrient composition alone. | Do not calculate or AI-generate a precise GI from nutrition fields. |
| Do our existing food-lookup datasets contain GI in the same food row? | No GI field has been identified in the current AFCD, AUSNUT, Australian Branded Food Database or Open Food Facts schemas supplied to the team. | A separate GI reference layer is required. |
| Does CGMacros contain GI-related information? | Yes. The current team schema contains an estimated GI field, GL and glucose-response variables. | Keep CGMacros separate from normal Iteration 1 lookup and use it for later glucose-response/iAUC modelling. |
| Can commercial/branded foods have tested GI values? | Yes. Published GI sources contain some commercial products, including Australian products. Coverage is incomplete. | Branded GI matching is possible for some foods but cannot be guaranteed. |
| What happens when no reliable GI match exists? | Nutrition and composition data may still exist even when GI does not. | Return GI as unavailable rather than inventing a value. |
| Is GI meaningful for every food? | Foods containing little or no available carbohydrate may not have a meaningful GI value. | Distinguish GI unavailable from GI not applicable. |
| Can one dataset provide every required column? | No suitable single source has currently been identified. | Multiple sources should be normalised and combined. |
| What should be stored versus calculated? | Nutrition and provenance should be stored; GL and Heart Point are derived outputs. | Avoid treating calculated values as original source attributes. |


## 4. GI Status Handling

GI should not be treated as a simple nullable numerical field.

Three GI states are proposed.


### 4.1 `GI_MATCHED`

A sufficiently reliable tested GI reference has been matched to the food.

Supporting information should ideally include:

- GI value;
- GI source;
- source food/product name;
- preparation information where relevant;
- match type;
- and match confidence.


### 4.2 `GI_UNAVAILABLE`

The food contains relevant carbohydrate, but no sufficiently reliable tested GI match has been identified.

For Iteration 1, the backend should return the missing status rather than generate a precise replacement value.


### 4.3 `GI_NOT_APPLICABLE`

The food contains little or no available carbohydrate, meaning that assigning a meaningful GI may not be appropriate.

This should be distinguished from an ordinary missing-data case.


## 5. Current Team Data Sources

The following sources are currently being considered.


### 5.1 AFCD

**Primary role:** Australian generic-food nutrition.

Current team schema confirms fields including:

- food identification;
- food name/classification;
- energy;
- protein;
- carbohydrate;
- fibre;
- sodium;
- potassium;
- calcium;
- iron;
- and other nutrient information.

Strengths:

- Australian context;
- suitable for generic foods;
- structured nutrient information;
- useful for raw/cooked generic food lookup.

Current limitation:

- no GI field identified in the supplied schema.


### 5.2 AUSNUT 2023

**Primary role:** portion, household measure and preparation support.

Current supplied schema includes fields such as:

- food ID;
- food description;
- preparation/modifier information;
- household measure;
- gram weight;
- density;
- edible-portion factor.

Strengths:

- useful for converting user portions into grams;
- useful preparation descriptors;
- Australian dietary context.

Current limitation:

- no GI field identified in the supplied schema.

The current team extract mainly demonstrates the measure/portion structure, so additional nutrient-column availability should be verified before assuming fields not shown.


### 5.3 Australian Branded Food Database

**Primary role:** Australian commercial/branded product lookup.

Current team schema includes:

- food/product ID;
- GTIN/barcode;
- brand;
- product name;
- serving size;
- Health Star Rating where available;
- energy;
- protein;
- total fat;
- saturated fat;
- carbohydrate;
- sugars;
- sodium;
- ingredients.

Strengths:

- strong relevance to Australian supermarket products;
- contains exact product and brand information;
- useful primary source for branded-food search.

Current limitation:

- no GI field identified.


### 5.4 Open Food Facts Australia

**Primary role:** supplementary/fallback commercial-product data.

Current schema includes:

- barcode;
- product name;
- brand;
- package quantity;
- serving size;
- category/preparation tags;
- nutrition fields;
- ingredients;
- product image information.

Strengths:

- broad product coverage;
- useful product metadata;
- potentially useful when an Australian branded-food record is absent.

Limitations:

- crowdsourced;
- field completeness varies by product;
- values require validation where reliability is important;
- no reliable tested-GI layer has been identified.


### 5.5 CGMacros

**Primary role:** later glucose-response/iAUC model research.

Current team schema contains:

- meal/food information;
- portion weight;
- carbohydrate;
- estimated GI;
- GL;
- baseline glucose;
- peak glucose;
- time-to-peak;
- glucose AUC-related fields.

CGMacros should not be treated as the primary food-search database.

It is currently more relevant to later model development.


## 6. Current Source-to-Column Matrix

Legend:

- **Yes** = confirmed in the currently supplied schema.
- **No** = not present in the currently supplied schema.
- **Partial** = some useful information exists but may not be consistently structured.
- **TBC** = requires further verification.

| Source | Food Name | Brand / Barcode | Preparation | Portion / Weight | Carbohydrate | Saturated Fat | Fibre | Sodium | Ingredients | GI |
|---|---|---|---|---|---|---|---|---|---|---|
| AFCD | Yes | No | Partial | Per-100g nutrient basis | Yes | TBC in supplied extract | Yes | Yes | No | No |
| AUSNUT 2023 | Yes | No | Yes | Yes | TBC in supplied extract | TBC | TBC | TBC | No | No |
| Australian Branded Food DB | Yes | Yes | Partial | Yes | Yes | Yes | TBC | Yes | Yes | No |
| Open Food Facts Australia | Yes | Yes | Partial | Yes where available | Yes | TBC | Yes | TBC | Yes | No reliable tested GI |
| CGMacros | Yes | Limited | Yes | Yes | Yes | TBC | TBC | TBC | TBC | Estimated GI |


## 7. Additional GI Dataset Exploration

Several additional datasets or reference sources have been identified during the team discussion.


### 7.1 `glycemic-index` GitHub Dataset

Source:

`glycemic-index/glycemic-index.github.com/data.csv`

The repository identifies its source as the published International GI table material.

The dataset contains:

- food/product description;
- GI values;
- testing information;
- serving-related information;
- carbohydrate-related information;
- and some manufacturer/country descriptors within food names.

Examples include commercial products and Australian products.

Examples visible in the source include products from:

- Farmland / Grocery Holdings, Australia;
- Tip Top Bakeries, Australia;
- Cadbury Australia;
- Nestlé Australia;
- Smith's Snack Food Co;
- and other Australian manufacturers.

#### Strengths

- directly accessible;
- contains published/tested GI records;
- contains both generic and some branded foods;
- contains Australian examples;
- useful for proof-of-concept GI lookup.

#### Limitations

- based on an older International GI table source;
- does not provide a complete modern nutrient profile for each food;
- brand/product coverage is incomplete;
- product naming may not align directly with modern Australian supermarket datasets;
- matching will require normalisation.

#### Iteration 1 role

**Strong candidate for an initial GI lookup/reference layer.**

It should not replace AFCD or the Australian Branded Food Database for nutrition.


### 7.2 2021 International Tables of GI and GL

The 2021 International Tables provide a more recent and comprehensive GI reference.

Reported characteristics include:

- more than 4,000 individual food items;
- high-quality ISO-method records;
- generic and commercial food entries;
- detailed descriptions where reported;
- manufacturer information for some foods;
- country information;
- preparation and cooking information;
- tested GI values.

Food descriptions may vary from highly detailed product descriptions to generic food names.

This is important because the same branded product name may represent different formulations in different countries.

#### Strengths

- authoritative scientific GI reference;
- substantially newer than the 2008 source;
- broad tested-food coverage;
- includes some commercial products;
- supports preparation-aware GI matching.

#### Limitations

- practical bulk-download/API access for the project still needs confirmation;
- not every Australian supermarket product has been GI tested;
- not designed as a complete nutrition-composition database.

#### Current status

**Preferred authoritative GI reference candidate, subject to accessibility/integration verification.**


### 7.3 Glucofy Nutrition Food Dataset

Source:

`Glucofy-Team/Glucofy-Machine-Learning/data/nutrition food dataset.csv`

The CSV contains the following confirmed columns:

- category;
- name;
- glycemic_index;
- glycemic_load;
- calories;
- proteins;
- carbohydrates;
- fats.

Example records contain foods such as:

- sushi;
- broccoli;
- cooked broccoli;
- potato products;
- vegetables;
- mixed foods.

#### Strengths

This dataset is interesting because GI and basic nutrition composition exist in the same row.

This makes it closer to the data structure required for experimentation with:

**food composition → GI / GL**

#### Limitations

The CSV contains scraper/source URLs pointing to a third-party GI website.

Therefore:

- provenance needs further validation;
- values should not automatically be treated as authoritative ground truth;
- fibre, sodium, saturated fat and detailed ingredients are not included in the currently inspected columns;
- branded Australian product coverage appears limited.

#### Current role

**Useful supplementary/experimental dataset.**

It may help with:

- testing joins;
- developing search prototypes;
- experimenting with GI + composition relationships.

It should not currently be treated as the primary authoritative GI source without additional validation.


### 7.4 PredictGL-NC

PredictGL-NC was identified as another potentially relevant nutritional-composition dataset.

The dataset appears conceptually relevant because it focuses on nutritional composition and glycaemic-load prediction.

However, during current exploration:

- direct open download has not been confirmed;
- the team encountered access/subscription restrictions;
- the complete accessible schema has not yet been independently verified.

#### Current decision

**Do not make Iteration 1 dependent on PredictGL-NC.**

Keep it as a later research/model candidate if access can be obtained.


## 8. GI Dataset Usability Decision Table

| Dataset / Source | Accessible Now | Tested / Reference GI | GL | Nutrition Breakdown | Commercial Products | Australian Products | Iteration 1 Decision |
|---|---|---|---|---|---|---|---|
| AFCD | Yes | No | No | Strong | No branded focus | Yes | Generic nutrition source |
| AUSNUT 2023 | Yes | No | No | Portion/measure focused in supplied schema | Limited branded focus | Yes | Portion/measure support |
| Australian Branded Food DB | Yes | No | No | Strong labelled nutrition | Yes | Yes | Primary branded nutrition |
| Open Food Facts Australia | Yes | No reliable tested GI | No reliable GL | Moderate / variable | Yes | Yes | Supplementary branded source |
| `glycemic-index` GitHub data | Yes | Yes / published reference values | Some GL/serving information | Limited | Yes, some | Yes, some | Initial GI reference candidate |
| 2021 International GI Tables | Search/reference accessible; integration TBC | Yes | GI/GL reference | Limited compared with nutrition DB | Yes, some | Yes, some | Preferred authoritative GI reference |
| Glucofy Nutrition Dataset | Yes | Values available; provenance needs validation | Yes | Basic macros | Limited | Limited/TBC | Experimental supplementary source |
| PredictGL-NC | Access TBC | TBC after full access | Relevant by design | Potentially useful | TBC | TBC | Later research candidate |
| CGMacros | Yes | Estimated GI field | Yes | Meal/macronutrient data | Not primary purpose | Not primary purpose | Later glucose/iAUC modelling |


## 9. Current Data Gap

The largest unresolved data issue is:

> The most reliable nutrition datasets and the most useful GI datasets are separate.

For example:

**AFCD**

provides:

- nutrition;
- generic food information;

but not GI.

**Australian Branded Food Database**

provides:

- branded product;
- brand;
- barcode;
- serving size;
- nutrient panel;
- ingredients;

but not GI.

**GI reference datasets**

provide:

- GI;

but may not contain the full nutrient breakdown or exact same product identifier.

Therefore, the Iteration 1 solution should not require one "perfect" dataset.

Instead, DietAegis should use a **normalised multi-source data model**.


## 10. Proposed Iteration 1 Source Roles

### 10.1 Generic Food

Primary nutrition:

**AFCD**

Portion / household-measure enrichment:

**AUSNUT**

GI enrichment:

**tested GI reference source**


### 10.2 Branded / Commercial Food

Primary nutrition:

**Australian Branded Food Database**

Fallback/enrichment:

**Open Food Facts Australia**

GI enrichment:

**tested GI reference source where a reliable match exists**


### 10.3 Later Model Data

Primary later candidate:

**CGMacros**

Supplementary research candidates:

- Glucofy;
- PredictGL-NC;
- other composition + labelled-GI/glucose datasets discovered later.


## 11. Proposed Normalised Food Record

The following represents a proposed Iteration 1 normalised record.

This is intended to inform the PostgreSQL schema discussion.

It is not yet the final database schema.


| Proposed Column | Purpose | Primary Source | Fallback / Enrichment | Notes |
|---|---|---|---|---|
| `food_id` | Internal unique ID | Generated internally | — | DietAegis key |
| `food_name` | Display/search name | AFCD / Australian Branded DB | AUSNUT / OFF | Original readable name |
| `normalized_name` | Search/matching field | Derived | — | Lowercase/cleaned/tokenised form |
| `food_type` | Generic or branded | Derived | — | `generic` / `branded` |
| `category` | Food grouping | Source dataset | OFF / derived | Helps search and fallback |
| `brand_name` | Commercial brand | Australian Branded DB | OFF | Null for generic foods |
| `barcode` | Exact product identifier | Australian Branded DB | OFF | Stored if available; barcode UI is not Iteration 1 |
| `preparation_state` | Raw/cooked/boiled/etc. | AFCD / AUSNUT | GI source / OFF | Important for GI matching |
| `serving_size_g` | Standard portion | AUSNUT / Branded DB | OFF | Convert to grams where possible |
| `energy_kj_100g` | Energy | AFCD / Branded DB | OFF | Standardised unit |
| `carbohydrate_g_100g` | Available carbohydrate | AFCD / Branded DB | OFF | Required for GL |
| `protein_g_100g` | Protein | AFCD / Branded DB | OFF | General nutrition/model input |
| `total_fat_g_100g` | Total fat | AFCD / Branded DB | OFF | General nutrition |
| `saturated_fat_g_100g` | Heart-related input | Branded DB | AFCD/OFF after verification | Heart Point candidate |
| `fibre_g_100g` | Heart-related input | AFCD | OFF / other verified source | Heart Point candidate |
| `sodium_mg_100g` | Heart-related input | AFCD / Branded DB | OFF | Heart Point candidate |
| `ingredients_text` | Product composition | Branded DB | OFF | Mainly branded foods |
| `gi_value` | Matched tested GI | GI reference | — | Nullable |
| `gi_status` | GI status | Derived | — | MATCHED / UNAVAILABLE / NOT_APPLICABLE |
| `gi_source` | GI provenance | GI reference | — | Required for traceability |
| `gi_source_name` | Original GI source food name | GI reference | — | Useful for auditing |
| `gi_match_type` | Match method | Derived | — | Exact / generic / preparation-aware |
| `gi_match_confidence` | Match reliability | Derived | — | Implementation TBC |
| `nutrition_source` | Nutrition provenance | Derived/source metadata | — | AFCD / ABFD / OFF etc. |
| `source_record_id` | Original dataset key | Source dataset | — | Useful for traceability |
| `last_updated` | Data/version tracking | System | — | Data management support |


## 12. Source Aggregation Rules

### 12.1 Generic Foods

For generic foods:

1. use AFCD as the main nutrition source;
2. use AUSNUT to enrich portion and household-measure information;
3. attempt matching against the GI reference;
4. retain the GI source and match method where successful.


### 12.2 Branded Foods

For branded foods:

1. use the Australian Branded Food Database as the primary source;
2. use Open Food Facts only as supplementary/fallback data;
3. attempt exact branded GI matching first;
4. only fall back to generic GI matching where this is explicitly considered acceptable.


### 12.3 Conflicting Source Values

If two sources contain conflicting values:

**Do not average values automatically.**

Instead:

- retain the preferred source based on source priority;
- preserve source provenance;
- investigate important discrepancies where required.


### 12.4 Missing Values

Missing nutrient or GI values should not be fabricated.

Missing fields should remain:

- null;
- unavailable;
- or not applicable;

depending on the meaning of the missing value.


## 13. Iteration 1 Search and Lookup Flow

The current proposed backend data flow is:

User enters food text  
→ text normalisation  
→ search normalised food records  
→ return ranked matching foods  
→ user selects food  
→ retrieve nutrition record  
→ retrieve portion information  
→ attempt GI reference match  
→ assign GI status  
→ calculate portion-adjusted nutrients  
→ calculate GL when possible  
→ calculate/display heart-related output when scoring logic is finalised  
→ return structured response to frontend


### Example

User types:

`arnotts`

The search should attempt to return matching products containing:

- Arnott's brand;
- product names;
- related aliases/search terms.

If exact Arnott's products are unavailable, the system may later fall back to broader categories such as:

`biscuit`

but broad-category fallback should be clearly differentiated from an exact product match.


## 14. Search Requirement Implications

The database does not need to contain every possible food entered by a user.

Instead, Iteration 1 needs to demonstrate that:

> a user enters text and receives useful matching nutrition information with a documented level of precision.

Search quality can improve over later iterations.

Potential search-support fields include:

- `normalized_name`;
- `brand_name`;
- `category`;
- preparation state;
- aliases/synonyms where later required.

Exact search technology, indexing and autocomplete implementation are backend-design decisions rather than EDA conclusions.


## 15. GI Matching Strategy

Food-name matching alone is not sufficient for every GI record.

Relevant fields may include:

- normalised food name;
- product name;
- manufacturer/brand;
- country;
- preparation method;
- cooked/raw state;
- food category;
- serving information.


### 15.1 Generic Example

Nutrition record:

`White rice, boiled`

Potential GI match should consider:

- rice type;
- preparation method;
- cooked state.


### 15.2 Branded Example

Nutrition record:

`Brand X Wholegrain Bread`

Potential GI match should consider:

- brand;
- product name;
- country/market;
- product type;
- preparation where relevant.


### 15.3 Matching Priority

Proposed order:

1. exact branded/product match;
2. close branded/product match with validated preparation/context;
3. generic food + preparation match;
4. generic/category fallback only where explicitly acceptable;
5. no sufficiently reliable match → `GI_UNAVAILABLE`.


## 16. Proposed GI Mapping Fields

A future GI mapping structure could contain:

| Field | Purpose |
|---|---|
| `food_id` | DietAegis food ID |
| `gi_value` | Tested GI value |
| `gi_source` | GI source/reference |
| `source_food_name` | Original GI record name |
| `match_type` | Exact branded / generic / preparation-aware etc. |
| `preparation_state` | Preparation context |
| `country` | Market/context where relevant |
| `match_confidence` | Internal match-quality indicator |
| `gi_status` | MATCHED / UNAVAILABLE / NOT_APPLICABLE |

This is a proposed integration structure and not a confirmed database table.


## 17. GL Feasibility

GL is different from GI.

GI requires a tested/reference value.

Once GI and available carbohydrate for the consumed portion are available, GL can be calculated by the application.

Conceptually:

**GI reference**  
+  
**portion-adjusted available carbohydrate**  
→  
**GL**

Therefore, the main data uncertainty is the GI reference/matching problem rather than the GL calculation itself.

GL should initially be treated as a **derived value**, not as a primary source attribute.


## 18. Heart-Point Feasibility

No existing dataset currently provides a DietAegis "Heart Point".

The Heart Point should therefore be treated as a **project-defined indicator**, not an established clinical measurement.

Potential inputs include:

- saturated fat;
- fibre;
- sodium;
- total fat;
- other justified nutrition variables;
- ingredient information where useful.

Further design work is required to determine:

- which variables should be included;
- their weighting;
- whether an existing validated nutrition-scoring framework can be adapted;
- how conflicting food characteristics should be handled;
- how the result should be explained;
- and how to avoid implying that the result predicts LDL or another clinical outcome.

Until the scoring logic has been agreed, `heart_point` should not be treated as a fixed source column.


## 19. Stored Versus Derived Data

### Stored / source-derived fields

Examples:

- food name;
- brand;
- category;
- barcode;
- serving information;
- nutrients per 100 g;
- ingredients;
- GI value;
- source provenance.


### Derived/calculated fields

Examples:

- portion-adjusted carbohydrate;
- portion-adjusted saturated fat;
- GL;
- future Heart Point;
- GI match confidence;
- user-facing insight category.

Derived values should generally be produced by backend calculation logic rather than treated as original source values.


## 20. Later Model-Training Requirements

This section is outside the Iteration 1 implementation scope but records requirements identified during exploration.

A useful supervised modelling record would generally require both:

### Input features

Examples:

- food/product name;
- preparation;
- portion weight;
- carbohydrate;
- protein;
- fat;
- fibre;
- other food-composition variables.

### Label / outcome

Depending on the model:

- GI;
- glucose response;
- iAUC;
- or another explicitly defined target.

A composition-only dataset may still support:

- lookup;
- matching;
- feature enrichment;

but cannot independently provide labelled examples for supervised prediction of a target that is absent.


## 21. Future Missing-Food / AI Concept

This is explicitly **not Iteration 1**.

A possible later approach for foods not found in structured databases is:

Food/image input  
→ AI-assisted food/component recognition  
→ estimate component quantities  
→ map components to known nutrition records  
→ produce structured numerical features  
→ send features to a numerical ML model  
→ estimate glucose/iAUC-related output  
→ show the user that the result is estimated.

AI should not directly generate precise medical/numerical outcomes if more reliable structured calculation or ML methods are available.


## 22. Backend / Database Implications

The current EDA suggests that the PostgreSQL design should support:

1. a normalised food representation;
2. multiple source datasets;
3. source provenance;
4. generic and branded foods;
5. nullable GI;
6. explicit GI status;
7. separate GI matching information;
8. search-friendly normalised names;
9. per-100g standardised nutrition values;
10. derived calculations outside the raw source layer.

The database should not require every source to populate every column.

Nullable fields are expected because different datasets provide different attributes.


## 23. Remaining EDA Questions

The following still require investigation:

1. Which GI source will be used operationally for Iteration 1?
2. Can the 2021 International GI dataset be accessed in a practical bulk/API format?
3. Should the open older `glycemic-index` GitHub dataset be used for the first implementation prototype?
4. How many foods overlap between our nutrition sources and GI references?
5. How much Australian branded-product GI coverage is available?
6. What exact search fields are required for acceptable Iteration 1 matching?
7. Which nutrient fields can be reliably standardised to per 100g across all primary sources?
8. How should duplicate foods from multiple datasets be resolved?
9. What threshold should be required before a GI match is treated as reliable?
10. Which Heart Point fields and scoring rules will the team approve?
11. Does user profile information affect any Iteration 1 calculation, or only later personalisation?
12. What minimum dataset size is sufficient for the Iteration 1 implementation demonstration?


## 24. Exploration Log

| Date | Source / Area Checked | What Was Checked | Finding | Decision / Next Action |
|---|---|---|---|---|
| 27 Aug 2026 | AFCD | Food identity, nutrient fields and GI availability | Strong Australian generic-food nutrition coverage; no GI identified in current supplied schema | Use as primary generic nutrition source |
| 27 Aug 2026 | AUSNUT 2023 | Portion, measure and preparation information | Useful household measures and gram conversion information; no GI identified | Use for portion/measure support |
| 27 Aug 2026 | Australian Branded Food Database | Commercial-product structure | Brand, barcode, serving size and core nutrition fields are available | Use as primary Australian branded-food source |
| 27 Aug 2026 | Open Food Facts Australia | Branded product metadata | Broad product metadata and ingredients, but completeness varies | Use as supplementary/fallback source |
| 27 Aug 2026 | CGMacros | GI/GL and glucose-response fields | Contains estimated GI, GL and glucose/AUC variables | Keep for later iAUC/glucose-response modelling |
| 27 Aug 2026 | GI requirement | Whether GI can be calculated from standard nutrition fields | GI cannot be reliably determined from nutrient composition alone | Require tested/reference GI or explicitly return unavailable |
| 27 Aug 2026 | Initial GI matching | Missing-value handling | Need to distinguish matched, unavailable and not-applicable cases | Introduce explicit GI status |
| 28 Aug 2026 | `glycemic-index` GitHub dataset | GI records, commercial food examples and accessibility | Directly accessible; contains published GI values and some Australian commercial products, but nutrition breakdown is limited and source is older | Strong candidate for Iteration 1 prototype GI lookup |
| 28 Aug 2026 | 2021 International GI Tables | Modern GI reference quality and metadata | Broad authoritative tested-GI reference with preparation/manufacturer details for some records | Preferred authoritative GI source if practical integration/access can be confirmed |
| 28 Aug 2026 | Glucofy nutrition dataset | GI and composition in the same row | Contains name, GI, GL, calories, protein, carbohydrate and fat; provenance is based on third-party scraped website data | Useful for experimentation but requires validation before authoritative use |
| 28 Aug 2026 | PredictGL-NC | Potential GI/composition model dataset | Conceptually relevant but direct open access/download not confirmed during current exploration | Do not depend on it for Iteration 1 |
| 28 Aug 2026 | Iteration 1 scope | Team discussion | Iteration 1 is manual/text search and lookup; barcode/image/AI/model workflows are later | Keep current data design focused on text search |
| 28 Aug 2026 | Search approach | Exact products versus broad categories | Exact product matching is preferable, but broader food/category fallback can be acceptable when exact products are absent | Document precision/fallback level rather than requiring universal product coverage |
| 28 Aug 2026 | Database design | Whether all food sources need to be stored identically | One perfect source is unnecessary; multiple sources can feed a normalised schema | Define fixed normalised PostgreSQL columns and preserve provenance |


## 25. Current Iteration 1 Recommendation

Based on the EDA completed so far, the most practical Iteration 1 architecture is:

### Nutrition

**Generic food**
→ AFCD

**Branded Australian food**
→ Australian Branded Food Database

**Supplementary branded food**
→ Open Food Facts Australia

**Portion/measure enrichment**
→ AUSNUT


### GI

**Preferred**
→ authoritative tested GI reference such as the 2021 International GI Tables, if integration access is practical

**Prototype/open fallback**
→ the `glycemic-index` GitHub dataset

Do not attempt to derive a precise GI from basic nutrition values alone.


### GL

Calculate from:

- matched GI;
- and portion-adjusted carbohydrate.


### Heart Point

Calculate later from an agreed project-defined scoring method using validated nutrition inputs.

Do not describe it as a clinical prediction.


### Search

Iteration 1:

**text input → ranked database matches → selected food → structured nutrition/GI output**

Exact product coverage is desirable but not required for every possible input.

Broader food/category matching is acceptable as an explicitly documented fallback.


## 26. Proposed Data Handoff to PostgreSQL Design

The next output from this EDA should be used to support the fixed-column PostgreSQL schema.

Recommended minimum stored structure:

### Identity

- `food_id`
- `food_name`
- `normalized_name`
- `food_type`
- `category`
- `brand_name`
- `barcode`
- `preparation_state`

### Portion

- `serving_size_g`

### Nutrition

- `energy_kj_100g`
- `carbohydrate_g_100g`
- `protein_g_100g`
- `total_fat_g_100g`
- `saturated_fat_g_100g`
- `fibre_g_100g`
- `sodium_mg_100g`
- `ingredients_text`

### GI

- `gi_value`
- `gi_status`
- `gi_source`
- `gi_source_name`
- `gi_match_type`
- `gi_match_confidence`

### Provenance

- `nutrition_source`
- `source_record_id`
- `last_updated`

Derived outputs such as:

- GL;
- portion-adjusted nutrients;
- Heart Point;

should initially remain part of backend calculation logic rather than being treated as original source attributes.


## 27. Current Working Conclusion

The current data sources are sufficient to support a meaningful Iteration 1 text-search and nutrition-lookup prototype.

There is no requirement for a single dataset to contain every required field.

The current recommended source architecture is:

**AFCD**
→ generic nutrition

**AUSNUT**
→ portions and measures

**Australian Branded Food Database**
→ Australian commercial-product nutrition

**Open Food Facts**
→ supplementary/fallback commercial food data

**tested GI reference**
→ GI enrichment

**CGMacros**
→ later glucose-response/iAUC modelling

The largest unresolved challenge is not basic nutrition data availability.

The main challenge is:

> reliably matching nutrition records to an appropriate tested GI reference.

The immediate next step is therefore to:

1. confirm the operational GI source for Iteration 1;
2. inspect overlap/matching feasibility;
3. finalise the normalised column list;
4. hand the agreed field structure to the PostgreSQL/backend design;
5. document search and calculation behaviour based on that fixed structure.

This conclusion should be reviewed with the team before the PostgreSQL schema is finalised.
## 28. Quantitative EDA – Glucofy Dataset

A file-level exploratory data analysis was performed on the Glucofy nutrition dataset to assess its actual structure, completeness, numerical relationships and suitability for DietAegis.

### 28.1 Dataset Size and Structure

The analysed dataset contains:

- 586 records
- 11 columns
- 578 unique food names
- 17 food categories
- approximately 100 KB of raw CSV data

The available columns are:

- `web-scraper-order`
- `web-scraper-start-url`
- `category-href`
- `category`
- `name`
- `glycemic_index`
- `glycemic_load`
- `calories (kcal)`
- `proteins (g)`
- `carbohydrates (g)`
- `fats (g)`

The dataset therefore provides GI, GL and several basic macronutrient values within the same food record, making it useful for analysing relationships between glycaemic measures and nutritional composition.

### 28.2 Data Quality

The quantitative profiling produced the following results:

- Missing values: 0% across all 11 columns
- Fully duplicated rows: 0
- Total records: 586
- Unique food names: 578
- Unique GI values: 65
- Unique GL values: 279
- Unique carbohydrate values: 312
- Unique calorie values: 302
- Unique protein values: 172
- Unique fat values: 174
- Food categories: 17

Although no complete duplicate rows were identified, 586 records contain only 578 unique food names. This indicates that a small number of food names occur more than once even though the complete records are not duplicates.

For DietAegis, this means food-name matching should not assume that a food name uniquely identifies one record. Duplicate-name handling, source tracking and additional matching attributes may be required when the data is integrated into the backend.

### 28.3 Correlation Analysis

Pearson and Spearman correlation analyses were performed on the numerical glycaemic and nutrition fields.

| Variables | Pearson | Spearman |
|---|---:|---:|
| GI vs GL | 0.692 | 0.760 |
| GI vs Carbohydrates | 0.486 | 0.548 |
| GI vs Protein | -0.233 | -0.123 |
| GI vs Fat | -0.295 | -0.158 |
| GL vs Carbohydrates | 0.864 | 0.938 |
| Calories vs Fat | 0.744 | 0.634 |

The strongest observed relationship is between glycemic load and carbohydrate content:

- Pearson correlation = 0.864
- Spearman correlation = 0.938

A relatively strong relationship is also observed between GI and GL:

- Pearson correlation = 0.692
- Spearman correlation = 0.760

GI and carbohydrate show a moderate positive relationship:

- Pearson correlation = 0.486
- Spearman correlation = 0.548

GI has weaker relationships with protein and fat.

### 28.4 Interpretation

The correlation results provide useful evidence for the proposed GI/GL data design.

Glycemic load has a very strong relationship with carbohydrate content, while GI itself has only a moderate relationship with carbohydrate and weaker relationships with protein and fat.

This means that the analysed data does not support deriving a precise GI value directly from basic macronutrient fields alone.

A food with similar carbohydrate, protein and fat values may still have a different GI because GI is influenced by characteristics that are not fully represented by these basic nutritional fields.

Therefore, for Iteration 1, the preferred flow remains:

Food nutrition record  
→ ground-truth/reference GI lookup  
→ portion-adjusted carbohydrate  
→ GL calculation

rather than:

Food nutrition record  
→ direct mathematical GI estimation

This supports the current decision to retain GI as an externally sourced or matched attribute rather than generating it from standard nutrition fields.

### 28.5 Implication for GL Calculation

Unlike GI, GL can be calculated once a reliable GI value and the amount of available carbohydrate for the consumed portion are known.

The conceptual calculation is:

`GL = GI × available carbohydrate in portion / 100`

Therefore, the backend should obtain or calculate:

- reliable GI value
- carbohydrate per 100 g
- user-selected portion weight
- portion-adjusted carbohydrate

before calculating GL.

This means GL should be treated as a derived backend output rather than a required raw field in the primary food database.

### 28.6 Relevance to DietAegis

#### Strengths

The Glucofy dataset has several useful characteristics for the current exploration:

- GI and GL exist in the same records as basic nutrition fields.
- No missing values were identified across the analysed 11 columns.
- No fully duplicated rows were identified.
- Food names and categories are available.
- GI has sufficient variation for exploratory analysis.
- GL has sufficient variation for exploratory analysis.
- The dataset can support testing of GI/GL relationships.
- The dataset can support early schema and integration prototyping.
- It can help validate assumptions about which nutritional fields are useful when GI is available.

#### Limitations

The dataset also has important limitations for DietAegis:

- It contains web-scraping metadata that is not required by the DietAegis production schema.
- It is not specifically structured around the Australian food supply.
- It does not provide a clear Australian branded-product identifier such as GTIN/barcode.
- It does not contain several nutrition fields required for the proposed heart-related analysis, including:
  - fibre
  - sodium
  - saturated fat
- It does not contain detailed ingredient information.
- Food-name duplication exists even though there are no fully duplicated rows.
- Source provenance and authority should be validated before treating its GI values as authoritative ground truth.

Therefore, the dataset is useful for analysis and integration testing, but it cannot independently provide the complete DietAegis food record required for Iteration 1.

### 28.7 Fields Potentially Useful for Integration

The following fields are directly useful or potentially useful for DietAegis:

| Glucofy Field | DietAegis Use | Proposed Action |
|---|---|---|
| `name` | Food identification and matching | Normalise before matching |
| `category` | Food classification | Retain where useful |
| `glycemic_index` | GI enrichment | Retain with source/provenance |
| `glycemic_load` | Validation/reference | Do not rely on as primary stored value |
| `calories (kcal)` | Nutrition comparison | Standardise unit/serving basis |
| `proteins (g)` | Nutrition field | Standardise unit/serving basis |
| `carbohydrates (g)` | GL calculation and nutrition display | Standardise unit/serving basis |
| `fats (g)` | Nutrition field | Standardise unit/serving basis |
| `web-scraper-order` | Collection metadata | Exclude from production food schema |
| `web-scraper-start-url` | Provenance/collection metadata | Do not expose as food attribute |
| `category-href` | Collection metadata | Exclude from production food schema |

This shows that only a subset of the raw dataset columns should be retained during integration.

### 28.8 Proposed Normalisation for this Dataset

Before integration, the Glucofy data should be transformed into a cleaner structure.

Example mapping:

`name`
→ `food_name`
→ `normalized_name`

`category`
→ `category`

`glycemic_index`
→ `gi_value`

`calories (kcal)`
→ standardised energy field

`proteins (g)`
→ standardised protein field

`carbohydrates (g)`
→ standardised carbohydrate field

`fats (g)`
→ standardised fat field

Additional provenance fields should be added:

- `gi_source`
- `nutrition_source`
- `source_record_id`
- `source_dataset`

Web-scraping fields should not be treated as normal food attributes.

### 28.9 Current Integration Role

Based on the quantitative EDA, Glucofy is currently most suitable for:

- GI/GL relationship analysis
- testing data-transformation logic
- testing normalised food records
- testing GI enrichment structures
- testing duplicate-name handling
- informing later cross-dataset matching experiments

It is not currently recommended as:

- the primary Australian generic-food source
- the primary Australian branded-food source
- the sole GI ground-truth database
- the only nutrition source used by the application

### 28.10 Current Decision

The Glucofy dataset should be treated as a supplementary EDA and integration-development dataset.

The quantitative findings reinforce the multi-source architecture already proposed for DietAegis.

The current preferred source structure remains:

**AFCD**
→ Australian generic-food nutrition

**AUSNUT**
→ Australian food nutrition, portions, measures and preparation-related information where applicable

**Australian Branded Food Database**
→ Australian branded/commercial-product data where accessible

**Open Food Facts**
→ supplementary/fallback branded-product information

**Validated tested GI reference**
→ GI enrichment

**CGMacros**
→ later glucose-response/iAUC modelling rather than the Iteration 1 lookup source

The next quantitative EDA step should therefore move from analysis of one dataset to cross-dataset integration analysis.

### 28.11 Next Cross-Dataset EDA

The next analysis should measure how well the available food datasets can actually be combined.

The following should be calculated rather than assumed:

1. Total number of food records in each source.
2. Unique food-name count in each source.
3. Missing-value percentage for fields required by DietAegis.
4. Duplicate and duplicate-name frequency.
5. Exact food-name overlap between datasets.
6. Normalised food-name overlap after cleaning.
7. Fuzzy-match coverage where exact matching fails.
8. GI coverage after matching nutrition records to a GI reference.
9. Number and percentage of unmatched foods.
10. Generic-food versus branded-food matching performance.
11. Availability of the fields required for GL calculation.
12. Availability of the fields required for future Heart Point calculation.

The outputs should include measurable statistics such as:

- `total_foods`
- `unique_foods`
- `exact_matches`
- `normalized_matches`
- `fuzzy_matches`
- `unmatched_foods`
- `exact_match_rate`
- `overall_candidate_match_rate`
- `gi_coverage_rate`
- `duplicate_name_count`

These results can then be used to finalise the PostgreSQL schema, data-management plan and backend merge logic.

### 28.12 EDA Evidence

The quantitative analysis was performed using the reusable EDA script:

`backend/data/eda/dataset_eda.py`

The script currently reports:

- dataset row count
- column count
- column names
- data types
- missing-value percentages
- complete duplicate-row count
- unique-value counts
- Pearson correlations
- Spearman correlations

This provides a reproducible basis for extending the same profiling process to the remaining food datasets.

### 28.13 Working Conclusion

The first quantitative dataset analysis demonstrates that the project should not depend on a single food dataset.

Glucofy provides useful GI, GL and macronutrient information with high completeness in the analysed file, but it lacks several fields and Australian-specific identifiers required by DietAegis.

The observed correlations also support separating GI lookup from GL calculation rather than attempting to mathematically derive GI from basic nutrition values.

The next priority is therefore not further conceptual comparison of datasets, but quantitative cross-dataset analysis to determine actual overlap, matching coverage and merge feasibility.

These results will provide the evidence required to finalise:

- the Iteration 1 source selection;
- the normalised food schema;
- the PostgreSQL field structure;
- the food-source merge strategy;
- the GI matching strategy;
- and the Iteration 1 data-management plan.
## 29. Cross-Dataset Matching Experiment

A quantitative cross-dataset matching experiment was performed between the Glucofy nutrition dataset and the prototype GI reference dataset.

The purpose of this experiment was to measure whether food records from two independently structured datasets could be combined using food-name matching rather than assuming compatibility from their documentation alone.

### 29.1 Datasets Analysed

**Glucofy nutrition dataset**

- 578 unique normalised food names

**Prototype GI reference dataset**

- 112 unique normalised food names

The GI reference used in this experiment is intentionally treated as a prototype reference rather than the final authoritative GI source.

Its relatively small coverage must therefore be considered when interpreting the matching results.

### 29.2 Matching Method

Two matching stages were tested.

#### Stage 1 – Exact Raw-Name Matching

Food names were converted to a consistent case and compared directly.

#### Stage 2 – Normalised Name Matching

Food names were normalised by:

- converting text to lowercase;
- removing accents;
- replacing `&` with `and`;
- removing punctuation;
- collapsing repeated whitespace.

This was used to test whether simple formatting differences were preventing otherwise identical foods from matching.

### 29.3 Matching Results

| Metric | Result |
|---|---:|
| Glucofy unique foods | 578 |
| GI reference unique foods | 112 |
| Exact raw-name matches | 10 |
| Exact raw-name match coverage | 1.73% |
| Normalised-name matches | 11 |
| Normalised-name match coverage | 1.90% |
| Additional matches from normalisation | 1 |
| Unmatched Glucofy foods | 567 |
| Unmatched rate | 98.10% |

Basic text normalisation therefore increased the number of matched foods from 10 to 11.

The improvement was small, indicating that punctuation and text formatting differences alone do not explain the limited overlap between these datasets.

### 29.4 Example Successful Matches

Examples of foods successfully matched between the two datasets include:

- Green peas
- Chickpeas
- Couscous
- Watermelon
- Grapes, black
- Grapefruit
- Raisins
- Apple juice, unsweetened
- Hamburger bun
- Shortbread
- Pumpernickel bread

These examples demonstrate that direct matching is technically possible when food descriptions are sufficiently similar.

### 29.5 Interpretation

The experiment produced only 1.90% normalised-name coverage.

However, this result should not be interpreted as meaning that 98.10% of foods are inherently impossible to match to GI data.

Two separate limitations contribute to the low result:

1. **Limited GI reference coverage**

   The prototype GI reference contains only 112 unique foods compared with 578 foods in the Glucofy dataset.

   Therefore, many Glucofy foods have no possible equivalent in the reference dataset regardless of the matching algorithm used.

2. **Different food naming conventions**

   Independent food datasets describe foods at different levels of specificity.

   Differences may include:

   - preparation method;
   - brand information;
   - serving description;
   - food category;
   - punctuation;
   - ingredient wording;
   - additional descriptive terms.

The current result therefore shows that simple exact or basic normalised name matching is insufficient for production GI enrichment.

It does not demonstrate that GI enrichment itself is infeasible.

### 29.6 Implication for the DietAegis Data Plan

The experiment provides evidence that DietAegis should not implement GI enrichment as a simple database join on food name.

A production matching strategy should instead consider multiple matching attributes where available.

Potential matching fields include:

- normalised food name;
- brand/manufacturer;
- preparation state;
- food category;
- barcode/GTIN for branded products;
- ingredient information;
- serving or portion information.

The backend should also preserve GI provenance and matching confidence rather than treating every candidate match as equivalent.

### 29.7 Proposed Matching States

A future backend integration could distinguish between:

- `exact_match`
- `normalised_match`
- `fuzzy_candidate`
- `manual_or_verified_match`
- `unmatched`
- `not_applicable`

GI values should only be returned as confirmed values when the matching method provides sufficient confidence.

Low-confidence fuzzy candidates should not automatically be presented as authoritative GI values.

### 29.8 Merge Feasibility

The experiment confirms that the two datasets can technically be merged after normalising their schemas and creating a common food-name field.

However, the low direct overlap means that the merge should be treated as an enrichment operation rather than a full one-to-one join.

The preferred architecture is therefore:

Primary nutrition record  
→ standardised food identity  
→ attempt GI enrichment  
→ retain GI value only when sufficiently reliable  
→ preserve source and matching method  
→ return GI unavailable when no reliable match exists

This is preferable to forcing every nutrition record to contain a GI value.

### 29.9 Output Artifacts

The experiment generated the following reproducible outputs:

`cross_dataset_match_results.csv`

Contains the nutrition records together with GI-reference fields where a normalised match was found.

`cross_dataset_unmatched_foods.csv`

Contains food records that did not receive a normalised GI match.

`cross_dataset_match_output.txt`

Contains the quantitative summary and example matches.

The matching logic is implemented in:

`backend/data/eda/cross_dataset_match.py`

### 29.10 Current Decision

The current evidence supports the following decisions:

1. Simple exact-name matching is insufficient for GI integration.
2. Basic text normalisation provides only a small improvement.
3. A larger validated GI reference source is required before production GI coverage can be estimated.
4. Matching should use multiple food attributes rather than food name alone where possible.
5. GI source and matching method should be retained in the backend schema.
6. Unmatched records should return GI as unavailable rather than receiving an invented or weakly inferred value.
7. Fuzzy matching should be explored as a candidate-generation method, but low-confidence fuzzy results should not automatically become ground-truth GI values.

### 29.11 Next Quantitative Step

The next experiment will evaluate fuzzy food-name matching for currently unmatched records.

The aim is to measure:

- how many additional candidate matches fuzzy matching can identify;
- similarity-score distributions;
- the effect of different confidence thresholds;
- examples of correct and incorrect fuzzy matches;
- whether food category information can reduce false positives.

This will help determine whether fuzzy matching is suitable for candidate generation before a final GI integration strategy is selected.
## 30. Fuzzy Matching Threshold Experiment

Following the exact and normalised matching experiment, fuzzy string matching was evaluated on the food records that remained unmatched.

The purpose of this experiment was to determine whether fuzzy food-name matching could improve candidate GI coverage, and to assess how sensitive the results are to different similarity thresholds.

### 30.1 Experiment Input

The experiment used:

- 578 unique Glucofy food names
- 11 foods already matched using exact/normalised matching
- 567 foods entering fuzzy matching
- 112 unique foods in the prototype GI reference dataset

Fuzzy matching was performed using RapidFuzz `WRatio`.

The fuzzy result is treated only as a candidate match and not as an authoritative GI match.

### 30.2 Threshold Results

| Similarity Threshold | Fuzzy Candidates | % of Previously Unmatched Foods | Overall Candidate Coverage |
|---|---:|---:|---:|
| >= 95 | 6 | 1.06% | 2.94% |
| >= 90 | 60 | 10.58% | 12.28% |
| >= 85 | 307 | 54.14% | 55.02% |
| >= 80 | 314 | 55.38% | 56.23% |

The overall candidate coverage includes the 11 records already matched through exact or normalised matching.

### 30.3 Similarity Score Distribution

| Similarity Score Range | Candidate Count |
|---|---:|
| 95–100 | 6 |
| 90–95 | 54 |
| 85–90 | 247 |
| 80–85 | 7 |
| 70–80 | 21 |
| Below 70 | 232 |

A substantial concentration of fuzzy candidates occurs in the 85–90 range.

The candidate count increases from 60 at a threshold of 90 to 307 at a threshold of 85.

This large increase suggests that lowering the threshold introduces many weak or ambiguous string-based similarities rather than only recovering clearly equivalent food descriptions.

### 30.4 Initial Quality Observation

Manual inspection of the fuzzy output identified both plausible and potentially incorrect candidate matches.

Examples of plausible candidates include:

- `Muesli` → `Muesli, average`
- `Brown rice` → `Brown rice, steamed`
- `Ice cream` → `Ice cream, regular, average`

However, fuzzy matching also produced semantically questionable candidates such as:

- `Syrup` → `Peach, canned in light syrup`
- `Sugar` → `Banana cake, made with sugar`

These examples demonstrate that a high string-similarity score does not necessarily indicate that two records represent the same food.

A food name appearing as a token inside another description can produce a high score while referring to a different food item.

### 30.5 Interpretation

The experiment demonstrates that fuzzy matching can substantially increase candidate coverage, but coverage alone is not an appropriate measure of matching quality.

In particular:

- a threshold of 95 produces very few additional candidates;
- a threshold of 90 produces a moderate number of candidates;
- reducing the threshold to 85 causes a very large increase in candidates;
- some candidates at approximately 90 similarity are already semantically incorrect.

Therefore, no production fuzzy threshold should be selected from coverage statistics alone.

Precision must first be estimated through manual review of candidate matches.

### 30.6 Implication for GI Integration

Fuzzy food-name matching should currently be treated as a candidate-generation mechanism rather than a direct GI assignment mechanism.

The proposed process is:

Unmatched nutrition food  
→ fuzzy candidate generation  
→ similarity score  
→ additional attribute checks  
→ verification / confidence decision  
→ GI enrichment only when sufficiently reliable

Additional attributes that may improve verification include:

- food category
- preparation state
- brand/manufacturer
- barcode/GTIN
- serving information
- ingredient information

A fuzzy name match alone should not automatically populate an authoritative GI value.

### 30.7 Current Threshold Position

At this stage:

- `>=95` may represent a high-confidence candidate group, but the sample size is very small.
- `>=90` is a useful candidate-review range but cannot yet be treated as automatically valid.
- `>=85` produces too many additional candidates to be accepted without substantial validation.
- thresholds below 85 are not currently considered appropriate for automatic GI enrichment.

The final threshold remains **TBC pending manual validation**.

### 30.8 Next Validation Step

The next step is to manually review the fuzzy candidates with similarity scores of 90 or above.

Each candidate should be classified as:

- `correct_match`
- `possible_match`
- `incorrect_match`

The review will then be used to calculate approximate precision for the >=95 and >=90 threshold groups.

This will provide a more meaningful basis for selecting a safe matching policy than candidate coverage alone.

### 30.9 Output Artifacts

The fuzzy matching experiment generated:

`fuzzy_match_candidates.csv`

Contains the best fuzzy GI-reference candidate for each previously unmatched Glucofy food together with similarity score and reference GI information.

`fuzzy_match_summary.txt`

Contains threshold coverage statistics and similarity-score distribution.

The reproducible analysis logic is implemented in:

`backend/data/eda/fuzzy_dataset_match.py`
## 31. First-Pass Manual Review of Fuzzy Candidates

A first-pass semantic review was conducted for all 60 fuzzy-match candidates with similarity scores of 90 or above.

Each candidate was classified as:

- `correct_match`
- `possible_match`
- `incorrect_match`

This review is intended as an initial semantic quality check rather than final team validation.

### 31.1 Review Results

| Review Label | Count | Percentage |
|---|---:|---:|
| Correct match | 12 | 20.0% |
| Possible match | 30 | 50.0% |
| Incorrect match | 18 | 30.0% |
| Total | 60 | 100.0% |

Using only confirmed `correct_match` records:

**Strict precision @90 = 12 / 60 = 20.0%**

If both `correct_match` and `possible_match` are retained as candidates requiring further verification:

**Candidate acceptability @90 = 42 / 60 = 70.0%**

### 31.2 Results for Similarity >=95

Six candidates had similarity scores of 95 or above.

| Review Label | Count |
|---|---:|
| Correct match | 2 |
| Possible match | 3 |
| Incorrect match | 1 |

Therefore:

**Strict precision @95 = 2 / 6 = 33.3%**

**Candidate acceptability @95 = 5 / 6 = 83.3%**

The small number of >=95 records means this result should not be interpreted as a stable estimate of production matching accuracy.

### 31.3 Key Finding

The manual review confirms that string similarity alone is not sufficient for automatic GI assignment.

Even among candidates with similarity scores between 90 and 95, semantic mismatches occur.

Examples include:

- `Hamburger` → `Hamburger bun`
- `Pineapple Juice (unsweetened)` → `Apple juice, unsweetened`
- `Banana` → `Banana cake, made with sugar`
- `Cream` → `Cream of Wheat`
- `Glucose` → `Lucozade`
- `Sugar` → `Banana cake, made with sugar`

These cases demonstrate that high lexical similarity does not guarantee food identity.

### 31.4 Data-Management Implication

The current evidence supports using fuzzy matching only for candidate generation.

The proposed matching policy is:

Exact / normalised match
→ potentially high-confidence match

Unmatched record
→ fuzzy candidate generation
→ similarity score
→ semantic / attribute verification
→ GI assignment only if sufficiently reliable

The verification stage should use additional attributes where available, including:

- food category
- preparation state
- brand/manufacturer
- barcode/GTIN
- ingredient information
- portion or serving information

### 31.5 Current Recommendation

Based on the current experiment:

1. Do not automatically assign GI from a fuzzy food-name match.
2. Do not select a production threshold based on similarity score alone.
3. Use fuzzy matching to generate candidate records for additional verification.
4. Preserve the matching method and confidence in the backend schema.
5. Return GI as unavailable where no sufficiently reliable match exists.
6. Obtain team review before treating the first-pass semantic labels as final validation.

The current recommended architecture remains:

Nutrition record
→ standardised food identity
→ exact/normalised lookup
→ optional fuzzy candidate generation
→ attribute verification
→ verified GI enrichment
→ GL calculation
