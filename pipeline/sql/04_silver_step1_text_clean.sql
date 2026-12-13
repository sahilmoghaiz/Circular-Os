-- =====================================================================
-- 04: CLEANING RULE 1 - TEXT COLUMNS
-- Goal : make every text column use ONE standard spelling.
-- Input: bronze.listings (raw, never modified)
-- Output: a VIEW silver.step1_text (a saved query, no data is copied)
-- Policy: if a value cannot be mapped to a known standard value it becomes
--         NULL. We never guess. Step 8 (validation) will flag the NULLs.
-- =====================================================================

USE silver;

CREATE OR REPLACE VIEW step1_text AS
SELECT
    _row_id,                                  -- row number from bronze, used to join later

    TRIM(listing_id)        AS listing_id,    -- TRIM removes spaces at both ends
    UPPER(TRIM(company_id)) AS company_id,    -- ids are upper case, e.g. C011

    -- POLYMER
    -- Step 1: TRIM spaces, then REPLACE removes dots, hyphens and inner spaces,
    --         so 'P.E.T.', 'Hd-pe' and 'poly propylene' become PET, HDPE, POLYPROPYLENE.
    -- Step 2: UPPER makes the case the same (Pet / pet -> PET).
    -- Step 3: CASE maps each known spelling or full name to the standard code.
    CASE UPPER(REPLACE(REPLACE(REPLACE(TRIM(polymer_type), '.', ''), '-', ''), ' ', ''))
        WHEN 'HDPE'                      THEN 'HDPE'
        WHEN 'HIGHDENSITYPOLYETHYLENE'   THEN 'HDPE'
        WHEN 'PP'                        THEN 'PP'
        WHEN 'POLYPROPYLENE'             THEN 'PP'
        WHEN 'PET'                       THEN 'PET'
        WHEN 'POLYETHYLENETEREPHTHALATE' THEN 'PET'
        ELSE NULL                         -- unknown spelling: do not guess
    END                     AS polymer_type,

    -- FORM: lower case, hyphen removed ('re-grind' -> 'regrind'), 'flake' -> 'flakes'
    CASE LOWER(REPLACE(TRIM(form), '-', ''))
        WHEN 'bales'   THEN 'bales'
        WHEN 'regrind' THEN 'regrind'
        WHEN 'pellets' THEN 'pellets'
        WHEN 'flakes'  THEN 'flakes'
        WHEN 'flake'   THEN 'flakes'
        ELSE NULL                         -- also covers the empty string
    END                     AS form,

    -- SOURCE TYPE: remove hyphens and spaces so 'post consumer', 'postconsumer'
    -- and 'POST-CONSUMER' all look the same, then map to the standard hyphenated form.
    CASE LOWER(REPLACE(REPLACE(TRIM(source_type), '-', ''), ' ', ''))
        WHEN 'postconsumer'   THEN 'post-consumer'
        WHEN 'postindustrial' THEN 'post-industrial'
        ELSE NULL
    END                     AS source_type,

    -- COLOR: lower case. NULLIF(x, '') turns an empty string into NULL.
    NULLIF(LOWER(TRIM(declared_color)), '') AS declared_color,

    -- CITY: first letter upper case, the rest lower case (all our cities are one word).
    -- LEFT(x,1) = first letter, SUBSTRING(x,2) = everything after it.
    NULLIF(CONCAT(UPPER(LEFT(TRIM(location), 1)),
                  LOWER(SUBSTRING(TRIM(location), 2))), '') AS location,

    -- Columns that later rules will clean. Passed through unchanged for now.
    quantity, quantity_unit,
    declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
    declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg,
    posted_at
FROM bronze.listings;
