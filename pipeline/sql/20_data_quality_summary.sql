-- DATA QUALITY SUMMARY (view): one row per rule plus overall totals. Reads live data.
-- Verified on seed 42: R01 10, R02 2, R03 1, R04 6, R05 3, R06 14, W01 42 (41 listings),
-- TOTAL rejected 34 listings (6.80%), valid 466 (93.20%).

USE silver;

CREATE OR REPLACE VIEW data_quality_summary AS
SELECT r.rule_code, r.severity, r.description,
       COUNT(q.quarantine_id) AS rows_flagged,
       COUNT(DISTINCT q.listing_id) AS distinct_listings,
       ROUND(100 * COUNT(DISTINCT q.listing_id) / (SELECT COUNT(*) FROM listings_cleaned), 2) AS pct_of_all_listings
FROM validation_rules r
LEFT JOIN quarantine q ON q.rule_code = r.rule_code
WHERE r.severity = 'REJECT'
GROUP BY r.rule_code, r.severity, r.description
UNION ALL
SELECT r.rule_code, r.severity, r.description,
       COUNT(w.warning_id), COUNT(DISTINCT w.listing_id),
       ROUND(100 * COUNT(DISTINCT w.listing_id) / (SELECT COUNT(*) FROM listings_cleaned), 2)
FROM validation_rules r
LEFT JOIN warnings w ON w.rule_code = r.rule_code
WHERE r.severity = 'WARN'
GROUP BY r.rule_code, r.severity, r.description
UNION ALL
SELECT 'TOTAL', 'REJECTED', 'Listings rejected by at least one rule',
       (SELECT COUNT(*) FROM quarantine),
       (SELECT COUNT(DISTINCT listing_id) FROM quarantine),
       ROUND(100 * (SELECT COUNT(DISTINCT listing_id) FROM quarantine) / (SELECT COUNT(*) FROM listings_cleaned), 2)
UNION ALL
SELECT 'TOTAL', 'VALID', 'Listings that reached silver.listings',
       (SELECT COUNT(*) FROM listings),
       (SELECT COUNT(*) FROM listings),
       ROUND(100 * (SELECT COUNT(*) FROM listings) / (SELECT COUNT(*) FROM listings_cleaned), 2);

SELECT * FROM data_quality_summary ORDER BY severity DESC, rule_code;
