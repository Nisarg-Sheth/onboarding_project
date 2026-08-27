# GI/GL & Heart-Point Data Exploration

## 1. Purpose

This document records the initial exploratory data analysis for the GI/GL and heart-related components of DietAegis.

The purpose is to determine:

- what each current data source can provide;
- which fields are usable for Iteration 1;
- what data is currently missing;
- whether an additional ground-truth GI source is required;
- how GI data may be integrated with existing nutrition records;
- which fields may support the future heart-point calculation;
- and which data may later be useful for model development.

This is an exploratory artifact rather than a final data-management design. Findings will be updated as additional data sources are investigated and validated.


## 2. Initial EDA Questions

| EDA Question | Current Finding | Implication for Iteration 1 |
|---|---|---|
| Can GI be reliably derived from nutrition values alone? | No. GI is normally determined through standardised testing and cannot be reliably inferred from nutrient composition alone. | Do not calculate or AI-generate a precise GI value from nutrition fields. |
| Do our current food-lookup datasets contain GI in the same food record? | No GI field has been identified in the current AFCD, AUSNUT, Australian Branded Food Database or Open Food Facts schemas supplied to the team. | An additional GI reference layer is required where GI-based insight is needed. |
| Does CGMacros contain GI-related data? | Yes. The current team schema contains an estimated GI field, GL and glucose-response variables. | Keep CGMacros separate from normal Iteration 1 food lookup; use it for later glucose-response/iAUC modelling work. |
| Can commercial/branded foods have tested GI values? | Yes, some branded/commercial foods may have experimentally tested GI values, but coverage is not expected to be complete. | Commercial GI coverage needs to be explored and compared with our Australian branded-food records. |
| What happens when no reliable GI record can be found? | Nutrition and composition data may still be available even when GI is not. | Return GI as unavailable rather than inventing a value. |
| Is GI relevant to every food? | GI is generally not assigned to foods containing little or no available carbohydrate because there may be insufficient carbohydrate to produce a meaningful glycaemic response. | Distinguish GI not applicable from GI unavailable. |
| What data may be useful for later prediction? | Food components, portion/grams, carbohydrate and other nutrient variables may be useful as model inputs. | Preserve structured composition data even when a GI value is unavailable. |


## 3. Proposed GI/GL Integration

The current proposed Iteration 1 flow is:

Food search  
→ Identify matching nutrition record  
→ Retrieve food and nutrient data  
→ Retrieve portion / weight information  
→ Attempt ground-truth GI matching  
→ Determine GI status  
→ Calculate portion-adjusted carbohydrate  
→ Calculate GL when GI is available  
→ Retrieve heart-related nutrition fields  
→ Return structured backend response


## 4. GI Status Handling

For backend integration, GI should not be treated as a simple nullable number.

Three states are proposed:

### `GI_MATCHED`

A reliable tested GI value has been matched to the food record.

Expected supporting information may include:

- GI value;
- GI source;
- matched source food/product name;
- preparation state where relevant;
- match method or confidence.

### `GI_UNAVAILABLE`

The food contains relevant carbohydrate, but no sufficiently reliable GI match was found.

The backend should not generate a precise replacement GI value for Iteration 1.

### `GI_NOT_APPLICABLE`

The food contains little or no available carbohydrate and therefore a GI value may not be meaningful or normally assigned.

This should be distinguished from a missing-data case.


## 5. Source-to-Column Analysis

### 5.1 Purpose

The purpose of this analysis is to identify which current data sources can provide the fields required by the DietAegis backend and to identify the remaining gaps.

Two requirements are considered separately:

### Iteration 1 food lookup and calculation

Iteration 1 requires data that can support:

- food identification;
- manual food search;
- nutrition retrieval;
- portion / weight adjustment;
- ground-truth GI lookup where available;
- GL calculation;
- and future heart-related scoring inputs.

### Later model-training requirements

Later model development may require records containing:

- useful food-composition features;
- measured or labelled outcomes;
- and sufficient context to interpret the food or meal.

Composition-only records may still be useful for food lookup or feature enrichment, but they do not independently provide the target label required for supervised model training.


### 5.2 Current Source-to-Column Matrix

Legend:

- **Yes** = field is present in the current team-supplied schema.
- **No** = field is not present in the current team-supplied schema.
- **Partial** = some relevant information exists but may not be consistently structured.
- **TBC** = not confirmed from the current supplied schema and requires further verification.

| Source | Food ID / Name | Brand / Barcode | Preparation State | Portion / Weight | Carbohydrate | Saturated Fat | Fibre | Sodium | Ingredients |
|---|---|---|---|---|---|---|---|---|---|
| AFCD | Yes | No | Partial – preparation/raw/cooked state may appear in the food description | Nutrients are provided on a per-100g basis; user portion conversion still required | Yes | TBC | Yes | Yes | No |
| AUSNUT 2023 | Yes | No | Yes – food description and modifiers may contain preparation information | Yes – household measure, gram weight, density and edible-portion information | TBC in current supplied schema | TBC | TBC | TBC | No |
| Australian Branded Food Database | Yes | Yes – brand and GTIN barcode | Yes | Yes – manufacturer serving size | Yes | Yes | TBC | Yes | Yes |
| Open Food Facts Australia | Yes | Yes – brand and barcode | Partial – preparation/state tags may be available | Yes – package quantity and serving size where available | Yes | TBC | Yes | TBC | Yes |
| CGMacros | Yes | No / limited | Yes | Yes | Yes | TBC | TBC | TBC | TBC |


### 5.3 GI, GL and Glucose-Response Availability

| Source | GI | GL | Glucose / AUC Response | Proposed Role |
|---|---|---|---|---|
| AFCD | No GI field identified in current schema | No | No | Core generic-food nutrition source |
| AUSNUT 2023 | No GI field identified in current schema | No | No | Portion and household-measure support |
| Australian Branded Food Database | No GI field identified in current schema | No | No | Primary Australian branded/commercial food lookup |
| Open Food Facts Australia | No reliable ground-truth GI field identified | No reliable GL field identified | No | Supplementary/fallback branded-product source |
| CGMacros | Yes – estimated GI field in current schema | Yes | Yes – baseline glucose, peak glucose, time-to-peak and AUC-related data | Later glucose-response/iAUC model development |


### 5.4 Initial Data Gap

The main data gap identified so far is that the datasets best suited to Iteration 1 food lookup do not currently provide GI in the same food records.

Current situation:

- **AFCD** provides strong generic-food nutrition information but no GI field has been identified in the current supplied schema.
- **AUSNUT 2023** provides useful household measure and portion information but no GI field has been identified.
- **Australian Branded Food Database** provides Australian commercial-product identity, serving and nutrition fields, but no GI field has been identified.
- **Open Food Facts Australia** provides useful supplementary product metadata but does not provide a reliable tested-GI layer.
- **CGMacros** contains GI-related and glucose-response variables but serves a different purpose and is currently intended for later prediction/model work.

Therefore, an additional **ground-truth GI reference source** needs to be investigated.


## 6. Proposed Iteration 1 Source Integration

### 6.1 Generic Foods

Proposed source priority:

1. **AFCD**
   - food identity;
   - core nutrient values;
   - generic/raw/cooked food information where available.

2. **AUSNUT 2023**
   - household measures;
   - gram weights;
   - preparation/modifier information;
   - portion conversion support.

3. **External GI reference**
   - tested GI value where a reliable food/preparation match can be established.


### 6.2 Branded / Commercial Foods

Proposed source priority:

1. **Australian Branded Food Database**
   - Australian product identity;
   - GTIN/barcode;
   - brand;
   - serving size;
   - nutrition panel values;
   - ingredients.

2. **Open Food Facts Australia**
   - supplementary/fallback branded-product information;
   - barcode;
   - brand;
   - serving information;
   - nutrients;
   - ingredients;
   - product metadata.

3. **External GI reference**
   - tested GI value where a reliable commercial-product match can be established.


### 6.3 Proposed Matching Flow

Food search  
→ Determine generic vs branded food  
→ Retrieve primary nutrition record  
→ Normalise food name and relevant metadata  
→ Query GI reference  
→ Evaluate match quality  
→ Assign GI status  
→ Adjust carbohydrate to user portion  
→ Calculate GL if GI is matched  
→ Retrieve heart-related nutrient fields  
→ Return structured backend response


## 7. Potential GI Matching Fields

The GI integration is likely to require more than food-name matching.

Potential matching fields include:

- normalised food name;
- product name;
- brand/manufacturer;
- country;
- preparation method;
- raw/cooked state;
- serving information;
- food category;
- and other product descriptors.

### Generic food example

Nutrition record:

`White rice, boiled`

Potential GI match should ideally consider:

- food type;
- preparation method;
- cooked state.

### Branded food example

Nutrition record:

`Brand X Wholegrain Bread`

Potential GI match should ideally consider:

- brand;
- exact or near-exact product name;
- product type;
- country/market;
- and preparation where relevant.

A loose name-only match should not automatically be treated as ground truth.


## 8. Proposed Matching Outcome

A future GI mapping record could contain fields such as:

| Field | Purpose |
|---|---|
| `food_id` | Internal DietAegis food identifier |
| `gi_value` | Matched GI value |
| `gi_source` | Source of the tested GI |
| `source_food_name` | Food/product name in GI source |
| `match_type` | Exact, branded, generic/preparation-aware, etc. |
| `preparation_state` | Relevant preparation information |
| `country` | Country/market where relevant |
| `match_confidence` | Internal indicator of match reliability |
| `gi_status` | MATCHED / UNAVAILABLE / NOT_APPLICABLE |

This is a proposed integration structure only and is not yet a confirmed database schema.


## 9. GL Feasibility

GL can be treated differently from GI.

Once a reliable GI value and the available carbohydrate amount for the consumed portion are available, GL can be calculated by the application.

Therefore:

- GI requires a reliable reference value;
- carbohydrate comes from the nutrition data;
- portion size is applied to the carbohydrate value;
- GL is then derived from GI and portion-adjusted carbohydrate.

The main technical uncertainty is therefore the GI matching step rather than the GL calculation itself.


## 10. Heart-Point Feasibility

No existing "heart-point" value has been identified in the current datasets.

The heart-point concept should therefore be treated as a **project-defined indicator** rather than an existing clinical measurement.

Potential input fields currently relevant to exploration include:

- saturated fat;
- fibre;
- sodium;
- total fat;
- other nutrient variables where justified;
- ingredient information where useful.

The scoring method and weighting have not yet been finalised.

Further work is required to determine:

- which variables should be included;
- whether an existing validated nutrition-scoring framework can be adapted;
- how conflicting nutritional characteristics should be represented;
- how the score should be explained to users;
- and how to avoid presenting the result as a clinical prediction of cholesterol or LDL.


## 11. Model-Training Data Requirement

The later model requirement should be treated separately from the Iteration 1 food-lookup requirement.

A potentially useful labelled training record may include:

- food/product name;
- brand/manufacturer where relevant;
- preparation method;
- portion weight;
- carbohydrate;
- protein;
- fat;
- fibre;
- other relevant food-composition variables;
- GI where relevant;
- glucose-response or iAUC output where required;
- source/test information.

### Important distinction

A food-composition dataset without the required outcome label may still be useful for:

- nutrition lookup;
- food-component enrichment;
- matching;
- or feature construction.

However, it cannot independently provide labelled examples for supervised prediction of that outcome.

CGMacros is currently the team's main candidate for later glucose-response/iAUC modelling.

Further exploration is required to determine whether an additional dataset containing both detailed food composition and suitable GI/glucose-response labels is required.


## 12. Data Required for Future Missing-Food Prediction

For later iterations, foods that cannot be directly matched may potentially be represented using a structured component breakdown rather than asking AI to directly predict precise medical/numerical outcomes.

Potential structured inputs may include:

- component/ingredient name;
- estimated grams of each component;
- carbohydrate;
- protein;
- fat;
- fibre;
- preparation method;
- total portion size.

A possible later flow is:

Food/image input  
→ AI-assisted component identification  
→ Estimated component quantities  
→ Map components to known nutrition records  
→ Generate structured numerical feature set  
→ Pass features to model  
→ Predict glucose-response/iAUC-related output  
→ Present result as an estimate with appropriate uncertainty

This is outside the current Iteration 1 scope and is documented only as a future integration consideration.


## 13. Remaining EDA Questions

The following questions still require investigation:

1. Which ground-truth GI source is technically accessible and usable by the project?
2. Which source provides experimentally tested GI rather than estimated GI?
3. Does the source include commercial/branded products?
4. How many Australian commercial products are represented?
5. Does it include brand/manufacturer information?
6. Does it include preparation information?
7. Does it include sufficient food-composition information alongside GI?
8. Can its records be matched reliably to AFCD/AUSNUT?
9. Can its commercial records be matched reliably to Australian Branded Food Database records?
10. What percentage of our expected food types could realistically receive a reliable GI match?
11. How should ambiguous matches be handled?
12. What backend response should be returned when GI is unavailable?
13. Which fields should be retained for later ML integration?
14. Which nutrition variables should form the heart-point indicator?
15. What scoring logic should be used for conflicting glucose-related and heart-related characteristics?


## 14. Exploration Log

This log records the analysis completed during the EDA process so that later design and data-management decisions can be traced back to their evidence.

| Date | Source / Area Checked | What Was Checked | Finding | Decision / Next Action |
|---|---|---|---|---|
| 27 Aug 2026 | AFCD | Food identity, nutrient fields and GI availability | Strong generic-food nutrition coverage; no GI field identified in current team schema | Use as primary generic nutrition source and investigate external GI enrichment |
| 27 Aug 2026 | AUSNUT 2023 | Portion, measure and preparation information | Household measures, weights, density and preparation information are useful for portion handling; no GI field identified | Use to support portion/measure conversion |
| 27 Aug 2026 | Australian Branded Food Database | Australian commercial-product fields | Provides brand, barcode, serving size, carbohydrate, saturated fat, sodium and ingredients in the current schema | Use as primary Australian branded-food lookup source |
| 27 Aug 2026 | Open Food Facts Australia | Branded-product metadata and nutrients | Provides barcode, brand, serving information, nutrient values and ingredients, but completeness may vary | Treat as supplementary/fallback branded-food source |
| 27 Aug 2026 | CGMacros | GI/GL and glucose-response variables | Current schema contains estimated GI, GL, baseline/peak glucose, time-to-peak and AUC-related variables | Keep for later glucose-response/iAUC model work rather than Iteration 1 lookup |
| 27 Aug 2026 | Ground-truth GI source | Commercial/branded product coverage | Investigation in progress | Identify candidate GI sources, confirm accessibility and assess Australian commercial-product overlap |


## 15. Current Working Conclusion

The current data sources appear sufficient to support much of the Iteration 1 food-search, nutrition and portion workflow.

The most important unresolved dependency is **ground-truth GI coverage and integration**.

Current working source roles are:

- **AFCD** → generic-food nutrition;
- **AUSNUT 2023** → household portions and measures;
- **Australian Branded Food Database** → primary Australian branded/commercial foods;
- **Open Food Facts Australia** → supplementary/fallback branded-product data;
- **CGMacros** → later glucose-response/iAUC modelling;
- **Ground-truth GI reference** → still to be identified and validated.

The next EDA step is therefore to compare candidate ground-truth GI sources according to:

- accessibility;
- tested-GI reliability;
- commercial-product coverage;
- Australian-product coverage;
- available matching fields;
- food-composition detail;
- and technical integration feasibility.completeness may vary | Consider as supplementary/fallback source |
| 27 Aug 2026 | CGMacros | GI/GL and glucose-response variables | Contains GI-related, GL and glucose/AUC variables | Keep for later model exploration rather than Iteration 1 food lookup |
| 27 Aug 2026 | Ground-truth GI source | Commercial-product GI coverage | In progress | Compare candidate GI sources and assess Australian-product overlap |
