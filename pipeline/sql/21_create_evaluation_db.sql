-- EVALUATION DATABASE: holds the generator's secret answer key (mess_log.csv).
-- Never read by the pipeline. Used only to score it.
-- Load data/output/mess_log.csv with the Table Data Import Wizard (existing table).
CREATE DATABASE IF NOT EXISTS evaluation;
USE evaluation;

DROP TABLE IF EXISTS mess_log;
CREATE TABLE mess_log (
    listing_id  VARCHAR(100),
    field       VARCHAR(100),
    mess_type   VARCHAR(40),
    kind        VARCHAR(20),     -- fixable / rejectable / info_loss
    clean_value VARCHAR(100),    -- what the value should have been
    raw_value   VARCHAR(100),    -- what the messy file contained
    detectable  VARCHAR(10)      -- True / False (as text)
);

-- Load check (verified on seed 42): expect 936 / 697 / 195 / 44
SELECT COUNT(*) AS total_events,
       SUM(kind = 'fixable')    AS fixable,
       SUM(kind = 'info_loss')  AS info_loss,
       SUM(kind = 'rejectable') AS rejectable
FROM evaluation.mess_log;
