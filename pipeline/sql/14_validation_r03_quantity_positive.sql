-- =====================================================================
-- 14: VALIDATION RULE R03 - QUANTITY IS ZERO OR NEGATIVE
-- Input : silver.listings_cleaned
-- Output: rows added to silver.quarantine
-- A missing quantity (NULL) is NOT handled here. R01 already catches it.
-- =====================================================================

USE silver;

DELETE FROM quarantine WHERE rule_code = 'R03';

INSERT INTO quarantine (listing_id, rule_code, reason, offending_value, _bronze_row_id)
SELECT listing_id,
       'R03',
       'Quantity must be greater than zero',
       CAST(quantity_kg AS CHAR),
       _bronze_row_id
FROM listings_cleaned
WHERE quantity_kg IS NOT NULL
  AND quantity_kg <= 0;

SELECT listing_id, reason, offending_value FROM quarantine WHERE rule_code = 'R03' ORDER BY listing_id;
