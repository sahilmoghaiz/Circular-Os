-- =====================================================================
-- 07: CLEANING RULE 4 - POSTING DATE
-- Goal : one real DATETIME column from four different text layouts:
--        2026-10-03 21:12:59    (standard)
--        2026-11-15T16:59:19    (ISO with a T)
--        24/09/2026 17:13:03    (day/month/year)
--        15-Nov-2026 15:14:41   (day-MonthName-year)
-- Input : silver.step3_numbers
-- Output: a VIEW silver.step4_dates
-- Assumption: slash dates are DAY FIRST (09/11/2026 = 9 November).
--         This matches how our data was generated and is an Indian convention.
--         A real system would need to confirm it with each data source.
-- Policy: blank or unrecognised text -> NULL. Future dates are KEPT here;
--         step 8 (validation) rejects them.
-- =====================================================================

USE silver;

CREATE OR REPLACE VIEW step4_dates AS
SELECT
    _row_id, listing_id, company_id, polymer_type, form, source_type,
    declared_color, location, quantity_kg,
    declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
    declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg,

    -- Look at the SHAPE of the text first (REGEXP_LIKE), then read it with the
    -- matching format (STR_TO_DATE). In the formats: %d day, %m month,
    -- %Y 4-digit year, %b month name (Nov), %H hour, %i minute, %s second.
    CASE
        WHEN REGEXP_LIKE(TRIM(posted_at), '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$')
            THEN STR_TO_DATE(TRIM(posted_at), '%Y-%m-%d %H:%i:%s')
        WHEN REGEXP_LIKE(TRIM(posted_at), '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}$')
            THEN STR_TO_DATE(TRIM(posted_at), '%Y-%m-%dT%H:%i:%s')
        WHEN REGEXP_LIKE(TRIM(posted_at), '^[0-9]{2}/[0-9]{2}/[0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2}$')
            THEN STR_TO_DATE(TRIM(posted_at), '%d/%m/%Y %H:%i:%s')
        WHEN REGEXP_LIKE(TRIM(posted_at), '^[0-9]{2}-[A-Za-z]{3}-[0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2}$')
            THEN STR_TO_DATE(TRIM(posted_at), '%d-%b-%Y %H:%i:%s')
        ELSE NULL                          -- blank or an unknown layout
    END AS posted_at
FROM silver.step3_numbers;
