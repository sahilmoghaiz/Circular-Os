-- 03: After importing data/output/listings_raw.csv with Workbench's
-- Table Data Import Wizard, check that the load is faithful.
-- Expected for seed 42, n = 500: 515, 500, 26, 40.

SELECT
    COUNT(*)                               AS total_rows,
    COUNT(DISTINCT listing_id)             AS distinct_ids,
    SUM(declared_moisture_pct LIKE '%\%%') AS with_percent_sign,
    SUM(declared_mfi_load_kg LIKE '%,%')   AS with_decimal_comma
FROM bronze.listings;
