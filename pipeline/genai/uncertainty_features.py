"""Task 15b: uncertainty features for each extracted (sheet, property) cell, and how well each one
predicts that the extraction is WRONG.   Run after score_extractions.py:
   python pipeline/genai/uncertainty_features.py

Features (all computed from the model's own output + the datasheet text, never from the labels):
  F1 runs_disagree     the repeated runs did not all give the same answer
  F2 implausible       the value (after unit conversion) or the melt-flow test load/temperature is physically impossible
  F3 unusual_condition melt flow tested at a temperature that is not normal for that polymer (HDPE 190C, PP 230C)
  F4 evidence_missing  at least one run's evidence quote does not appear in the datasheet text
  F5 unit_flagged      at least one run set unit_ok=false
  F6 models_disagree   a second model's majority answer for the same cell is different

The labels are used ONLY at the end, to count how many true errors each feature catches.
HONEST CAVEAT (also for the paper): the plausible bounds are physical limits written down from domain
knowledge, but the feature SET was chosen after we saw which errors occurred (unconverted units, a 5000 kg
load). So these numbers are optimistic until repeated on datasheets we have not looked at yet.
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_extractions import PROPS, SHEETS, answer_view, signature, squash   # noqa: E402

# physical limits in the canonical unit (deliberately generous: filled compounds exist)
BOUNDS = {"density": (0.80, 2.50), "bulk_density": (0.05, 1.00), "moisture": (0.0, 10.0),
          "contamination": (0.0, 100.0), "intrinsic_viscosity": (0.40, 1.20), "melt_flow": (0.01, 500.0)}
LOAD_KG = {0.325, 1.2, 2.16, 3.8, 5.0, 10.0, 12.5, 21.6}          # loads used in ISO 1133
NORMAL_TEMP = {"HDPE": 190.0, "PP": 230.0}


def implausible(prop, av):
    if av["shape"] is None:
        return False
    lo, hi = BOUNDS[prop]
    if any(not (lo <= n <= hi) for n in av["shape"][1]):
        return True
    if prop == "melt_flow":
        if av["load"] is not None and av["load"] not in LOAD_KG:
            return True
        if av["temp"] is not None and not (100 <= av["temp"] <= 400):
            return True
    return False


def main():
    with open(SHEETS / "label_sheets.csv", encoding="utf-8") as f:
        polymer = {r["sheet_id"]: r["polymer"] for r in csv.DictReader(f)}
    text = {s: squash((SHEETS / "text" / f"{s}.txt").read_text(encoding="utf-8")) for s in polymer}
    with open(SHEETS / "scores_cells.csv", encoding="utf-8") as f:
        scored = {(r["model"], r["sheet_id"], r["property"]): r for r in csv.DictReader(f)}

    runs = defaultdict(dict)
    with open(SHEETS / "extractions.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if not r.get("mock") and r.get("parsed"):
                runs[(r["model"], r["sheet_id"])][r["run"]] = r["parsed"]

    rows = []
    majority = {}
    for (m, sheet), answers in sorted(runs.items()):
        for prop in PROPS[polymer[sheet]]:
            key = (m, sheet, prop)
            if key not in scored:
                continue
            views = [answer_view(d, prop) for d in answers.values()]
            sigs = Counter(signature(v) for v in views)
            top = sigs.most_common(1)[0][0]
            rep = next(v for v in views if signature(v) == top)
            majority[key] = top
            cell = scored[key]
            st = cell["label_status"]
            error = ((st == "stated" and cell["strict_ok"] != "True") or
                     (st == "absent" and cell["outcome"] == "hallucinated") or
                     (st == "unit_error" and cell["outcome"] == "trap_fail"))
            quotes = [v["evidence"] for v in views if v["shape"] is not None and v["evidence"]]
            feats = dict(
                F1_runs_disagree=len(sigs) > 1,
                F2_implausible=implausible(prop, rep),
                F3_unusual_condition=(prop == "melt_flow" and rep["shape"] is not None and rep["temp"] is not None
                                      and polymer[sheet] in NORMAL_TEMP and rep["temp"] != NORMAL_TEMP[polymer[sheet]]),
                F4_evidence_missing=any(squash(q) not in text[sheet] for q in quotes),
                F5_unit_flagged=any(v["unit_ok"] is False for v in views if v["shape"] is not None),
            )
            rows.append(dict(model=m, sheet_id=sheet, property=prop, label_status=st, error=error, **feats))

    for r in rows:
        others = [majority[(m2, r["sheet_id"], r["property"])] for m2 in {k[0] for k in majority}
                  if m2 != r["model"] and (m2, r["sheet_id"], r["property"]) in majority]
        r["F6_models_disagree"] = bool(others) and any(o != majority[(r["model"], r["sheet_id"], r["property"])] for o in others)

    with open(SHEETS / "uncertainty_cells.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    names = [k for k in rows[0] if k.startswith("F")]
    for m in sorted({r["model"] for r in rows}):
        mr = [r for r in rows if r["model"] == m]
        errs = [r for r in mr if r["error"]]
        print("=" * 78 + f"\nMODEL {m}: {len(mr)} cells, {len(errs)} true errors "
              f"(wrong value/condition, hallucination, or confident answer on an impossible unit)\n")
        print(f"   {'feature':24s}{'flagged':>8s}{'errors caught':>15s}{'false alarms':>14s}")
        for n in names + ["ANY feature"]:
            fl = [r for r in mr if (any(r[k] for k in names) if n == "ANY feature" else r[n])]
            hit = sum(r["error"] for r in fl)
            print(f"   {n:24s}{len(fl):8d}{hit:9d} of {len(errs):<3d}{len(fl) - hit:14d}")
        print("\n   Errors NOT caught by any feature:")
        for r in errs:
            if not any(r[k] for k in names):
                print(f"   - {r['sheet_id']:10s} {r['property']:20s} ({r['label_status']})")
        print("\n   False alarms from F2/F3 (a real value flagged, so a person should look):")
        for r in mr:
            if (r["F2_implausible"] or r["F3_unusual_condition"]) and not r["error"]:
                print(f"   - {r['sheet_id']:10s} {r['property']:20s} F2={r['F2_implausible']} F3={r['F3_unusual_condition']}")
    models = sorted({r["model"] for r in rows})
    if len(models) >= 2:
        a, b = models[0], models[1]
        ra = {(r["sheet_id"], r["property"]): r for r in rows if r["model"] == a}
        rb = {(r["sheet_id"], r["property"]): r for r in rows if r["model"] == b}
        keys = sorted(set(ra) & set(rb))
        both_ok = [k for k in keys if not ra[k]["F6_models_disagree"] and not ra[k]["error"] and not rb[k]["error"]]
        both_bad = [k for k in keys if not ra[k]["F6_models_disagree"] and ra[k]["error"] and rb[k]["error"]]
        differ = [k for k in keys if ra[k]["F6_models_disagree"]]
        differ_bad = [k for k in differ if ra[k]["error"] or rb[k]["error"]]
        print("=" * 78 + f"\nCROSS-MODEL ({a} vs {b}), {len(keys)} cells")
        print(f"   models agree, both right : {len(both_ok)}")
        print(f"   models agree, both WRONG : {len(both_bad)}   <- no cross-check can catch these")
        for k in both_bad:
            print(f"      - {k[0]:10s} {k[1]}")
        print(f"   models differ            : {len(differ)}  (at least one wrong in {len(differ_bad)})")
        pairs = [k for k in keys if ra[k]["error"] or rb[k]["error"]]
        print(f"   cells where at least one model is wrong: {len(pairs)}; flagged by 'models differ': {len(differ_bad)}")
    print(f"\nper-cell flags written to {SHEETS / 'uncertainty_cells.csv'}")


if __name__ == "__main__":
    main()
