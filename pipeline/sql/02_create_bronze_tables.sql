-- 02: Bronze table for raw listings. Every source column is text so that no
-- value is rejected or changed on the way in (raw data has '0.6%', '2,16',
-- '24/09/2026'). Types are applied in silver.
-- The columns starting with '_' are audit columns filled in by MySQL.

USE bronze;

DROP TABLE IF EXISTS listings;
CREATE TABLE listings (
    _row_id                     INT AUTO_INCREMENT PRIMARY KEY,
    listing_id                  VARCHAR(100),
    company_id                  VARCHAR(100),
    polymer_type                VARCHAR(100),
    form                        VARCHAR(100),
    source_type                 VARCHAR(100),
    quantity                    VARCHAR(100),
    quantity_unit               VARCHAR(100),
    location                    VARCHAR(100),
    declared_moisture_pct       VARCHAR(100),
    declared_contamination_pct  VARCHAR(100),
    declared_iv_dl_g            VARCHAR(100),
    declared_mfi                VARCHAR(100),
    declared_mfi_temp_c         VARCHAR(100),
    declared_mfi_load_kg        VARCHAR(100),
    declared_color              VARCHAR(100),
    posted_at                   VARCHAR(100),
    _source_file                VARCHAR(100) DEFAULT 'listings_raw.csv',
    _loaded_at                  TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

DESCRIBE listings;
