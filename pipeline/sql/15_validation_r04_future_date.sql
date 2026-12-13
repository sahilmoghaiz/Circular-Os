-- =====================================================================
-- 15: VALIDATION RULE R04 - POSTING DATE IN THE FUTURE
-- Input : silver.listings_cleaned
-- Output: rows added to silver.quarantine
-- The reference date is the moment the data was "received". Our generator
-- stamps every dataset relative to 2026-12-01 12:00:00, so we use that fixed
-- value. A live system would use NOW() instead.
-- A missing date (NULL) is NOT handled here. R01 already catches it.
-- =====================================================================

USE silver;

DELETE FROM quarantine WHERE rule_code = 'R04';

INSERT INTO quarantine (listing_id, rule_code, reason, offending_value, _bronze_row_id)
SELECT listing_id,
       'R04',
       'Posting date is after the reference date (2026-12-01 12:00:00)',
       DATE_FORMAT(posted_at, '%Y-%m-%d %H:%i:%s'),
       _bronze_row_id
FROM listings_cleaned
WHERE posted_at IS NOT NULL
  AND posted_at > '2026-12-01 12:00:00';

SELECT listing_id, offending_value FROM quarantine WHERE rule_code = 'R04' ORDER BY listing_id;
