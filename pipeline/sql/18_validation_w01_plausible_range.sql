-- VALIDATION RULE W01 - VALUE OUTSIDE PLAUSIBLE RANGE (WARNING ONLY)
-- Input : silver.listings_cleaned
-- Output: silver.plausible_ranges (reference), silver.warnings (flags)
-- A flagged row is NOT removed. Verified on seed 42: 42 flags on 41 listings.

USE silver;

DROP TABLE IF EXISTS plausible_ranges;
CREATE TABLE plausible_ranges (
    polymer_type  VARCHAR(10)   NOT NULL,
    property_name VARCHAR(30)   NOT NULL,
    min_value     DECIMAL(10,4) NOT NULL,
    max_value     DECIMAL(10,4) NOT NULL,
    temp_c        DECIMAL(6,1)  NULL,
    load_kg       DECIMAL(6,2)  NULL
);

INSERT INTO plausible_ranges VALUES
('PET',  'moisture_pct',      0.05, 1.0,  NULL, NULL),
('PET',  'contamination_pct', 0.0,  0.5,  NULL, NULL),
('PET',  'iv_dl_g',           0.64, 0.80, NULL, NULL),
('HDPE', 'moisture_pct',      0.05, 1.0,  NULL, NULL),
('HDPE', 'contamination_pct', 0.1,  2.0,  NULL, NULL),
('HDPE', 'mfi',               0.2,  3.0,  190,  2.16),
('HDPE', 'mfi',               2.5,  36.0, 190,  5.0),
('PP',   'moisture_pct',      0.02, 0.8,  NULL, NULL),
('PP',   'contamination_pct', 0.1,  5.0,  NULL, NULL),
('PP',   'mfi',               5.0,  45.0, 230,  2.16);

CREATE TABLE IF NOT EXISTS warnings (
    warning_id      INT AUTO_INCREMENT PRIMARY KEY,
    listing_id      VARCHAR(100),
    rule_code       VARCHAR(10),
    reason          VARCHAR(200),
    offending_value VARCHAR(100),
    expected_range  VARCHAR(50),
    _bronze_row_id  INT,
    flagged_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX (listing_id), INDEX (rule_code)
);

DELETE FROM warnings WHERE rule_code = 'W01';

INSERT INTO warnings (listing_id, rule_code, reason, offending_value, expected_range, _bronze_row_id)
SELECT l.listing_id, 'W01', CONCAT('Moisture outside usual range for ', l.polymer_type),
       CAST(l.declared_moisture_pct AS CHAR),
       CONCAT(r.min_value, ' to ', r.max_value), l._bronze_row_id
FROM listings_cleaned l
JOIN plausible_ranges r ON r.polymer_type = l.polymer_type AND r.property_name = 'moisture_pct'
WHERE l.declared_moisture_pct BETWEEN 0 AND 100
  AND (l.declared_moisture_pct < r.min_value OR l.declared_moisture_pct > r.max_value)
UNION ALL
SELECT l.listing_id, 'W01', CONCAT('Contamination outside usual range for ', l.polymer_type),
       CAST(l.declared_contamination_pct AS CHAR),
       CONCAT(r.min_value, ' to ', r.max_value), l._bronze_row_id
FROM listings_cleaned l
JOIN plausible_ranges r ON r.polymer_type = l.polymer_type AND r.property_name = 'contamination_pct'
WHERE l.declared_contamination_pct BETWEEN 0 AND 100
  AND (l.declared_contamination_pct < r.min_value OR l.declared_contamination_pct > r.max_value)
UNION ALL
SELECT l.listing_id, 'W01', CONCAT('Intrinsic viscosity outside usual range for ', l.polymer_type),
       CAST(l.declared_iv_dl_g AS CHAR),
       CONCAT(r.min_value, ' to ', r.max_value), l._bronze_row_id
FROM listings_cleaned l
JOIN plausible_ranges r ON r.polymer_type = l.polymer_type AND r.property_name = 'iv_dl_g'
WHERE l.declared_iv_dl_g > 0
  AND (l.declared_iv_dl_g < r.min_value OR l.declared_iv_dl_g > r.max_value)
UNION ALL
SELECT l.listing_id, 'W01', CONCAT('Melt flow outside usual range for ', l.polymer_type),
       CAST(l.declared_mfi AS CHAR),
       CONCAT(r.min_value, ' to ', r.max_value, ' @', r.temp_c, 'C/', r.load_kg, 'kg'), l._bronze_row_id
FROM listings_cleaned l
JOIN plausible_ranges r ON r.polymer_type = l.polymer_type AND r.property_name = 'mfi'
 AND r.temp_c = l.declared_mfi_temp_c AND r.load_kg = l.declared_mfi_load_kg
WHERE l.declared_mfi > 0
  AND (l.declared_mfi < r.min_value OR l.declared_mfi > r.max_value);

SELECT COUNT(*) AS total_warnings FROM warnings WHERE rule_code = 'W01';
SELECT SUBSTRING_INDEX(reason, ' outside', 1) AS property, COUNT(*) AS n
FROM warnings WHERE rule_code = 'W01' GROUP BY property ORDER BY property;
