"""Synthetic data generator for CircularOS: a batch of clean plastics listings.

Task 3 scope: build N clean listings and their ground-truth rows from the
config in data/config/plastics.py, and save them as CSV files.

Not here yet (later tasks): prices, supplier declarations that differ from the
truth (task 4), and injected mess (task 5).

Run from the repository root:
    python data\\generator.py
    python data\\generator.py --n 1000 --seed 7
"""

import argparse
import csv
import math
import os
import random
from collections import Counter
from datetime import datetime, timedelta

from config import plastics

# --- Companies, locations and posting times -------------------------------

COMPANY_COUNT = 40

# Industrial cities. basis = assumption: we have not fixed the market yet.
CITIES = [
    "Mumbai", "Pune", "Ahmedabad", "Surat", "Vadodara", "Chennai",
    "Coimbatore", "Bengaluru", "Hyderabad", "Kolkata", "Delhi",
    "Ludhiana", "Kanpur", "Jaipur", "Nagpur",
]

# A fixed reference date keeps the output the same whenever you run it.
REFERENCE_DATE = datetime(2026, 12, 1, 12, 0, 0)
POSTING_WINDOW_DAYS = 90


def make_companies(rng):
    """Create synthetic companies, each with one fixed home city."""
    return {f"C{n:03d}": rng.choice(CITIES) for n in range(1, COMPANY_COUNT + 1)}


# --- Random value helpers --------------------------------------------------

def draw(rng, low, high, decimals):
    """Pick a value between low and high, rounded to some decimals."""
    return round(rng.uniform(low, high), decimals)


def draw_log(rng, low, high, decimals):
    """Pick a value so that small and large values are equally likely.

    Melt flow spans a wide range (0.2 to 36), so a plain uniform draw
    would almost always give large values. Drawing evenly on a log scale
    avoids that.
    """
    value = math.exp(rng.uniform(math.log(low), math.log(high)))
    return round(value, decimals)


# --- One listing -------------------------------------------------------------

def generate_listing(rng, listing_id, companies):
    """Return (listing, truth) for one clean plastics listing.

    truth   -> the real values; used by the generator and evaluation only.
    listing -> what the supplier states. In this clean version the declared
               values equal the truth. Task 4 will make them differ.
    """
    company_id = rng.choice(list(companies))
    location = companies[company_id]
    seconds_back = rng.randint(0, POSTING_WINDOW_DAYS * 24 * 3600)
    posted_at = REFERENCE_DATE - timedelta(seconds=seconds_back)

    polymer = rng.choice(plastics.POLYMERS)
    quality = plastics.QUALITY_RANGES[polymer]

    form = rng.choice(plastics.FORMS_BY_POLYMER[polymer])
    source_type = rng.choice(plastics.SOURCE_TYPES)
    color = rng.choice(plastics.COLORS_BY_POLYMER[polymer])

    # Lot size, rounded to the nearest 10 kg.
    qty = plastics.QUANTITY_KG
    quantity_kg = int(round(rng.uniform(qty["min"], qty["max"]) / 10) * 10)

    moisture = draw(rng, quality["moisture_pct"]["min"], quality["moisture_pct"]["max"], 2)
    contamination = draw(
        rng, quality["contamination_pct"]["min"], quality["contamination_pct"]["max"], 2
    )

    # PET is graded by intrinsic viscosity (IV); HDPE and PP by melt flow (MFI).
    iv = None
    mfi = mfi_temp_c = mfi_load_kg = None
    if polymer == "PET":
        iv = draw(rng, quality["iv_dl_g"]["min"], quality["iv_dl_g"]["max"], 2)
    else:
        # A melt flow value only makes sense with its test conditions,
        # so we pick a condition first, then a value inside its range.
        condition = rng.choice(plastics.MFI_RANGES[polymer])
        mfi = draw_log(rng, condition["min"], condition["max"], 1)
        mfi_temp_c = condition["temp_c"]
        mfi_load_kg = condition["load_kg"]

    truth = {
        "listing_id": listing_id,
        "true_moisture_pct": moisture,
        "true_contamination_pct": contamination,
        "true_iv_dl_g": iv,
        "true_mfi": mfi,
        "true_mfi_temp_c": mfi_temp_c,
        "true_mfi_load_kg": mfi_load_kg,
        "true_color": color,
    }

    listing = {
        "listing_id": listing_id,
        "company_id": company_id,
        "polymer_type": polymer,
        "form": form,
        "source_type": source_type,
        "quantity_kg": quantity_kg,
        "location": location,
        "declared_moisture_pct": moisture,
        "declared_contamination_pct": contamination,
        "declared_iv_dl_g": iv,
        "declared_mfi": mfi,
        "declared_mfi_temp_c": mfi_temp_c,
        "declared_mfi_load_kg": mfi_load_kg,
        "declared_color": color,
        "posted_at": posted_at.strftime("%Y-%m-%d %H:%M:%S"),
    }
    return listing, truth


# --- A batch and the CSV files ----------------------------------------------

def generate_batch(n, seed):
    """Return (listings, truths), two lists of n rows each.

    One shared random generator drives everything, so the same n and seed
    always give the same batch.
    """
    rng = random.Random(seed)
    companies = make_companies(rng)
    listings, truths = [], []
    for i in range(1, n + 1):
        listing, truth = generate_listing(rng, f"L{i:05d}", companies)
        listings.append(listing)
        truths.append(truth)
    return listings, truths


def write_csv(path, rows):
    """Write a list of dictionaries as a CSV file. None becomes an empty cell."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Generate clean plastics listings.")
    parser.add_argument("--n", type=int, default=500, help="number of listings")
    parser.add_argument("--seed", type=int, default=42, help="random seed")
    parser.add_argument("--out", default=os.path.join("data", "output"),
                        help="output folder")
    args = parser.parse_args()

    listings, truths = generate_batch(args.n, args.seed)

    os.makedirs(args.out, exist_ok=True)
    listings_path = os.path.join(args.out, "listings.csv")
    truth_path = os.path.join(args.out, "ground_truth.csv")
    write_csv(listings_path, listings)
    write_csv(truth_path, truths)

    mix = Counter(row["polymer_type"] for row in listings)
    print(f"Wrote {len(listings)} listings to {listings_path}")
    print(f"Wrote {len(truths)} ground-truth rows to {truth_path}")
    print("Polymer mix:", dict(sorted(mix.items())))
    print("First listing:", listings[0])


if __name__ == "__main__":
    main()
