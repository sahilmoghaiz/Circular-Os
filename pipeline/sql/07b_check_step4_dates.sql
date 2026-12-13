-- 07b: Proof for rule 4.
-- (1) A date was present in bronze but is NULL after cleaning. Expect 0 rows.
SELECT b._row_id, b.posted_at
FROM bronze.listings b JOIN silver.step4_dates s ON s._row_id = b._row_id
WHERE TRIM(b.posted_at) <> '' AND s.posted_at IS NULL;

-- (2) Summary. Expect 515 rows, 514 with a date, 1 NULL (blank in raw), 6 after the reference date.
SELECT COUNT(*) AS total_rows, COUNT(posted_at) AS with_date, SUM(posted_at IS NULL) AS null_rows,
       SUM(posted_at > '2026-12-01 12:00:00') AS after_reference_date,
       MIN(posted_at) AS earliest, MAX(posted_at) AS latest
FROM silver.step4_dates;

-- (3) Eyeball one row of each text layout next to its result.
SELECT b.posted_at AS raw_text, s.posted_at AS clean_datetime
FROM bronze.listings b JOIN silver.step4_dates s ON s._row_id = b._row_id
WHERE b._row_id IN (1, 2, 4, 5);
