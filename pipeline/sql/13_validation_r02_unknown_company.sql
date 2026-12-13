-- =====================================================================
-- 13: VALIDATION RULE R02 - UNKNOWN COMPANY
-- Input : silver.listings_cleaned and the company list bronze.companies
-- Output: rows added to silver.quarantine
-- A blank company_id is NOT handled here. R01 already catches it, and we
-- do not want to quarantine the same problem twice.
-- NOT EXISTS = "there is no company with this id in the company list".
-- =====================================================================

USE silver;

DELETE FROM quarantine WHERE rule_code = 'R02';

INSERT INTO quarantine (listing_id, rule_code, reason, offending_value, _bronze_row_id)
SELECT l.listing_id,
       'R02',
       CONCAT('Company is not registered: ', l.company_id),
       l.company_id,
       l._bronze_row_id
FROM listings_cleaned l
WHERE l.company_id IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM bronze.companies c WHERE c.company_id = l.company_id);

SELECT listing_id, reason FROM quarantine WHERE rule_code = 'R02' ORDER BY listing_id;
