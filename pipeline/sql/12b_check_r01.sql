-- 12b: Proof for R01. Expect 10 rows: 10 listings, one missing field each.
SELECT q.listing_id, q.reason
FROM silver.quarantine q WHERE q.rule_code = 'R01' ORDER BY q.listing_id;
