-- SILVER TABLE: listings (VALID ROWS ONLY)
-- Input : silver.listings_cleaned minus any listing with an entry in silver.quarantine
-- Output: silver.listings with real CHECK constraints
-- Verified on seed 42: 500 cleaned, 34 distinct rejected, 466 valid.

USE silver;

DROP TABLE IF EXISTS listings;

CREATE TABLE listings (
    listing_id                  VARCHAR(100)  NOT NULL PRIMARY KEY,
    company_id                  VARCHAR(100)  NOT NULL,
    polymer_type                VARCHAR(10)   NOT NULL,
    form                        VARCHAR(20)   NOT NULL,
    source_type                 VARCHAR(30)   NULL,
    declared_color              VARCHAR(30)   NULL,
    location                    VARCHAR(50)   NOT NULL,
    quantity_kg                 INT           NOT NULL,
    declared_moisture_pct       DECIMAL(10,4) NULL,
    declared_contamination_pct  DECIMAL(10,4) NULL,
    declared_iv_dl_g            DECIMAL(10,4) NULL,
    declared_mfi                DECIMAL(10,4) NULL,
    declared_mfi_temp_c         DECIMAL(6,1)  NULL,
    declared_mfi_load_kg        DECIMAL(6,2)  NULL,
    posted_at                   DATETIME      NOT NULL,
    _bronze_row_id              INT           NOT NULL,
    _validated_at               TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_polymer   CHECK (polymer_type IN ('HDPE','PP','PET')),
    CONSTRAINT chk_form      CHECK (form IN ('bales','regrind','pellets','flakes')),
    CONSTRAINT chk_quantity  CHECK (quantity_kg > 0),
    CONSTRAINT chk_moisture  CHECK (declared_moisture_pct      BETWEEN 0 AND 100),
    CONSTRAINT chk_contam    CHECK (declared_contamination_pct BETWEEN 0 AND 100),
    CONSTRAINT chk_iv        CHECK (declared_iv_dl_g IS NULL OR declared_iv_dl_g > 0),
    CONSTRAINT chk_mfi       CHECK (declared_mfi IS NULL OR declared_mfi > 0),
    CONSTRAINT chk_mfi_cond  CHECK (declared_mfi IS NULL
                                    OR (declared_mfi_temp_c IS NOT NULL AND declared_mfi_load_kg IS NOT NULL))
);

INSERT INTO listings (listing_id, company_id, polymer_type, form, source_type, declared_color, location,
                      quantity_kg, declared_moisture_pct, declared_contamination_pct, declared_iv_dl_g,
                      declared_mfi, declared_mfi_temp_c, declared_mfi_load_kg, posted_at, _bronze_row_id)
SELECT c.listing_id, c.company_id, c.polymer_type, c.form, c.source_type, c.declared_color, c.location,
       c.quantity_kg, c.declared_moisture_pct, c.declared_contamination_pct, c.declared_iv_dl_g,
       c.declared_mfi, c.declared_mfi_temp_c, c.declared_mfi_load_kg, c.posted_at, c._bronze_row_id
FROM listings_cleaned c
WHERE NOT EXISTS (SELECT 1 FROM quarantine q WHERE q.listing_id = c.listing_id);

SELECT (SELECT COUNT(*) FROM listings_cleaned)             AS cleaned_total,
       (SELECT COUNT(DISTINCT listing_id) FROM quarantine) AS distinct_rejected,
       (SELECT COUNT(*) FROM listings)                     AS valid_listings;
SELECT COUNT(*) AS overlap_should_be_zero
FROM listings l JOIN quarantine q ON q.listing_id = l.listing_id;
