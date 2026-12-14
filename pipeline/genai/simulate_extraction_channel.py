"""Task 22: SIMULATED extraction channel for the 500 listings, calibrated on the real Stage 5 results.

Why simulate?  We ran real extraction on 21 datasheets, but the optimiser works on 500 listings that have no
real datasheets. So each listing gets what two imperfect extractors WOULD have returned, with error types and
rates measured in Stage 5 (docs/stage5_genai_extraction_findings.md). Say "simulated" wherever this is used.

Two files are written (seed 42, deterministic):
  data/output/extracted_properties.csv   WHAT THE PIPELINE MAY SEE: both extractors' values, computed flags,
                                         consensus or interval. No truth, no error types.
  data/output/extraction_truth.csv       EVALUATION ONLY: the true value and which error was injected.

Run from the project root (after python data/generator.py has written data/output/):
   python pipeline/genai/simulate_extraction_channel.py
"""
import argparse
import csv
import os
import random
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "data"))
import generator                                         # noqa: E402

# ---- Error profiles, taken from Stage 5 counts (per stated cell unless noted) ------------------------------
PROFILE = {
    "A": {  # behaves like Nova Lite: 4 of 65 unconverted x1000 units; load misread in 2 of 9 melt-flow cells
        "scale": (4 / 65, 1000.0), "other": 0.0, "cond_slip_mfi": 2 / 9, "hallucinate_absent": 5 / 30},
    "B": {  # behaves like Nova 2 Lite: 7 of 65 slips by x10; 2 of 65 other wrong values / ranges
        "scale": (7 / 65, 10.0), "other": 2 / 65, "cond_slip_mfi": 0.0, "hallucinate_absent": 2 / 30},
}
SHARED_ERROR = 2 / 97          # both extractors make the SAME mistake (Stage 5: 2 of 97 cells)
ABSENT_SHARE = 0.10            # ASSUMPTION: 10% of datasheets do not state a given property
LOAD_SLIP_KG = 5000.0          # what "5,00 kg" became in Stage 5

# physical bounds, same as pipeline/genai/uncertainty_features.py
BOUNDS = {"moisture": (0.0, 10.0), "contamination": (0.0, 100.0), "iv": (0.40, 1.20), "mfi": (0.01, 500.0)}
STD_LOADS = {0.325, 1.2, 2.16, 3.8, 5.0, 10.0, 12.5, 21.6}


def close(a, b):
    return a is not None and b is not None and abs(a - b) <= max(1e-9, 0.01 * max(abs(a), abs(b)))


def extract(rng, prof, prop, truth, shared):
    """-> (value, load_kg, error_label) for one extractor on a present property."""
    value, load = truth["value"], truth.get("load")
    if shared:
        return round(value * 10.0, 4), load, "shared_x10"
    p_scale, factor = prof["scale"]
    r = rng.random()
    if r < p_scale:
        return round(value * factor, 4), load, f"scale_x{int(factor)}"
    r -= p_scale
    if r < prof["other"]:
        return round(value * rng.choice([0.5, 1.5]), 4), load, "other_wrong"
    if prop == "mfi" and rng.random() < prof["cond_slip_mfi"]:
        return value, LOAD_SLIP_KG, "load_slip"
    return value, load, "none"


def hallucinate(rng, prop):
    lo, hi = {"moisture": (0.05, 1.0), "contamination": (0.1, 2.0), "iv": (0.64, 0.80), "mfi": (0.5, 40.0)}[prop]
    return round(rng.uniform(lo, hi), 3)


def implausible(prop, value, load):
    if value is None:
        return False
    lo, hi = BOUNDS[prop]
    return not (lo <= value <= hi) or (load is not None and load not in STD_LOADS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=os.path.join("data", "output"))
    a = ap.parse_args()
    rng = random.Random(f"channel-{a.seed}")

    with open(os.path.join(a.out, "ground_truth.csv"), encoding="utf-8") as f:
        truths = list(csv.DictReader(f))
    with open(os.path.join(a.out, "listings.csv"), encoding="utf-8") as f:
        poly = {r["listing_id"]: r["polymer_type"] for r in csv.DictReader(f)}

    pipe_rows, truth_rows = [], []
    for t in truths:
        lid = t["listing_id"]
        props = {"moisture": {"value": float(t["true_moisture_pct"])},
                 "contamination": {"value": float(t["true_contamination_pct"])}}
        if poly[lid] == "PET":
            props["iv"] = {"value": float(t["true_iv_dl_g"])}
        else:
            props["mfi"] = {"value": float(t["true_mfi"]), "load": float(t["true_mfi_load_kg"]),
                            "temp": float(t["true_mfi_temp_c"])}
        for prop, tv in props.items():
            present = rng.random() >= ABSENT_SHARE
            shared = present and rng.random() < SHARED_ERROR
            out = {}
            for m in ("A", "B"):
                if not present:
                    if rng.random() < PROFILE[m]["hallucinate_absent"]:
                        out[m] = (hallucinate(rng, prop), tv.get("load"), "hallucinated")
                    else:
                        out[m] = (None, None, "none")
                else:
                    out[m] = extract(rng, PROFILE[m], prop, tv, shared)
            (va, la, ea), (vb, lb, eb) = out["A"], out["B"]
            agree = (va is None and vb is None) or (close(va, vb) and (la == lb))
            imp = implausible(prop, va, la) or implausible(prop, vb, lb)
            vals = [v for v in (va, vb) if v is not None]
            if va is None and vb is None:
                level = "no_evidence"
            elif agree and not imp:
                level = "agreed"
            else:
                level = "flagged"
            pipe_rows.append({
                "listing_id": lid, "property": prop, "mfi_temp_c": tv.get("temp"),
                "value_a": va, "value_b": vb, "load_a": la, "load_b": lb,
                "flag_models_disagree": (not agree), "flag_implausible": imp, "evidence_level": level,
                "consensus": va if (agree and va is not None) else None,
                "lo": min(vals) if vals else None, "hi": max(vals) if vals else None,
            })
            truth_rows.append({"listing_id": lid, "property": prop, "true_value": tv["value"],
                               "true_load_kg": tv.get("load"), "present_in_document": present,
                               "error_a": ea, "error_b": eb, "shared": shared})

    generator.write_csv(os.path.join(a.out, "extracted_properties.csv"), pipe_rows)
    generator.write_csv(os.path.join(a.out, "extraction_truth.csv"), truth_rows)

    # ---- calibration check against Stage 5 -------------------------------------------------------------
    n = len(pipe_rows)
    present = [(p, t) for p, t in zip(pipe_rows, truth_rows) if t["present_in_document"]]

    def wrong(p, t, m):
        v, load = p["value_" + m.lower()], p["load_" + m.lower()]
        return v is None or not close(v, t["true_value"]) or load != t["true_load_kg"]

    err_cells = [(p, t) for p, t in present if wrong(p, t, "A") or wrong(p, t, "B")]
    flagged = [(p, t) for p, t in err_cells if p["evidence_level"] != "agreed"]
    consensus_wrong = [(p, t) for p, t in present if p["evidence_level"] == "agreed" and not close(p["consensus"], t["true_value"])]
    print(f"{n} listing-property cells ({len(present)} where the document states the property)")
    print("evidence level:", dict(Counter(p["evidence_level"] for p in pipe_rows)))
    print(f"cells where at least one extractor is wrong: {len(err_cells)} ({len(err_cells) / len(present):.0%}; Stage 5: 21 of 97 = 22%)")
    print(f"  of those, flagged (models disagree or implausible): {len(flagged)} ({len(flagged) / len(err_cells):.0%}; Stage 5: 90%)")
    print(f"  silently wrong (both agree on a wrong value): {len(consensus_wrong)}")
    for m in ("A", "B"):
        e = sum(1 for p, t in present if wrong(p, t, m))
        print(f"extractor {m}: wrong in {e} of {len(present)} present cells ({e / len(present):.1%})")
    print("wrote extracted_properties.csv and extraction_truth.csv to", a.out)


if __name__ == "__main__":
    main()
