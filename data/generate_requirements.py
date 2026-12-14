"""Generate recipient requirements and a city distance table (Task 21).

Run from the project root:   python data/generate_requirements.py
Writes (clean, deterministic, seed 42):
  data/output/requirements.csv      what recipients want (a spec, a quantity, a distance limit)
  data/output/city_distances.csv    road-distance estimate between every pair of the 15 cities

The recipients are some of the SAME 40 companies as the sellers (a company can both sell and buy).
Requirements are modelled on specs read in real datasheets (see config/plastics.py REQUIREMENT_TEMPLATES).
Quantities, the number of recipients, the distance limit and the 20% tolerance are ASSUMPTIONS.
"""
import argparse
import csv
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generator                                    # noqa: E402
from config import plastics as cfg                  # noqa: E402

# Approximate city centres (latitude, longitude in degrees), from general knowledge; good to about 0.05 degrees.
CITY_COORDS = {
    "Mumbai": (19.076, 72.878), "Pune": (18.520, 73.857), "Ahmedabad": (23.023, 72.572),
    "Surat": (21.170, 72.831), "Vadodara": (22.307, 73.181), "Chennai": (13.083, 80.270),
    "Coimbatore": (11.017, 76.956), "Bengaluru": (12.972, 77.594), "Hyderabad": (17.385, 78.487),
    "Kolkata": (22.573, 88.364), "Delhi": (28.614, 77.209), "Ludhiana": (30.901, 75.857),
    "Kanpur": (26.449, 80.332), "Jaipur": (26.912, 75.787), "Nagpur": (21.146, 79.088),
}


def haversine_km(a, b):
    (la1, lo1), (la2, lo2) = a, b
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=os.path.join("data", "output"))
    a = ap.parse_args()

    assert set(CITY_COORDS) == set(generator.CITIES), "city list and coordinates must match"
    _, _, companies, _ = generator.generate_batch(500, a.seed)      # same companies as the listings

    rng = random.Random(f"requirements-{a.seed}")
    recipients = sorted(rng.sample(sorted(companies), cfg.RECIPIENT_COUNT))
    polymers = ["PET", "HDPE", "PP"]
    rows = []
    n = 0
    for cid in recipients:
        for _ in range(rng.randint(*cfg.REQUIREMENT_LINES_PER_RECIPIENT)):
            n += 1
            poly = rng.choice(polymers)
            t = rng.choice(cfg.REQUIREMENT_TEMPLATES[poly])
            forms = cfg.FORMS_BY_POLYMER[poly]
            accepted = rng.sample(forms, rng.randint(1, len(forms)))
            rows.append({
                "requirement_id": f"R{n:03d}", "company_id": cid, "city": companies[cid], "polymer_type": poly,
                "accepted_forms": "|".join(sorted(accepted)),
                "demand_kg": int(round(rng.uniform(cfg.DEMAND_KG["min"], cfg.DEMAND_KG["max"]), -3)),
                "max_distance_km": cfg.MAX_DISTANCE_KM, "tolerance_pct": cfg.TOLERANCE_PCT,
                "iv_min": t.get("iv_min"), "iv_max": t.get("iv_max"),
                "mfi_min": t.get("mfi_min"), "mfi_max": t.get("mfi_max"),
                "mfi_temp_c": t.get("mfi_temp_c"), "mfi_load_kg": t.get("mfi_load_kg"),
                "moisture_max_pct": t["moisture_max"], "contamination_max_pct": t["contamination_max"],
                "template": t["name"], "spec_basis": t["basis"],
            })

    os.makedirs(a.out, exist_ok=True)
    generator.write_csv(os.path.join(a.out, "requirements.csv"), rows)

    dist = []
    for c1 in generator.CITIES:
        for c2 in generator.CITIES:
            km = 0.0 if c1 == c2 else haversine_km(CITY_COORDS[c1], CITY_COORDS[c2]) * cfg.ROAD_FACTOR
            dist.append({"city_from": c1, "city_to": c2, "road_km": round(km, 1)})
    generator.write_csv(os.path.join(a.out, "city_distances.csv"), dist)

    demand = {p: sum(r["demand_kg"] for r in rows if r["polymer_type"] == p) for p in polymers}
    print(f"{len(rows)} requirement lines from {len(recipients)} recipient companies; demand kg by polymer: {demand}")
    print(f"{len(dist)} city pairs; longest {max(d['road_km'] for d in dist)} km (estimate)")


if __name__ == "__main__":
    main()
