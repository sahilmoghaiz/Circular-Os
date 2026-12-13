-- 05b: Proof for rule 2.
-- (1) Quantity was present in bronze but is NULL after cleaning. Expect 0 rows.
SELECT b._row_id, b.quantity, b.quantity_unit
FROM bronze.listings b JOIN silver.step2_quantity s ON s._row_id = b._row_id
WHERE TRIM(b.quantity) <> '' AND s.quantity_kg IS NULL;

-- (2) Summary. Expect 515 rows, 513 with a value, 2 NULL (blank in raw), 1 zero.
SELECT COUNT(*) AS total_rows,
       COUNT(quantity_kg) AS with_value,
       SUM(quantity_kg IS NULL) AS null_rows,
       SUM(quantity_kg = 0) AS zero_rows
FROM silver.step2_quantity;

-- (3) Tonne rows next to their result, to eyeball: e.g. 5.68 tonnes -> 5680.
SELECT b.quantity, b.quantity_unit, s.quantity_kg
FROM bronze.listings b JOIN silver.step2_quantity s ON s._row_id = b._row_id
WHERE LOWER(TRIM(b.quantity_unit)) IN ('tonne', 'tonnes', 't', 'mt')
LIMIT 8;
