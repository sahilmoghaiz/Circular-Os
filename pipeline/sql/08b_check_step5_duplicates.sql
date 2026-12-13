-- 08b: Proof for rule 5.
-- (1) Any listing_id still appearing more than once. Expect 0 rows.
SELECT listing_id, COUNT(*) AS copies
FROM silver.step5_dedup GROUP BY listing_id HAVING COUNT(*) > 1;

-- (2) Counts. Expect kept = 500, removed = 15, kept + removed = 515.
SELECT (SELECT COUNT(*) FROM silver.step5_dedup)             AS kept,
       (SELECT COUNT(*) FROM silver.step5_duplicates_removed) AS removed,
       (SELECT COUNT(*) FROM silver.step4_dates)              AS before_dedup;

-- (3) The removed rows, with the row we kept for each. Expect 15 rows.
SELECT r.listing_id, r._row_id AS dropped_row, k._row_id AS kept_row
FROM silver.step5_duplicates_removed r
JOIN silver.step5_dedup k ON k.listing_id = r.listing_id
ORDER BY r._row_id;
