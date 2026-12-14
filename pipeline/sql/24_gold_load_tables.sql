-- 24: LOAD TABLES FOR THE GOLD LAYER (Task 23, step 1)
-- Creates empty tables for the five new CSV files, ready for the Table Data Import Wizard.
-- Everything is stored as text first (like the other bronze tables); the gold build casts it.
--
-- PIPELINE side (bronze): requirements, city_distances, extracted_properties.
-- EVALUATION side only: extraction_truth, ground_truth (the answer keys; the pipeline never reads them).

-- ---------- bronze: what recipients want ----------
USE bronze;
DROP TABLE IF EXISTS requirements;
CREATE TABLE requirements (
    requirement_id        VARCHAR(20),
    company_id            VARCHAR(20),
    city                  VARCHAR(50),
    polymer_type          VARCHAR(10),
    accepted_forms        VARCHAR(60),   -- forms joined with |, e.g. bales|pellets
    demand_kg             VARCHAR(20),
    max_distance_km       VARCHAR(20),
    tolerance_pct         VARCHAR(20),   -- % beyond a limit that still counts as "conditionally compatible"
    iv_min                VARCHAR(20),   -- PET only
    iv_max                VARCHAR(20),
    mfi_min               VARCHAR(20),   -- HDPE and PP only
    mfi_max               VARCHAR(20),
    mfi_temp_c            VARCHAR(20),
    mfi_load_kg           VARCHAR(20),
    moisture_max_pct      VARCHAR(20),
    contamination_max_pct VARCHAR(20),
    template              VARCHAR(80),
    spec_basis            VARCHAR(20)
);

-- ---------- bronze: road distance estimate between the 15 cities ----------
DROP TABLE IF EXISTS city_distances;
CREATE TABLE city_distances (
    city_from VARCHAR(50),
    city_to   VARCHAR(50),
    road_km   VARCHAR(20)
);

-- ---------- bronze: what the two (simulated) extractors returned, with computed flags ----------
DROP TABLE IF EXISTS extracted_properties;
CREATE TABLE extracted_properties (
    listing_id           VARCHAR(20),
    `property`           VARCHAR(20),    -- moisture / contamination / iv / mfi
    mfi_temp_c           VARCHAR(20),
    value_a              VARCHAR(30),
    value_b              VARCHAR(30),
    load_a               VARCHAR(20),
    load_b               VARCHAR(20),
    flag_models_disagree VARCHAR(10),    -- 'True' / 'False' as text
    flag_implausible     VARCHAR(10),
    evidence_level       VARCHAR(20),    -- agreed / flagged / no_evidence
    consensus            VARCHAR(30),
    lo                   VARCHAR(30),
    hi                   VARCHAR(30)
);

-- ---------- evaluation only: the answer keys ----------
USE evaluation;
DROP TABLE IF EXISTS extraction_truth;
CREATE TABLE extraction_truth (
    listing_id          VARCHAR(20),
    `property`          VARCHAR(20),
    true_value          VARCHAR(30),
    true_load_kg        VARCHAR(20),
    present_in_document VARCHAR(10),
    error_a             VARCHAR(30),
    error_b             VARCHAR(30),
    shared              VARCHAR(10)
);

DROP TABLE IF EXISTS ground_truth;
CREATE TABLE ground_truth (
    listing_id             VARCHAR(20),
    true_moisture_pct      VARCHAR(20),
    true_contamination_pct VARCHAR(20),
    true_iv_dl_g           VARCHAR(20),
    true_mfi               VARCHAR(20),
    true_mfi_temp_c        VARCHAR(20),
    true_mfi_load_kg       VARCHAR(20),
    true_color             VARCHAR(20)
);

-- Check: all five tables exist and are empty (0 rows each) before you import.
SELECT 'bronze.requirements' AS tbl, COUNT(*) AS n FROM bronze.requirements
UNION ALL SELECT 'bronze.city_distances',      COUNT(*) FROM bronze.city_distances
UNION ALL SELECT 'bronze.extracted_properties',COUNT(*) FROM bronze.extracted_properties
UNION ALL SELECT 'evaluation.extraction_truth',COUNT(*) FROM evaluation.extraction_truth
UNION ALL SELECT 'evaluation.ground_truth',    COUNT(*) FROM evaluation.ground_truth;
