-- Bronze layer: raw data exactly as received. Every source column is text,
-- so no value can be rejected or silently changed on the way in.
-- The three "_" columns are audit columns added at load time.

CREATE OR REPLACE TABLE bronze_listings (
    listing_id                  VARCHAR,
    company_id                  VARCHAR,
    polymer_type                VARCHAR,
    form                        VARCHAR,
    source_type                 VARCHAR,
    quantity                    VARCHAR,
    quantity_unit               VARCHAR,
    location                    VARCHAR,
    declared_moisture_pct       VARCHAR,
    declared_contamination_pct  VARCHAR,
    declared_iv_dl_g            VARCHAR,
    declared_mfi                VARCHAR,
    declared_mfi_temp_c         VARCHAR,
    declared_mfi_load_kg        VARCHAR,
    declared_color              VARCHAR,
    posted_at                   VARCHAR,
    _row_number                 INTEGER,    -- line position in the source file
    _source_file                VARCHAR,    -- which file the row came from
    _loaded_at                  TIMESTAMP   -- when it was loaded
);

-- Registered companies (the reference list used later to check company_id).
CREATE OR REPLACE TABLE bronze_companies (
    company_id  VARCHAR,
    city        VARCHAR,
    _source_file VARCHAR,
    _loaded_at   TIMESTAMP
);
