"""Task 15c: declared-vs-extracted gap, with and without uncertainty flags.   (SEMI-SYNTHETIC experiment)

The 'declared' values are INVENTED here from the hand labels (seed 42): half consistent with the datasheet,
half clearly in conflict (1.5x-3x outside the bound). Truth is therefore known by construction. The datasheet
side is real; the seller side is simulated. Say so in the paper.

For each model:
  naive          decide consistent/conflict from the extracted value, trusting every extraction
  uncertainty    same, but cells carrying ANY uncertainty flag (F1..F6) go to a person instead of being decided
Run after uncertainty_features.py:   python pipeline/genai/declared_gap.py
"""
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_extractions import PROPS, SHEETS, answer_view, label_view, signature   # noqa: E402

TOL = 0.05          # a declared value within 5% of the bound still counts as consistent
random.seed(42)


def consistent(d, shape):
    kind, ns = shape
    if kind == "max":
        return d <= ns[0] * (1 + TOL)
    if kind == "min":
        return d >= ns[0] * (1 - TOL)
    lo, hi = ns[0], ns[-1]
    return lo * (1 - TOL) <= d <= hi * (1 + TOL)


def invent(shape, conflict):
    kind, ns = shape
    f = random.uniform(1.5, 3.0)
    if kind == "max":
        v = ns[0]
        return v * f if conflict else v * random.uniform(0.3, 1.0)
    if kind == "min":
        v = ns[0]
        return v / f if conflict else v * random.uniform(1.0, 1.7)
    lo, hi = ns[0], ns[-1]
    if conflict:
        return hi * f if random.random() < 0.5 else lo / f
    return random.uniform(lo, hi) if hi > lo else lo * random.uniform(0.99, 1.01)


def main():
    with open(SHEETS / "label_sheets.csv", encoding="utf-8") as f:
        polymer = {r["sheet_id"]: r["polymer"] for r in csv.DictReader(f)}
    labels = {}
    with open(SHEETS / "labels.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            labels[(r["sheet_id"], r["property"])] = label_view(r)

    declared = []                                   # one invented declaration per stated cell
    for (sheet, prop), lab in sorted(labels.items()):
        if lab["status"] != "stated" or prop == "pvc" or prop not in PROPS[polymer[sheet]]:
            continue
        conflict = random.random() < 0.5
        declared.append(dict(sheet_id=sheet, property=prop, declared=round(invent(lab["shape"], conflict), 5),
                             truth_conflict=conflict))
    with open(SHEETS / "declared_listings.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, declared[0].keys())
        w.writeheader()
        w.writerows(declared)
    # self-check: the invented truth must agree with the rule applied to the labels
    bad = [d for d in declared if (not consistent(d["declared"], labels[(d["sheet_id"], d["property"])]["shape"])) != d["truth_conflict"]]
    print(f"{len(declared)} invented declarations ({sum(d['truth_conflict'] for d in declared)} conflicts); "
          f"{len(bad)} inconsistent with the rule (should be 0)\n")

    flags = {}
    with open(SHEETS / "uncertainty_cells.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            flags[(r["model"], r["sheet_id"], r["property"])] = any(v == "True" for k, v in r.items() if k.startswith("F"))

    runs = defaultdict(dict)
    with open(SHEETS / "extractions.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if not r.get("mock") and r.get("parsed"):
                runs[(r["model"], r["sheet_id"])][r["run"]] = r["parsed"]

    for m in sorted({k[0] for k in runs}):
        naive, aware = Counter(), Counter()
        routed = 0
        wrong_cells = []
        for d in declared:
            key = (m, d["sheet_id"], d["property"])
            if key not in flags or (m, d["sheet_id"]) not in runs:
                continue
            views = [answer_view(a, d["property"]) for a in runs[(m, d["sheet_id"])].values()]
            top = Counter(signature(v) for v in views).most_common(1)[0][0]
            rep = next(v for v in views if signature(v) == top)
            if rep["shape"] is None:
                call = "abstain"
            else:
                call = "conflict" if not consistent(d["declared"], rep["shape"]) else "consistent"
            truth = "conflict" if d["truth_conflict"] else "consistent"
            naive[(call == truth) if call != "abstain" else "abstain"] += 1
            if flags[key] or call == "abstain":
                routed += 1
            else:
                aware[call == truth] += 1
            if call != truth:
                wrong_cells.append((d["sheet_id"], d["property"], truth, call, flags[key]))
        n = sum(naive.values())
        print("=" * 78 + f"\nMODEL {m}: {n} declared-vs-datasheet decisions")
        print(f"   naive (trust every extraction):   {naive[True]} right, {naive[False]} WRONG, {naive['abstain']} abstained")
        print(f"   with uncertainty flags:           {aware[True]} right, {aware[False]} WRONG decided automatically; {routed} sent to a person ({routed / n:.0%})")
        print("   wrong naive calls (truth -> call) and whether a flag was raised:")
        for s, p, t, c, fl in wrong_cells:
            print(f"      - {s:10s} {p:20s} {t:10s} -> {c:10s} flagged={fl}")


if __name__ == "__main__":
    main()
