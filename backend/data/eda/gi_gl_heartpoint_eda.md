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
