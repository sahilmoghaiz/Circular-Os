-- =====================================================================
-- 08: CLEANING RULE 5 - REMOVE DUPLICATE LISTINGS
-- Goal : each listing_id appears once.
-- Input : silver.step4_dates
-- Output: two VIEWS
--         silver.step5_dedup              the rows we keep
--         silver.step5_duplicates_removed the rows we drop (audit trail)
-- Policy: when the same listing_id appears more than once, keep the FIRST
--         copy (lowest _row_id) and drop the rest. Rows with no listing_id
--         are never treated as duplicates of each other.
-- =====================================================================

USE silver;

-- ROW_NUMBER() numbers the copies of each listing_id: 1, 2, 3 ...
-- PARTITION BY = start counting again for every listing_id.
-- ORDER BY _row_id = the earliest loaded copy gets number 1.
-- COALESCE gives a blank listing_id its own unique group so it is never dropped.
CREATE OR REPLACE VIEW step5_numbered AS
SELECT d.*,
       ROW_NUMBER() OVER (
           PARTITION BY COALESCE(NULLIF(d.listing_id, ''), CONCAT('no-id-', d._row_id))
           ORDER BY d._row_id
       ) AS copy_number
FROM silver.step4_dates d;

-- Keep the first copy only.
CREATE OR REPLACE VIEW step5_dedup AS
SELECT _row_id, listing_id, company_id, polymer_type, form, source_type,
       declared_color, location, quantity_kg,
       declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
       declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg, posted_at
FROM step5_numbered
WHERE copy_number = 1;

-- The dropped copies, kept visible so nothing disappears silently.
CREATE OR REPLACE VIEW step5_duplicates_removed AS
SELECT _row_id, listing_id, copy_number
FROM step5_numbered
WHERE copy_number > 1;
