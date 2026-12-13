-- EVALUATION of the cleaning and validation stages against the answer key.
-- Results on seed 42 (verified by running in MySQL Workbench):
--   Eval 1: 36 clear errors -> 36 rejected; 5 of 8 decimal slips warned (W01); 3 undetectable slips pass.
--   Eval 2: 693 of 697 fixable mistakes recovered exactly (99.43%). The 4 misses are values corrupted
--           twice (L00187, L00300, L00430 decimal slip + comma; L00486 impossible value + percent sign).

-- EVALUATION 1: planted serious problems vs what the pipeline did (matched per listing)
SELECT m.mess_type, m.detectable, COUNT(*) AS planted,
       SUM(EXISTS (SELECT 1 FROM silver.quarantine q WHERE q.listing_id = m.listing_id)) AS rejected_by_pipeline,
       SUM(EXISTS (SELECT 1 FROM silver.warnings   w WHERE w.listing_id = m.listing_id)) AS warned_by_pipeline
FROM evaluation.mess_log m
WHERE m.kind = 'rejectable'
GROUP BY m.mess_type, m.detectable
ORDER BY m.mess_type, m.detectable;

-- EVALUATION 2: were fixable mistakes repaired? (BINARY text compare: capitalisation counts)
USE evaluation;

CREATE OR REPLACE VIEW fixable_check AS
SELECT m.listing_id, m.field, m.mess_type, m.clean_value AS true_value, m.raw_value,
       COALESCE(
         CASE m.field
           WHEN 'declared_moisture_pct'      THEN c.declared_moisture_pct      = CAST(m.clean_value AS DECIMAL(10,4))
           WHEN 'declared_contamination_pct' THEN c.declared_contamination_pct = CAST(m.clean_value AS DECIMAL(10,4))
           WHEN 'declared_iv_dl_g'           THEN c.declared_iv_dl_g           = CAST(m.clean_value AS DECIMAL(10,4))
           WHEN 'declared_mfi'               THEN c.declared_mfi               = CAST(m.clean_value AS DECIMAL(10,4))
           WHEN 'declared_mfi_temp_c'        THEN c.declared_mfi_temp_c        = CAST(m.clean_value AS DECIMAL(10,4))
           WHEN 'declared_mfi_load_kg'       THEN c.declared_mfi_load_kg       = CAST(m.clean_value AS DECIMAL(10,4))
           WHEN 'quantity'                   THEN c.quantity_kg = CAST(m.clean_value AS UNSIGNED)
           WHEN 'quantity|quantity_unit'     THEN c.quantity_kg = CAST(SUBSTRING_INDEX(m.clean_value, ' ', 1) AS UNSIGNED)
           WHEN 'quantity_unit'              THEN c.quantity_kg IS NOT NULL
           WHEN 'posted_at'                  THEN c.posted_at = STR_TO_DATE(m.clean_value, '%Y-%m-%d %H:%i:%s')
           WHEN 'polymer_type'               THEN BINARY c.polymer_type   = BINARY m.clean_value
           WHEN 'form'                       THEN BINARY c.form           = BINARY m.clean_value
           WHEN 'source_type'                THEN BINARY c.source_type    = BINARY m.clean_value
           WHEN 'declared_color'             THEN BINARY c.declared_color = BINARY m.clean_value
           WHEN 'location'                   THEN BINARY c.location       = BINARY m.clean_value
           WHEN '*' THEN (SELECT COUNT(*) FROM silver.listings_cleaned x WHERE x.listing_id = m.listing_id) = 1
         END, 0) AS repaired
FROM mess_log m
LEFT JOIN silver.listings_cleaned c ON c.listing_id = m.listing_id
WHERE m.kind = 'fixable';

SELECT mess_type, COUNT(*) AS planted, SUM(repaired) AS repaired_correctly,
       ROUND(100 * SUM(repaired) / COUNT(*), 2) AS pct
FROM fixable_check GROUP BY mess_type
UNION ALL
SELECT 'TOTAL', COUNT(*), SUM(repaired), ROUND(100 * SUM(repaired) / COUNT(*), 2) FROM fixable_check
ORDER BY mess_type;

-- The misses (expected: L00187, L00300, L00430, L00486)
SELECT listing_id, field, mess_type, true_value, raw_value
FROM evaluation.fixable_check WHERE repaired = 0 ORDER BY listing_id;
