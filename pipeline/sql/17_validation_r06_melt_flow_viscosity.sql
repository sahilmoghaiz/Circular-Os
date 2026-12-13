-- VALIDATION RULE R06 - MELT FLOW / VISCOSITY MUST BE MEANINGFUL
-- Input : silver.listings_cleaned
-- Output: rows added to silver.quarantine, plus a reworded rule description
-- Three problems are caught (one quarantine row per problem):
--   a) melt flow <= 0
--   b) intrinsic viscosity <= 0
--   c) melt flow given WITHOUT its test temperature or load
-- Verified on seed 42: 14 rows (12 dropped conditions + 2 impossible values).

USE silver;

UPDATE validation_rules
SET description = 'Melt flow or intrinsic viscosity is zero or negative, or melt flow is given without its test temperature and load'
WHERE rule_code = 'R06';

DELETE FROM quarantine WHERE rule_code = 'R06';

INSERT INTO quarantine (listing_id, rule_code, reason, offending_value, _bronze_row_id)
SELECT listing_id, 'R06', 'Melt flow must be greater than zero',
       CAST(declared_mfi AS CHAR), _bronze_row_id
FROM listings_cleaned
WHERE declared_mfi IS NOT NULL AND declared_mfi <= 0
UNION ALL
SELECT listing_id, 'R06', 'Intrinsic viscosity must be greater than zero',
       CAST(declared_iv_dl_g AS CHAR), _bronze_row_id
FROM listings_cleaned
WHERE declared_iv_dl_g IS NOT NULL AND declared_iv_dl_g <= 0
UNION ALL
SELECT listing_id, 'R06', 'Melt flow given without its test temperature and/or load',
       CAST(declared_mfi AS CHAR), _bronze_row_id
FROM listings_cleaned
WHERE declared_mfi IS NOT NULL AND declared_mfi > 0
  AND (declared_mfi_temp_c IS NULL OR declared_mfi_load_kg IS NULL);

SELECT listing_id, reason, offending_value
FROM quarantine WHERE rule_code = 'R06' ORDER BY listing_id;
