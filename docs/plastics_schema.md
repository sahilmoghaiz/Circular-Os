# Plastics schema (version 1.1, draft)

Table definitions for the plastics pilot industry (PET, HDPE, PP).
This is the template for the other industries, which will follow the same
four-table pattern with their own properties.

## Design principle

Keep what is *true* separate from what the pipeline *sees*.

| Layer | Contains | Visible to |
|---|---|---|
| Ground truth | Real property values for each listing | Generator and evaluation only |
| Supplier listing | Values the supplier declares | Pipeline |
| Document | Synthetic datasheet or certificate | Pipeline (extraction input) |
| Extraction result | Extracted values with evidence and uncertainty | Pipeline (output) |

Evaluation compares allocations built from extraction results against ground
truth, so real constraint violations can be counted.

## Notes from real datasheets

- MFI does not apply to PET. Real PET flake sheets grade by intrinsic
  viscosity (IV, in dL/g) instead, so PET listings leave the MFI fields empty
  and use the IV field. MFI applies to HDPE and PP only.
- Melt flow index (MFI) is only meaningful with its test conditions
  (temperature and load). Real sheets use different conditions
  (for example 190 C / 2.16 kg for HDPE, 230 C / 2.16 kg for PP), and a
  single sheet can list several MFI values. MFI therefore always carries
  `temp_c` and `load_kg`.
- Units vary between sheets (percent, ppm, mg/kg). The clean layer stores
  canonical units.
- Version 1 uses a single contamination figure (percent). A separate PVC-in-PET
  field (ppm) may be added later.

## Table 1: supplier_listings

What the supplier declares.

| Field | Type | Rule |
|---|---|---|
| listing_id | text | required, unique |
| company_id | text | required, used to notify the poster of rejections |
| polymer_type | text | required, one of PET, HDPE, PP |
| form | text | required, one of flakes, pellets, bales, regrind |
| source_type | text | one of post-industrial, post-consumer |
| quantity_kg | number | required, greater than 0 |
| location | text | required |
| price_type | text | required, one of free, fixed, negotiable |
| price_per_kg | number | required if fixed, empty if free |
| declared_moisture_pct | number | 0 to 100 |
| declared_contamination_pct | number | 0 to 100 |
| declared_iv_dl_g | number | PET only, greater than 0 |
| declared_mfi | number | HDPE and PP only, greater than 0 |
| declared_mfi_temp_c | number | required if declared_mfi is present |
| declared_mfi_load_kg | number | required if declared_mfi is present |
| declared_color | text | one of clear, mixed, white, blue, green, black, other |
| posted_at | timestamp | required, not in the future |

## Table 2: ground_truth

Generator and evaluation only. Never read by the pipeline.

Same quality fields as supplier_listings, prefixed `true_` instead of
`declared_`, one row per listing:
`listing_id`, `true_moisture_pct`, `true_contamination_pct`, `true_iv_dl_g`
(PET only), `true_mfi`, `true_mfi_temp_c`, `true_mfi_load_kg` (HDPE and PP
only), `true_color`.

## Table 3: documents

Synthetic datasheet or certificate for each listing.

| Field | Type | Notes |
|---|---|---|
| document_id | text | unique |
| listing_id | text | links to supplier_listings |
| doc_type | text | clean, messy, missing_field, conflicting_values, scan_like |
| file_path | text | location of the generated file |

## Table 4: extraction_results

One row per listing per property (long format), which keeps the design
flexible across industries.

| Field | Notes |
|---|---|
| listing_id, document_id, property_name | which value this row is about |
| value, unit, test_conditions | what was extracted |
| evidence_text, evidence_location | supporting quote and where it was found |
| status | found, missing, conflicting |
| agreement | how many of N repeated extraction runs gave the same value |
| declared_value | what the supplier declared |
| declared_vs_extracted_gap | distance between declared and extracted |
| uncertainty | derived from the signals above, not the model's own confidence |

## Open items

- Realistic value ranges per polymer must come from real, cited sources, not
  from guesses.
- The formula combining the uncertainty signals is to be decided and tested
  in experiments.
