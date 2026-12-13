-- =====================================================================
-- 10: BRONZE TABLE FOR THE COMPANY LIST
-- The validation step (task 8) needs the list of registered companies to
-- check that every listing's company_id exists.
-- companies.csv also contains a column called declaration_profile. That is
-- a hidden answer used only by the data generator and must NEVER reach the
-- pipeline. So this table has only company_id and city, and when importing
-- the file the declaration_profile column is left unticked.
-- =====================================================================

USE bronze;

DROP TABLE IF EXISTS companies;
CREATE TABLE companies (
    _row_id       INT AUTO_INCREMENT PRIMARY KEY,
    company_id    VARCHAR(100),
    city          VARCHAR(100),
    _source_file  VARCHAR(100) DEFAULT 'companies.csv',
    _loaded_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

DESCRIBE companies;
