"""Task 6: load raw CSV files into the bronze layer of a local DuckDB database.

Nothing is cleaned here. Every value is stored as text, exactly as received.
Only files the pipeline is allowed to see are loaded: ground_truth.csv and
mess_log.csv are evaluation-only and are never touched.

Usage:  python pipeline/load_bronze.py --data data/output --db data/output/circularos.duckdb
"""
import argparse
from pathlib import Path

import duckdb

SQL_DIR = Path(__file__).parent / "sql"


def load_bronze(data_dir, db_path):
    data_dir, db_path = Path(data_dir), Path(db_path)
    raw_file = data_dir / "listings_raw.csv"
    companies_file = data_dir / "companies.csv"

    con = duckdb.connect(str(db_path))
    con.execute((SQL_DIR / "01_create_bronze.sql").read_text())

    # all_varchar=true: read every column as text. No type guessing.
    # Loading goes through a staging view so audit columns can be added.
    con.execute(f"""
        INSERT INTO bronze_listings
        SELECT r.* EXCLUDE (_n), r._n, ?, now()
        FROM (
            SELECT *, row_number() OVER () AS _n
            FROM read_csv(?, header=true, all_varchar=true, delim=',')
        ) r
    """, [raw_file.name, str(raw_file)])

    # Only company_id and city. 'declaration_profile' is a generator secret.
    con.execute("""
        INSERT INTO bronze_companies
        SELECT company_id, city, ?, now()
        FROM read_csv(?, header=true, all_varchar=true)
    """, [companies_file.name, str(companies_file)])

    n_list = con.execute("SELECT count(*) FROM bronze_listings").fetchone()[0]
    n_comp = con.execute("SELECT count(*) FROM bronze_companies").fetchone()[0]
    con.close()
    return n_list, n_comp


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", default="data/output")
    p.add_argument("--db", default="data/output/circularos.duckdb")
    a = p.parse_args()
    n_list, n_comp = load_bronze(a.data, a.db)
    print(f"Loaded {n_list} rows into bronze_listings")
    print(f"Loaded {n_comp} rows into bronze_companies")
    print(f"Database: {a.db}")


if __name__ == "__main__":
    main()
