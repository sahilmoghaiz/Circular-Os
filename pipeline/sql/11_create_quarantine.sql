-- =====================================================================
-- 11: QUARANTINE TABLE AND RULE LIST  (task 8)
-- quarantine       : one row per rule a listing breaks. A listing can appear
--                    more than once if it breaks several rules.
-- validation_rules : the rulebook. Each rule has a code, a severity and a
--                    plain-English description.
--                    REJECT  = the listing goes to quarantine and is not used.
--                    WARN    = the listing stays valid but is flagged.
-- =====================================================================

USE silver;

DROP TABLE IF EXISTS quarantine;
CREATE TABLE quarantine (
    quarantine_id   INT AUTO_INCREMENT PRIMARY KEY,
    listing_id      VARCHAR(20)  NOT NULL,
    rule_code       VARCHAR(10)  NOT NULL,
    reason          VARCHAR(200) NOT NULL,   -- readable text, used later in the email
    offending_value VARCHAR(100),            -- the bad value, if there is one
    _bronze_row_id  INT,
    quarantined_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_listing (listing_id),
    INDEX idx_rule (rule_code)
);

DROP TABLE IF EXISTS validation_rules;
CREATE TABLE validation_rules (
    rule_code    VARCHAR(10)  PRIMARY KEY,
    severity     VARCHAR(10)  NOT NULL,      -- REJECT or WARN
    description  VARCHAR(200) NOT NULL
);

INSERT INTO validation_rules (rule_code, severity, description) VALUES
 ('R01', 'REJECT', 'A required field is missing (company, polymer, form, quantity, location, date)'),
 ('R02', 'REJECT', 'The company_id is not in the registered company list'),
 ('R03', 'REJECT', 'Quantity is zero or negative'),
 ('R04', 'REJECT', 'The posting date is after the reference date (future date)'),
 ('R05', 'REJECT', 'Moisture or contamination is below 0 or above 100'),
 ('R06', 'REJECT', 'Melt flow is zero or negative, or given without its temperature and load'),
 ('W01', 'WARN',   'A declared value is outside the plausible range for that polymer');

SELECT * FROM validation_rules;
