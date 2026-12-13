-- =====================================================================
-- 12: VALIDATION RULE R01 - REQUIRED FIELD MISSING
-- Input : silver.listings_cleaned
-- Output: rows added to silver.quarantine (one row per missing field)
-- Required fields: company_id, polymer_type, form, quantity_kg, location, posted_at
-- Optional fields (colour, source type, declared quality values) may be empty.
-- The DELETE first makes the script safe to re-run.
-- =====================================================================

USE silver;

DELETE FROM quarantine WHERE rule_code = 'R01';

INSERT INTO quarantine (listing_id, rule_code, reason, offending_value, _bronze_row_id)
SELECT listing_id, 'R01', CONCAT('Required field is missing: ', field_name), NULL, _bronze_row_id
FROM (
    SELECT listing_id, _bronze_row_id, 'company_id'   AS field_name FROM listings_cleaned WHERE company_id   IS NULL
    UNION ALL
    SELECT listing_id, _bronze_row_id, 'polymer_type' AS field_name FROM listings_cleaned WHERE polymer_type IS NULL
    UNION ALL
    SELECT listing_id, _bronze_row_id, 'form'         AS field_name FROM listings_cleaned WHERE form         IS NULL
    UNION ALL
    SELECT listing_id, _bronze_row_id, 'quantity_kg'  AS field_name FROM listings_cleaned WHERE quantity_kg  IS NULL
    UNION ALL
    SELECT listing_id, _bronze_row_id, 'location'     AS field_name FROM listings_cleaned WHERE location     IS NULL
    UNION ALL
    SELECT listing_id, _bronze_row_id, 'posted_at'    AS field_name FROM listings_cleaned WHERE posted_at    IS NULL
) missing;
