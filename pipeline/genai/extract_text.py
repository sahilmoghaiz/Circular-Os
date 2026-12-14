"""Task 14a: turn each datasheet PDF into plain text units, locally (no AWS, no cost).

A "unit" is what the extractor will be asked about and what labels.csv scores:
  - a normal datasheet  -> the whole document (all its pages)
  - the VANDEN catalogue -> ONE page per product sheet (pages 3-11 = 9 units)
The unit list comes straight from data/datasheets/labels.csv, so extraction and scoring
can never drift apart.

Output (git-ignored, because it is third-party text):  data/datasheets/text/<sheet_id>.txt
Run from the project root:   python pipeline/genai/extract_text.py
"""
import csv
from collections import defaultdict
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
SHEETS = ROOT / "data" / "datasheets"
PDF_DIR, OUT_DIR = SHEETS / "pdf", SHEETS / "text"
OUT_DIR.mkdir(exist_ok=True)

with open(SHEETS / "manifest.csv", encoding="utf-8") as f:
    filename = {r["doc_id"]: r["filename"] for r in csv.DictReader(f)}

# sheet_id -> (doc_id, set of pages or None for "all pages")
units = {}
pages_of = defaultdict(set)
with open(SHEETS / "labels.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        units[r["sheet_id"]] = r["doc_id"]
        pages_of[r["sheet_id"]].add(int(r["page"]))
multi = defaultdict(set)                      # docs that contain more than one sheet
for s, d in units.items():
    multi[d].add(s)

done = 0
for sheet_id, doc_id in sorted(units.items()):
    pdf_path = PDF_DIR / filename[doc_id]
    if not pdf_path.exists():
        print(f"MISSING {pdf_path.name}")
        continue
    wanted = pages_of[sheet_id] if len(multi[doc_id]) > 1 else None   # None = whole document
    chunks = []
    with pdfplumber.open(pdf_path) as pdf:
        for n, page in enumerate(pdf.pages, start=1):
            if wanted is None or n in wanted:
                chunks.append(f"[page {n}]\n{page.extract_text(layout=False) or ''}")
    text = "\n\n".join(chunks)
    (OUT_DIR / f"{sheet_id}.txt").write_text(text, encoding="utf-8")
    flag = "  <-- almost no text (scanned? needs Textract)" if len(text.strip()) < 200 else ""
    print(f"{sheet_id:12s} {len(text):6d} chars{flag}")
    done += 1
print(f"\n{done} units written to {OUT_DIR}")
