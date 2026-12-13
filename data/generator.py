"""Synthetic data generator for CircularOS: a batch of plastics listings.

Builds N listings and their ground-truth rows from the config in
data/config/plastics.py, and saves them as CSV files.

Declarations: the values a supplier DECLARES differ from the TRUE values in
realistic ways (rounding, measurement noise, optimism). Ground truth never
changes. Each company has a fixed declaration profile.

Task 5 scope: a messy raw version of the listings (listings_raw.csv) plus a
log of every change (mess_log.csv). The clean files are unchanged.
See data/mess.py.

Not here yet: prices (no sourced data).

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

import mess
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


# --- Supplier declarations ---------------------------------------------------

# How suppliers misreport. basis = assumption: no real data exists on this, so
# these are simulation settings. The experiments will vary them (a sensitivity
# analysis) to show the results do not depend on one choice.
#   noise_sd   relative measurement noise (0.08 means about 8 percent)
#   optimism   moisture and contamination are shaded this fraction towards
#              "better" (lower) than the truth
#   decimals   rounding used for stated moisture and contamination
DECLARATION_PROFILES = {
    "careful":    {"noise_sd": 0.03, "optimism": 0.00, "decimals": 2},
    "typical":    {"noise_sd": 0.08, "optimism": 0.05, "decimals": 1},
    "optimistic": {"noise_sd": 0.08, "optimism": 0.25, "decimals": 1},
}

# Share of companies with each profile. basis = assumption.
PROFILE_WEIGHTS = {"careful": 0.30, "typical": 0.50, "optimistic": 0.20}


def make_profiles(rng, companies):
    """Give every company one fixed declaration profile."""
    names = list(PROFILE_WEIGHTS)
    weights = [PROFILE_WEIGHTS[name] for name in names]
    return {cid: rng.choices(names, weights=weights)[0] for cid in companies}


def declare(rng, true_value, profile, shade, decimals, floor):
    """Return the value a supplier would state for a true value.

    shade -> apply optimism (only for moisture and contamination, where
             lower means better).
    floor -> smallest value allowed (0 for percentages, above 0 for IV
             and melt flow).
    """
    value = true_value
    if shade:
        value *= 1 - profile["optimism"]
    value *= 1 + rng.gauss(0, profile["noise_sd"])
    return round(max(value, floor), decimals)


def apply_declarations(rng, listing, truth, profile_name):
    """Replace the declared values in a listing with misreported ones.

    The truth row is only read, never changed. The color and the melt flow
    test conditions stay exactly as they are.
    """
    profile = DECLARATION_PROFILES[profile_name]
    d = profile["decimals"]

    listing["declared_moisture_pct"] = declare(
        rng, truth["true_moisture_pct"], profile, True, d, 0.0)
    listing["declared_contamination_pct"] = declare(
        rng, truth["true_contamination_pct"], profile, True, d, 0.0)

    if truth["true_iv_dl_g"] is not None:
        listing["declared_iv_dl_g"] = declare(
            rng, truth["true_iv_dl_g"], profile, False, 2, 0.01)
    if truth["true_mfi"] is not None:
        listing["declared_mfi"] = declare(
            rng, truth["true_mfi"], profile, False, 1, 0.1)


# --- A batch and the CSV files ----------------------------------------------

def generate_batch(n, seed):
    """Return (listings, truths, companies, profiles).

    The same n and seed always give the same batch. Declarations use their
    own random stream, so the true values are exactly what they were before
    declarations existed.
    """
    rng = random.Random(seed)
    companies = make_companies(rng)

    decl_rng = random.Random(f"declarations-{seed}")
    profiles = make_profiles(decl_rng, companies)

    listings, truths = [], []
    for i in range(1, n + 1):
        listing, truth = generate_listing(rng, f"L{i:05d}", companies)
        apply_declarations(decl_rng, listing, truth, profiles[listing["company_id"]])
        listings.append(listing)
        truths.append(truth)
    return listings, truths, companies, profiles


def write_csv(path, rows, fieldnames=None):
    """Write a list of dictionaries as a CSV file. None becomes an empty cell."""
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Generate clean plastics listings.")
    parser.add_argument("--n", type=int, default=500, help="number of listings")
    parser.add_argument("--seed", type=int, default=42, help="random seed")
    parser.add_argument("--out", default=os.path.join("data", "output"),
                        help="output folder")
    args = parser.parse_args()

    listings, truths, companies, profiles = generate_batch(args.n, args.seed)

    os.makedirs(args.out, exist_ok=True)
    listings_path = os.path.join(args.out, "listings.csv")
    truth_path = os.path.join(args.out, "ground_truth.csv")
    companies_path = os.path.join(args.out, "companies.csv")
    write_csv(listings_path, listings)
    write_csv(truth_path, truths)
    # Evaluation only: shows which companies misreport and how.
    write_csv(companies_path, [
        {"company_id": cid, "city": companies[cid], "declaration_profile": profiles[cid]}
        for cid in companies
    ])

    # The messy raw version, plus a log of every change. Own random stream,
    # so the clean files above are exactly what they were before.
    mess_rng = random.Random(f"mess-{args.seed}")
    raw_rows, events = mess.inject_mess(mess_rng, listings, REFERENCE_DATE)
    raw_path = os.path.join(args.out, "listings_raw.csv")
    log_path = os.path.join(args.out, "mess_log.csv")
    write_csv(raw_path, raw_rows, mess.RAW_COLUMNS)
    write_csv(log_path, events, mess.EVENT_COLUMNS)

    mix = Counter(row["polymer_type"] for row in listings)
    profile_mix = Counter(profiles.values())
    kinds = Counter(event["kind"] for event in events)
    print(f"Wrote {len(listings)} listings to {listings_path}")
    print(f"Wrote {len(truths)} ground-truth rows to {truth_path}")
    print(f"Wrote {len(companies)} companies to {companies_path}")
    print(f"Wrote {len(raw_rows)} raw rows to {raw_path}")
    print(f"Wrote {len(events)} mess events to {log_path}")
    print("Mess by kind:", dict(sorted(kinds.items())))
    print("Polymer mix:", dict(sorted(mix.items())))
    print("Declaration profiles:", dict(sorted(profile_mix.items())))
    print("First listing:", listings[0])


if __name__ == "__main__":
    main()
