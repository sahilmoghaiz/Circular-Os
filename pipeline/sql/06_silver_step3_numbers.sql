-- =====================================================================
-- 06: CLEANING RULE 3 - NUMBER COLUMNS
-- Goal : turn the text columns into real numbers.
--        '0.6%'  '0,5 %'  '2,16'  ''   ->   0.6   0.5   2.16   NULL
-- Input : silver.step2_quantity
-- Output: a VIEW silver.step3_numbers
-- Policy: remove spaces and the % sign, turn a decimal comma into a point.
--         If what is left is not a number -> NULL (never guessed).
--         Values that are numbers but impossible (140, -1.5, 0) are KEPT.
--         Spotting those is validation's job (step 8), not cleaning's.
-- =====================================================================

USE silver;

CREATE OR REPLACE VIEW step3_numbers AS
SELECT
    _row_id, listing_id, company_id, polymer_type, form, source_type,
    declared_color, location, quantity_kg,

    -- Each column below repeats the same 3 moves:
    --  1. REPLACE(x,' ','')  and  REPLACE(x,'%','')  remove spaces and % signs
    --  2. REPLACE(x,',','.') turns a decimal comma into a decimal point
    --  3. if the result looks like a number, CAST it, otherwise NULL
    --     (the pattern means: optional minus, digits, optional point + digits)
    CASE WHEN REGEXP_LIKE(REPLACE(REPLACE(REPLACE(declared_moisture_pct, ' ', ''), '%', ''), ',', '.'),
                          '^-?[0-9]+([.][0-9]+)?$')
         THEN CAST(REPLACE(REPLACE(REPLACE(declared_moisture_pct, ' ', ''), '%', ''), ',', '.') AS DECIMAL(10,4))
    END AS declared_moisture_pct,

    CASE WHEN REGEXP_LIKE(REPLACE(REPLACE(REPLACE(declared_contamination_pct, ' ', ''), '%', ''), ',', '.'),
                          '^-?[0-9]+([.][0-9]+)?$')
         THEN CAST(REPLACE(REPLACE(REPLACE(declared_contamination_pct, ' ', ''), '%', ''), ',', '.') AS DECIMAL(10,4))
    END AS declared_contamination_pct,

    CASE WHEN REGEXP_LIKE(REPLACE(REPLACE(declared_iv_dl_g, ' ', ''), ',', '.'),
                          '^-?[0-9]+([.][0-9]+)?$')
         THEN CAST(REPLACE(REPLACE(declared_iv_dl_g, ' ', ''), ',', '.') AS DECIMAL(10,4))
    END AS declared_iv_dl_g,

    CASE WHEN REGEXP_LIKE(REPLACE(REPLACE(declared_mfi, ' ', ''), ',', '.'),
                          '^-?[0-9]+([.][0-9]+)?$')
         THEN CAST(REPLACE(REPLACE(declared_mfi, ' ', ''), ',', '.') AS DECIMAL(10,4))
    END AS declared_mfi,

    CASE WHEN REGEXP_LIKE(REPLACE(REPLACE(declared_mfi_temp_c, ' ', ''), ',', '.'),
                          '^-?[0-9]+([.][0-9]+)?$')
         THEN CAST(REPLACE(REPLACE(declared_mfi_temp_c, ' ', ''), ',', '.') AS DECIMAL(10,4))
    END AS declared_mfi_temp_c,

    CASE WHEN REGEXP_LIKE(REPLACE(REPLACE(declared_mfi_load_kg, ' ', ''), ',', '.'),
                          '^-?[0-9]+([.][0-9]+)?$')
         THEN CAST(REPLACE(REPLACE(declared_mfi_load_kg, ' ', ''), ',', '.') AS DECIMAL(10,4))
    END AS declared_mfi_load_kg,

    posted_at          -- the date rule comes next
FROM silver.step2_quantity;
