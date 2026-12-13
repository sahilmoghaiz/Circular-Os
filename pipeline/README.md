# pipeline

SQL for the bronze, silver and gold layers (MySQL 8). Run the scripts in
`sql/` in numeric order, each in its own query tab in MySQL Workbench.

| Script | What it does |
|---|---|
| 01_create_databases.sql | creates bronze, silver, gold |
| 02_create_bronze_tables.sql | creates `bronze.listings` (all text + audit columns) |
| 03_verify_bronze_load.sql | checks the CSV import (515, 500, 26, 40) |

Load `data/output/listings_raw.csv` into `bronze.listings` with the Table Data
Import Wizard between scripts 02 and 03. Ground truth and the mess log are
never loaded: they are for evaluation only.
