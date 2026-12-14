-- 25: BUILD THE GOLD LAYER (Task 23, step 3)
-- Turns the text-only bronze load tables into typed, analysis-ready gold tables.
-- Reads: bronze.requirements, bronze.city_distances, bronze.extracted_properties, silver.listings.
-- NEVER reads the evaluation schema (answer keys stay out of the pipeline).
-- Safe to re-run: every table is dropped and rebuilt.

-- =====================================================================
-- 1. gold.requirements : what each recipient wants (typed)
-- =====================================================================
DROP TABLE IF EXISTS gold.requirements;
CREATE TABLE gold.requirements AS
SELECT
    requirement_id,
    company_id,
    city,
    polymer_type,
    accepted_forms,                                    -- kept as text; split in requirement_forms below
    CAST(demand_kg        AS DECIMAL(14,2)) AS demand_kg,
    CAST(max_distance_km  AS DECIMAL(10,2)) AS max_distance_km,
    CAST(tolerance_pct    AS DECIMAL(5,2))  AS tolerance_pct,
    -- empty text means "no limit on this property", so it becomes NULL, not 0
    CAST(NULLIF(iv_min,'')                AS DECIMAL(8,4)) AS iv_min,
    CAST(NULLIF(iv_max,'')                AS DECIMAL(8,4)) AS iv_max,
    CAST(NULLIF(mfi_min,'')               AS DECIMAL(10,4)) AS mfi_min,
    CAST(NULLIF(mfi_max,'')               AS DECIMAL(10,4)) AS mfi_max,
    CAST(NULLIF(mfi_temp_c,'')            AS DECIMAL(6,1)) AS mfi_temp_c,
    CAST(NULLIF(mfi_load_kg,'')           AS DECIMAL(8,3)) AS mfi_load_kg,
    CAST(NULLIF(moisture_max_pct,'')      AS DECIMAL(8,4)) AS moisture_max_pct,
    CAST(NULLIF(contamination_max_pct,'') AS DECIMAL(8,4)) AS contamination_max_pct,
    template,
    spec_basis
FROM bronze.requirements;
ALTER TABLE gold.requirements ADD PRIMARY KEY (requirement_id);

-- =====================================================================
-- 2. gold.requirement_forms : one row per (requirement, accepted form)
--    'bales|pellets' -> two rows. JSON_TABLE turns a text list into rows.
-- =====================================================================
DROP TABLE IF EXISTS gold.requirement_forms;
CREATE TABLE gold.requirement_forms AS
SELECT r.requirement_id, jt.form
FROM bronze.requirements AS r,
     JSON_TABLE(
         CONCAT('["', REPLACE(r.accepted_forms, '|', '","'), '"]'),
         '$[*]' COLUMNS (form VARCHAR(20) PATH '$')
     ) AS jt;
ALTER TABLE gold.requirement_forms ADD PRIMARY KEY (requirement_id, form);

-- =====================================================================
-- 3. gold.city_distances : road km between city pairs (typed)
-- =====================================================================
DROP TABLE IF EXISTS gold.city_distances;
CREATE TABLE gold.city_distances AS
SELECT city_from, city_to, CAST(road_km AS DECIMAL(10,2)) AS road_km
FROM bronze.city_distances;
ALTER TABLE gold.city_distances ADD PRIMARY KEY (city_from, city_to);

-- =====================================================================
-- 4. gold.property_evidence : one row per (valid listing, property)
--    Property = moisture, contamination, and iv (PET) or mfi (HDPE/PP).
--    Holds: the seller's declared value, what the extractors found,
--    how much to trust it (evidence_level + flags), and the declared-vs-extracted gap.
-- =====================================================================
DROP TABLE IF EXISTS gold.property_evidence;
CREATE TABLE gold.property_evidence AS
SELECT
    l.listing_id,
    e.`property`                                              AS property_name,
    -- the seller's declared value for this property (NULL if not declared)
    CASE e.`property`
        WHEN 'moisture'      THEN l.declared_moisture_pct
        WHEN 'contamination' THEN l.declared_contamination_pct
        WHEN 'iv'            THEN l.declared_iv_dl_g
        WHEN 'mfi'           THEN l.declared_mfi
    END                                                        AS declared_value,
    CAST(NULLIF(e.value_a,'')   AS DECIMAL(14,5))              AS value_a,
    CAST(NULLIF(e.value_b,'')   AS DECIMAL(14,5))              AS value_b,
    CAST(NULLIF(e.consensus,'') AS DECIMAL(14,5))              AS consensus,
    CAST(NULLIF(e.lo,'')        AS DECIMAL(14,5))              AS lo,
    CAST(NULLIF(e.hi,'')        AS DECIMAL(14,5))              AS hi,
    CAST(NULLIF(e.mfi_temp_c,'') AS DECIMAL(6,1))              AS mfi_temp_c,
    CAST(NULLIF(e.load_a,'')    AS DECIMAL(8,3))               AS load_a,
    CAST(NULLIF(e.load_b,'')    AS DECIMAL(8,3))               AS load_b,
    (e.flag_models_disagree = 'True')                          AS flag_models_disagree,
    (e.flag_implausible     = 'True')                          AS flag_implausible,
    e.evidence_level                                           AS evidence_level
FROM silver.listings AS l
JOIN bronze.extracted_properties AS e
  ON e.listing_id = l.listing_id
-- keep only the 3 properties that apply to this polymer (iv for PET, mfi for HDPE/PP)
WHERE e.`property` IN ('moisture','contamination')
   OR (l.polymer_type = 'PET'              AND e.`property` = 'iv')
   OR (l.polymer_type IN ('HDPE','PP')     AND e.`property` = 'mfi');

ALTER TABLE gold.property_evidence ADD PRIMARY KEY (listing_id, property_name);

ALTER TABLE gold.property_evidence
    ADD COLUMN gap_abs DECIMAL(14,5) NULL,   -- how far the declared value sits from the evidence
    ADD COLUMN gap_rel DECIMAL(14,5) NULL;   -- the same, as a fraction of the declared value

-- agreed  : distance from the single consensus value
-- flagged : distance outside the range [lo, hi] (0 if the declared value is inside it)
-- no_evidence : stays NULL (nothing to compare against)
UPDATE gold.property_evidence
SET gap_abs = CASE
        WHEN declared_value IS NULL THEN NULL
        WHEN evidence_level = 'agreed'  AND consensus IS NOT NULL THEN ABS(declared_value - consensus)
        WHEN evidence_level = 'flagged' AND lo IS NOT NULL AND hi IS NOT NULL
             THEN GREATEST(lo - declared_value, declared_value - hi, 0)
        ELSE NULL
    END
WHERE listing_id <> '';   -- matches every row; names a key column so MySQL Workbench safe-update mode accepts it
UPDATE gold.property_evidence
SET gap_rel = ROUND(gap_abs / NULLIF(ABS(declared_value), 0), 5)
WHERE listing_id <> '' AND gap_abs IS NOT NULL;

-- =====================================================================
-- 5. gold.listings : valid listings plus a one-row evidence summary each
-- =====================================================================
DROP TABLE IF EXISTS gold.listings;
CREATE TABLE gold.listings AS
SELECT
    l.listing_id, l.company_id, l.polymer_type, l.form, l.source_type,
    l.declared_color, l.location, l.quantity_kg, l.posted_at,
    l.declared_moisture_pct, l.declared_contamination_pct,
    l.declared_iv_dl_g, l.declared_mfi, l.declared_mfi_temp_c, l.declared_mfi_load_kg,
    COUNT(p.property_name)                                       AS n_properties,
    SUM(p.evidence_level = 'agreed')                             AS n_agreed,
    SUM(p.evidence_level = 'flagged')                            AS n_flagged,
    SUM(p.evidence_level = 'no_evidence')                        AS n_no_evidence,
    -- weakest evidence on the listing: any flagged cell makes the lot "needs review"
    CASE WHEN SUM(p.evidence_level = 'flagged')     > 0 THEN 'flagged'
         WHEN SUM(p.evidence_level = 'no_evidence') > 0 THEN 'no_evidence'
         ELSE 'agreed' END                                       AS worst_evidence
FROM silver.listings AS l
LEFT JOIN gold.property_evidence AS p ON p.listing_id = l.listing_id
GROUP BY l.listing_id, l.company_id, l.polymer_type, l.form, l.source_type,
         l.declared_color, l.location, l.quantity_kg, l.posted_at,
         l.declared_moisture_pct, l.declared_contamination_pct,
         l.declared_iv_dl_g, l.declared_mfi, l.declared_mfi_temp_c, l.declared_mfi_load_kg;
ALTER TABLE gold.listings ADD PRIMARY KEY (listing_id);

-- =====================================================================
-- CHECKS (run all; paste the grids back)
-- =====================================================================
-- C1. Row counts. Expected: requirements 21, requirement_forms >= 21, city_distances 225,
--     property_evidence 1398 (466 listings x 3), listings 466.
SELECT 'gold.requirements' AS tbl, COUNT(*) AS n FROM gold.requirements
UNION ALL SELECT 'gold.requirement_forms', COUNT(*) FROM gold.requirement_forms
UNION ALL SELECT 'gold.city_distances',    COUNT(*) FROM gold.city_distances
UNION ALL SELECT 'gold.property_evidence', COUNT(*) FROM gold.property_evidence
UNION ALL SELECT 'gold.listings',          COUNT(*) FROM gold.listings;

-- C2. Evidence level by property (should show agreed / flagged / no_evidence for each).
SELECT property_name, evidence_level, COUNT(*) AS n
FROM gold.property_evidence
GROUP BY property_name, evidence_level
ORDER BY property_name, evidence_level;

-- C3. Every listing has exactly 3 evidence rows (expected: 0 rows returned).
SELECT listing_id, n_properties FROM gold.listings WHERE n_properties <> 3;

-- C4. Declared-vs-evidence gap summary (how often declared values disagree with the evidence).
SELECT evidence_level,
       COUNT(*)                                   AS n,
       SUM(gap_abs IS NULL)                       AS gap_null,
       SUM(gap_abs > 0)                           AS gap_positive,
       ROUND(AVG(gap_rel), 3)                     AS avg_gap_rel
FROM gold.property_evidence
GROUP BY evidence_level;

-- C5. No answer-key columns leaked into gold (expected: 0 rows returned).
SELECT table_name, column_name
FROM information_schema.columns
WHERE table_schema = 'gold'
  AND (column_name LIKE 'true\_%' OR column_name LIKE 'error\_%'
       OR column_name IN ('present_in_document','shared','declaration_profile'));
