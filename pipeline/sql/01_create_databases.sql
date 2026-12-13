-- 01: Create the three layers. In MySQL a "schema" and a "database" are the same thing.
--   bronze = raw data exactly as received
--   silver = cleaned and validated data
--   gold   = final tables used by the application and optimisation

CREATE DATABASE IF NOT EXISTS bronze;
CREATE DATABASE IF NOT EXISTS silver;
CREATE DATABASE IF NOT EXISTS gold;

SHOW DATABASES;
