-- NOTIFICATION EXPORT: one row per quarantined problem, with the poster's company.
-- Run in Workbench, then use the result grid's "Export" button to save it as a CSV
-- (for example quarantine_for_email.csv) and give that file to notify_quarantine.py.
SELECT q.listing_id, c.company_id, q.rule_code, q.reason, q.offending_value
FROM silver.quarantine q
LEFT JOIN silver.listings_cleaned c ON c.listing_id = q.listing_id
ORDER BY c.company_id, q.listing_id, q.rule_code;
