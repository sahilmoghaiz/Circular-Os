-- 10b: After importing data/output/companies.csv (declaration_profile unticked).
-- Expect 40 rows, 40 distinct ids, and no column named declaration_profile.
SELECT COUNT(*) AS total_rows, COUNT(DISTINCT company_id) AS distinct_ids,
       MIN(company_id) AS first_id, MAX(company_id) AS last_id
FROM bronze.companies;

-- Expect 0 rows: the secret column must not exist here.
SELECT COLUMN_NAME FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'bronze' AND TABLE_NAME = 'companies' AND COLUMN_NAME LIKE '%profile%';
