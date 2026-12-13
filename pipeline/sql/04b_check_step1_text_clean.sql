-- 04b: Proof for rule 1.
-- (1) Values that were present in bronze but could not be mapped. Expect 0 rows.
SELECT b.polymer_type AS raw_polymer, b.form AS raw_form, b.source_type AS raw_source
FROM bronze.listings b
JOIN silver.step1_text s USING (_row_id)
WHERE (TRIM(b.polymer_type) <> '' AND s.polymer_type IS NULL)
   OR (TRIM(b.form)         <> '' AND s.form         IS NULL)
   OR (TRIM(b.source_type)  <> '' AND s.source_type  IS NULL);

-- (2) Distinct values after cleaning. Expect exactly:
--     polymer: HDPE, PP, PET | form: bales, regrind, pellets, flakes (+NULL)
--     source: post-consumer, post-industrial (+NULL)
SELECT 'polymer_type' AS col, polymer_type AS value, COUNT(*) AS n FROM silver.step1_text GROUP BY polymer_type
UNION ALL SELECT 'form', form, COUNT(*) FROM silver.step1_text GROUP BY form
UNION ALL SELECT 'source_type', source_type, COUNT(*) FROM silver.step1_text GROUP BY source_type
UNION ALL SELECT 'declared_color', declared_color, COUNT(*) FROM silver.step1_text GROUP BY declared_color
UNION ALL SELECT 'location', location, COUNT(*) FROM silver.step1_text GROUP BY location
ORDER BY col, n DESC;
