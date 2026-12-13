-- 06b: Proof for rule 3.
-- (1) A value was present in bronze but became NULL after cleaning. Expect 0 rows.
SELECT b._row_id, b.declared_moisture_pct, b.declared_contamination_pct, b.declared_iv_dl_g,
       b.declared_mfi, b.declared_mfi_temp_c, b.declared_mfi_load_kg
FROM bronze.listings b JOIN silver.step3_numbers s ON s._row_id = b._row_id
WHERE (TRIM(b.declared_moisture_pct)      <> '' AND s.declared_moisture_pct      IS NULL)
   OR (TRIM(b.declared_contamination_pct) <> '' AND s.declared_contamination_pct IS NULL)
   OR (TRIM(b.declared_iv_dl_g)           <> '' AND s.declared_iv_dl_g           IS NULL)
   OR (TRIM(b.declared_mfi)               <> '' AND s.declared_mfi               IS NULL)
   OR (TRIM(b.declared_mfi_temp_c)        <> '' AND s.declared_mfi_temp_c        IS NULL)
   OR (TRIM(b.declared_mfi_load_kg)       <> '' AND s.declared_mfi_load_kg       IS NULL);

-- (2) How many values each column has after cleaning.
SELECT COUNT(declared_moisture_pct) AS moisture, COUNT(declared_contamination_pct) AS contamination,
       COUNT(declared_iv_dl_g) AS iv, COUNT(declared_mfi) AS mfi,
       COUNT(declared_mfi_temp_c) AS temp_c, COUNT(declared_mfi_load_kg) AS load_kg
FROM silver.step3_numbers;

-- (3) Rows that were messy in bronze, next to the clean number.
SELECT b.declared_moisture_pct AS raw_moisture, s.declared_moisture_pct AS clean_moisture,
       b.declared_mfi_load_kg AS raw_load, s.declared_mfi_load_kg AS clean_load
FROM bronze.listings b JOIN silver.step3_numbers s ON s._row_id = b._row_id
WHERE b.declared_moisture_pct LIKE '%\%%' OR b.declared_mfi_load_kg LIKE '%,%'
LIMIT 8;
