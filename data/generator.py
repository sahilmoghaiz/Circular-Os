"""Synthetic data generator for CircularOS: one clean plastics listing.

Task 2 scope: build ONE clean listing and its ground-truth row from the
config in data/config/plastics.py.

Not here yet (later tasks): company, location and posting time, prices,
supplier declarations that differ from the truth, injected mess, file output.

Run from the repository root:
    python data\\generator.py
"""

import json
import math
import random

from config import plastics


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


def generate_listing(rng, listing_id):
    """Return (listing, truth) for one clean plastics listing.

    truth   -> the real values; used by the generator and evaluation only.
    listing -> what the supplier states. In this clean version the declared
               values equal the truth. Task 4 will make them differ.
    """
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
        "polymer_type": polymer,
        "form": form,
        "source_type": source_type,
        "quantity_kg": quantity_kg,
        "declared_moisture_pct": moisture,
        "declared_contamination_pct": contamination,
        "declared_iv_dl_g": iv,
        "declared_mfi": mfi,
        "declared_mfi_temp_c": mfi_temp_c,
        "declared_mfi_load_kg": mfi_load_kg,
        "declared_color": color,
    }
    return listing, truth


if __name__ == "__main__":
    # A fixed seed gives the same output every run, so we can compare notes.
    rng = random.Random(42)
    for n in range(1, 4):
        listing, truth = generate_listing(rng, f"L{n:04d}")
        print(f"--- listing {listing['listing_id']} ---")
        print("LISTING:", json.dumps(listing))
        print("TRUTH:  ", json.dumps(truth))
