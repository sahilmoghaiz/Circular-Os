-- =====================================================================
-- 05: CLEANING RULE 2 - QUANTITY IN KILOGRAMS
-- Goal : one numeric column, quantity_kg, whatever unit the poster used.
-- Input: silver.step1_text (the view from rule 1)
-- Output: a VIEW silver.step2_quantity
-- Policy: text that is not a number, or an unknown unit -> NULL (no guessing).
--         A zero or negative number is KEPT as is. Repairing it is not
--         cleaning's job. Step 8 (validation) must catch it.
-- =====================================================================

USE silver;

CREATE OR REPLACE VIEW step2_quantity AS
SELECT
    _row_id, listing_id, company_id, polymer_type, form, source_type,
    declared_color, location,

    CASE
        -- Condition 1: the text must look like a number once a decimal comma
        -- is turned into a point. The pattern means: optional minus sign,
        -- digits, optionally a point followed by digits (e.g. 5680, 5.68, -12).
        WHEN REGEXP_LIKE(REPLACE(TRIM(quantity), ',', '.'), '^-?[0-9]+([.][0-9]+)?$')
        -- Condition 2: the unit must be one we know (case does not matter).
         AND LOWER(TRIM(quantity_unit)) IN ('kg', 'kgs', 'tonne', 'tonnes', 't', 'mt')
        THEN ROUND(
               -- turn the text into a number (comma -> point first)
               CAST(REPLACE(TRIM(quantity), ',', '.') AS DECIMAL(14,3))
               -- tonnes are worth 1000 kg, kilograms are worth 1
               * CASE WHEN LOWER(TRIM(quantity_unit)) IN ('tonne', 'tonnes', 't', 'mt')
                      THEN 1000 ELSE 1 END
             , 0)                         -- ROUND(x, 0) = whole kilograms
        ELSE NULL                         -- not a number or unknown unit
    END                     AS quantity_kg,

    -- quantity and quantity_unit are dropped here: quantity_kg replaces them.
    declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
    declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg,
    posted_at
FROM silver.step1_text;
