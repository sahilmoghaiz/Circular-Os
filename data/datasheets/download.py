"""Download the public datasheets listed in manifest.csv into data/datasheets/pdf/.

The PDFs belong to their publishers. They are used locally to test extraction and are NOT
committed to the repository (the pdf/ folder is git-ignored); the manifest only records
where each one came from.

Run from the project root:   python data\datasheets\download.py
Safe to re-run: files that already exist are skipped. Some sites may refuse a download;
the script reports those so you can save them by hand from the link in manifest.csv.
"""
import csv
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "pdf"
OUT.mkdir(exist_ok=True)

ok = failed = skipped = 0
for row in csv.DictReader(open(HERE / "manifest.csv", newline="", encoding="utf-8")):
    target = OUT / row["filename"]
    if target.exists() and target.stat().st_size > 1000:
        print(f"skip   {row['doc_id']}  (already downloaded)")
        skipped += 1
        continue
    try:
        req = urllib.request.Request(row["source_url"], headers={"User-Agent": "Mozilla/5.0 (CircularOS research)"})
        data = urllib.request.urlopen(req, timeout=60).read()
        if not data.startswith(b"%PDF"):
            raise ValueError("not a PDF (got a web page instead?)")
        target.write_bytes(data)
        print(f"OK     {row['doc_id']}  {len(data):>9,} bytes")
        ok += 1
    except Exception as e:
        print(f"FAILED {row['doc_id']}  {e}   -> save by hand from {row['source_url']}")
        failed += 1

print(f"\ndownloaded {ok}, skipped {skipped}, failed {failed}")
