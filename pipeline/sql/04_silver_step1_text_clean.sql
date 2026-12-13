-- 04: Cleaning rule 1 - text columns.
-- Trims whitespace, fixes case, and maps spelling variants to one standard value.
-- A value that cannot be mapped becomes NULL (never silently guessed); step 8
-- validation will flag it. Empty text also becomes NULL.
-- Built as a VIEW: nothing is copied, bronze stays untouched.

USE silver;

CREATE OR REPLACE VIEW step1_text AS
SELECT
    _row_id,
    TRIM(listing_id)                       AS listing_id,
    UPPER(TRIM(company_id))                AS company_id,

    -- polymer: drop dots, hyphens and spaces, then match the code or full name
    CASE UPPER(REPLACE(REPLACE(REPLACE(TRIM(polymer_type), '.', ''), '-', ''), ' ', ''))
        WHEN 'HDPE'                    THEN 'HDPE'
        WHEN 'HIGHDENSITYPOLYETHYLENE' THEN 'HDPE'
        WHEN 'PP'                      THEN 'PP'
        WHEN 'POLYPROPYLENE'           THEN 'PP'
        WHEN 'PET'                     THEN 'PET'
        WHEN 'POLYETHYLENETEREPHTHALATE' THEN 'PET'
        ELSE NULL
    END                                    AS polymer_type,

    CASE LOWER(REPLACE(TRIM(form), '-', ''))
        WHEN 'bales'   THEN 'bales'
        WHEN 'regrind' THEN 'regrind'
        WHEN 'pellets' THEN 'pellets'
        WHEN 'flakes'  THEN 'flakes'
        WHEN 'flake'   THEN 'flakes'
        ELSE NULL
    END                                    AS form,

    CASE LOWER(REPLACE(REPLACE(TRIM(source_type), '-', ''), ' ', ''))
        WHEN 'postconsumer'   THEN 'post-consumer'
        WHEN 'postindustrial' THEN 'post-industrial'
        ELSE NULL
    END                                    AS source_type,

    NULLIF(LOWER(TRIM(declared_color)), '') AS declared_color,

    -- city: first letter capital, rest lower case (all our cities are one word)
    NULLIF(CONCAT(UPPER(LEFT(TRIM(location), 1)),
                  LOWER(SUBSTRING(TRIM(location), 2))), '') AS location,

    -- columns not handled yet are passed through unchanged for later rules
    quantity, quantity_unit,
    declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
    declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg,
    posted_at
FROM bronze.listings;
