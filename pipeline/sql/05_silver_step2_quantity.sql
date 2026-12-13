-- 05: Cleaning rule 2 - quantity in kilograms.
-- Reads the text quantity (decimal comma -> point), then multiplies tonnes by 1000.
-- Text that is not a number, or an unknown unit, becomes NULL (never guessed).
-- A zero or negative number is kept as is: repairing it is not cleaning's job,
-- step 8 validation must catch it.

USE silver;

CREATE OR REPLACE VIEW step2_quantity AS
SELECT
    _row_id, listing_id, company_id, polymer_type, form, source_type,
    declared_color, location,

    CASE
        WHEN REGEXP_LIKE(REPLACE(TRIM(quantity), ',', '.'), '^-?[0-9]+([.][0-9]+)?$')
         AND LOWER(TRIM(quantity_unit)) IN ('kg', 'kgs', 'tonne', 'tonnes', 't', 'mt')
        THEN ROUND(
               CAST(REPLACE(TRIM(quantity), ',', '.') AS DECIMAL(14,3))
               * CASE WHEN LOWER(TRIM(quantity_unit)) IN ('tonne', 'tonnes', 't', 'mt')
                      THEN 1000 ELSE 1 END
             , 0)
        ELSE NULL
    END                                    AS quantity_kg,

    declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
    declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg,
    posted_at
FROM silver.step1_text
JOIN (SELECT _row_id AS rid, quantity, quantity_unit FROM bronze.listings) q
  ON q.rid = step1_text._row_id;
