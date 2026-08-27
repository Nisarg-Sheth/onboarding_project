# GI/GL & Heart-Point Data Exploration

## 1. Initial EDA Questions

| EDA Question | Current Finding | Implication for Iteration 1 |
|---|---|---|
| Can GI be mathematically derived from nutrition values? | No. GI should come from experimentally tested ground-truth data. | Do not calculate or AI-generate GI. |
| Do our current nutrition datasets contain GI? | Most food datasets do not contain GI in the same food row. CGMacros contains GI-related fields but is intended for later model work. | An additional GI reference source is required. |
| Can commercial/branded foods have ground-truth GI? | Yes, some commercial products have experimentally tested GI values, but coverage is incomplete. | Need to explore overlap with Australian branded foods. |
| What happens when GI cannot be matched? | The food may still have useful nutrition and composition data. | Mark GI as unavailable rather than inventing a value. |
| What if GI is not applicable? | Some foods with very low/no available carbohydrate may not require a GI value. | Distinguish GI unavailable from GI not applicable. |
| What data may be useful for later prediction? | Food components, grams, carbohydrate and other nutrient fields. | Preserve structured composition data for later ML integration. |

## 2. Proposed GI/GL Integration

Food search  
→ Nutrition database match  
→ GI reference match  
→ GI status/source  
→ Portion-adjusted carbohydrate  
→ GL calculation  
→ Heart-related calculation  
→ Structured backend response

## 3. GI Status

For backend integration, GI should be represented using three states:

- Ground-truth GI matched
- GI unavailable
- GI not applicable

## 4. Next Exploration

- Identify suitable ground-truth GI datasets
- Check branded/commercial food coverage
- Assess matching between GI records and AFCD/AUSNUT/branded foods
- Identify fields needed for reliable matching
- Explore heart-point calculation inputs
