-- 09b: Proof for rule 6.
-- (1) Row count and distinct ids. Expect 500 and 500.
SELECT COUNT(*) AS total_rows, COUNT(DISTINCT listing_id) AS distinct_ids
FROM silver.listings_cleaned;

-- (2) Values per column. A column's NULL count = rows where that value is missing.
SELECT COUNT(company_id) AS company, COUNT(polymer_type) AS polymer, COUNT(form) AS form,
       COUNT(source_type) AS source, COUNT(declared_color) AS color, COUNT(location) AS location,
       COUNT(quantity_kg) AS quantity, COUNT(declared_moisture_pct) AS moisture,
       COUNT(declared_contamination_pct) AS contamination, COUNT(declared_iv_dl_g) AS iv,
       COUNT(declared_mfi) AS mfi, COUNT(declared_mfi_temp_c) AS temp_c,
       COUNT(declared_mfi_load_kg) AS load_kg, COUNT(posted_at) AS posted
FROM silver.listings_cleaned;

-- (3) The table design.
DESCRIBE silver.listings_cleaned;

-- (4) A look at the first rows.
SELECT * FROM silver.listings_cleaned ORDER BY _bronze_row_id LIMIT 5;
