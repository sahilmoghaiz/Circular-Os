-- =====================================================================
-- 16: VALIDATION RULE R05 - MOISTURE / CONTAMINATION NOT A VALID PERCENTAGE
-- Input : silver.listings_cleaned
-- Output: rows added to silver.quarantine (one row per bad value)
-- A percentage below 0 or above 100 is impossible. This is NOT the same as
-- "unusual". A moisture of 3% is merely poor quality and belongs to the
-- plausibility warning W01 (later), not here.
-- Blank values (NULL) are fine: these fields are optional.
-- =====================================================================

USE silver;

DELETE FROM quarantine WHERE rule_code = 'R05';

INSERT INTO quarantine (listing_id, rule_code, reason, offending_value, _bronze_row_id)
SELECT listing_id, 'R05',
       'Moisture must be a percentage between 0 and 100',
       CAST(declared_moisture_pct AS CHAR), _bronze_row_id
FROM listings_cleaned
WHERE declared_moisture_pct IS NOT NULL
  AND (declared_moisture_pct < 0 OR declared_moisture_pct > 100)
UNION ALL
SELECT listing_id, 'R05',
       'Contamination must be a percentage between 0 and 100',
       CAST(declared_contamination_pct AS CHAR), _bronze_row_id
FROM listings_cleaned
WHERE declared_contamination_pct IS NOT NULL
  AND (declared_contamination_pct < 0 OR declared_contamination_pct > 100);

SELECT listing_id, reason, offending_value FROM quarantine WHERE rule_code = 'R05' ORDER BY listing_id;
