-- =====================================================================
-- 09: CLEANING RULE 6 - THE SILVER TABLE
-- Goal : turn the chain of cleaning views into one real, typed table.
-- Input : silver.step5_dedup
-- Output: TABLE silver.listings_cleaned  (500 rows)
-- Notes : * Real column types (numbers are numbers, dates are dates).
--         * PRIMARY KEY on listing_id: the database itself refuses a second
--           copy of any listing.
--         * NO business rules here (moisture 0-100, known company, no future
--           date ...). Rows that break them are still in this table. Step 8
--           validation will separate good rows from quarantined rows.
--         * An empty company_id is stored as NULL, not as ''.
-- =====================================================================

USE silver;

DROP TABLE IF EXISTS listings_cleaned;

CREATE TABLE listings_cleaned (
    listing_id                  VARCHAR(20)   NOT NULL,
    company_id                  VARCHAR(20),
    polymer_type                VARCHAR(10),
    form                        VARCHAR(20),
    source_type                 VARCHAR(20),
    declared_color              VARCHAR(20),
    location                    VARCHAR(50),
    quantity_kg                 INT,
    declared_moisture_pct       DECIMAL(10,4),
    declared_contamination_pct  DECIMAL(10,4),
    declared_iv_dl_g            DECIMAL(10,4),
    declared_mfi                DECIMAL(10,4),
    declared_mfi_temp_c         DECIMAL(6,1),
    declared_mfi_load_kg        DECIMAL(6,2),
    posted_at                   DATETIME,
    _bronze_row_id              INT           NOT NULL,   -- which bronze row it came from
    _cleaned_at                 TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (listing_id)
);

INSERT INTO listings_cleaned
    (listing_id, company_id, polymer_type, form, source_type, declared_color, location,
     quantity_kg, declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
     declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg, posted_at, _bronze_row_id)
SELECT
    listing_id,
    NULLIF(company_id, ''),           -- empty text becomes a real NULL
    polymer_type, form, source_type, declared_color, location,
    quantity_kg,
    declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
    declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg,
    posted_at,
    _row_id
FROM silver.step5_dedup;
