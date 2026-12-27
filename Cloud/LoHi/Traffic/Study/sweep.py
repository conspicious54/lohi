"""Compare Umatilla occupancy limits with matched, synthetic reservation schedules."""
import argparse
import collections
import csv
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
RESULT = HERE / "results.json"
BASE, FULL = -100, 100  # Control policy codes, outside the budget grid.
BUDGETS = (-5, 0, 5, 10, 15, 20, 25, 30)
TRAIN = 24 * 128
HOLD = 24 * 512
METRICS = ("trips", "guest_served", "guest_requests", "windows", "repeats",
           "retries", "wait_60s", "last_fallback", "total_wait_s", "worst_s")


def ensure(condition, reason):
    if not condition:
        raise ValueError(reason)


def build(temp):
    # Instrument a disposable translation unit. Keep the fixture's assertions.
    text = (SOURCE / "tests/coupled.cpp").read_text()
    changes = [
        ("bool Varied) {", "int Budget) {"),
        ("int Goal=Varied?", (HERE / "gate.inc").read_text() + "\nint Goal=Varied?"),
        ("int main() {", "#include <cstdlib>\nint main(int argc,char** argv) {\n  assert(argc>=5);"),
        ("for(Mode M:{Quiet,Visitors,Closures}) for(unsigned Seed=0;Seed<24*128;++Seed) {",
         "Mode M=Mode(std::atoi(argv[1])); "
         "for(unsigned Seed=std::atoi(argv[2]);Seed<unsigned(std::atoi(argv[3]));++Seed){"),
        ("for(bool Varied:{false,true}) {",
         "for(int k=4;k<argc;++k) { const int Varied=std::atoi(argv[k]);"),
    ]
    for old, new in changes:
        ensure(text.count(old) == 1, f"Review changed fixture around {old!r}")
        text = text.replace(old, new)
    for dst, src in [("UmatillaVariation.h", "UmatillaVariation.h"),
                     ("UmatillaStops.h", "evidence/UmatillaStops.h.txt")]:
        (temp / dst).write_bytes((SOURCE / src).read_bytes())
    # Like the parent comparison, draw keys directly from the post-mix domain.
    (temp / "VisitPlan.h").write_text("namespace LoHiVisit { inline unsigned Mix(unsigned x){return x;} }\n")
    (temp / "study.cpp").write_text(text)
    exe = temp / "study"
    subprocess.run(
        [os.environ.get("CXX", "c++"), "-std=c++17", "-O2", "-Wall", "-Wextra",
         "-Werror", "-pedantic", str(temp / "study.cpp"), "-o", str(exe)],
        check=True, env=dict(os.environ, TMPDIR=str(temp)),
    )
    return exe


def delta(block, reference, metric):
    """Use whole schedules as the units of replication for paired differences."""
    d = [row[metric] - ref[metric] for row, ref in zip(block, reference, strict=True)]
    avg = statistics.mean(d)
    margin = 1.96 * statistics.stdev(d) / math.sqrt(len(d))
    return dict(total=sum(d), mean=round(avg, 6),
                paired_95_per_schedule=[round(avg - margin, 6), round(avg + margin, 6)],
                higher=sum(v > 0 for v in d), equal=d.count(0), lower=sum(v < 0 for v in d))


def compare(exe, mode, start, size, budgets):
    plans = (BASE, FULL, *budgets)
    groups = collections.defaultdict(list)
    args = [str(exe), *map(str, (mode, start, start + size, *plans))]
    with subprocess.Popen(args, stdout=subprocess.PIPE, text=True) as process:
        for row in csv.DictReader(process.stdout):
            rows = groups[int(row["policy"])]
            ensure(int(row["seed"]) == start + len(rows), "Seed mismatch")
            ensure(int(row["scenario"]) == mode, "Mode mismatch")
            ensure(int(row["guest_requests"]) == (128 if mode else 0), "Unexpected visitor count")
            rows.append({m: int(row[m]) for m in METRICS})
        ensure(process.wait() == 0, "Simulation failed")
    ensure(set(groups) == set(plans) and all(len(g) == size for g in groups.values()),
           "Missing comparisons")
    rates = {k: sum(r["repeats"] for r in rows) / sum(r["windows"] for r in rows)
             for k, rows in groups.items()}
    data = {}
    for budget, rows in groups.items():
        name = {BASE: "baseline", FULL: "variation"}.get(budget, str(budget))
        total = {k: sum(r[k] for r in rows) for k in METRICS}
        total["worst_s"] = max(r["worst_s"] for r in rows)
        if mode == 2 and start == 0 and budget in (BASE, FULL):
            original = json.loads((SOURCE / "tests/coupled.json").read_text())
            expected = original["scenarios"]["guests_and_closures"][name]
            ensure(all(expected[k] == v for k, v in total.items()), "Original closure observations changed")
        total["repeat_per_1000"] = round(1000 * rates[budget], 4)
        for metric in ("wait_60s", "retries", "last_fallback"):
            total[metric + "_per_1000"] = round(total[metric] * 1000 / total["trips"], 4)
        retained = (rates[BASE] - rates[budget]) / (rates[BASE] - rates[FULL])
        total["retained_reduction_pct"] = round(100 * retained, 2)
        for key, ref in [("vs_baseline", BASE), ("vs_variation", FULL)]:
            total[key] = {m: delta(rows, groups[ref], m) for m in ("guest_served", "wait_60s", "trips")}
        data[name] = total
        columns = ["trips", "guest_served", "repeat_per_1000", "retained_reduction_pct", "wait_60s", "worst_s"]
        print(name, *(total[m] for m in columns),
              total["vs_variation"]["guest_served"]["paired_95_per_schedule"], flush=True)
    return data


def select(table):
    """Apply the primary screen using only development schedules."""
    baseline = table["baseline"]
    eligible = [i for i in BUDGETS
                if table[str(i)]["retained_reduction_pct"] >= 85
                and table[str(i)]["trips"] >= baseline["trips"]
                and table[str(i)]["wait_60s"] <= baseline["wait_60s"]
                and table[str(i)]["worst_s"] <= baseline["worst_s"]]
    return max(eligible, default=None,
               key=lambda i: (table[str(i)]["guest_served"], table[str(i)]["retained_reduction_pct"], -i))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh results.json")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as directory:
        exe = build(Path(directory))
        print("policy trips guests repeats/1000 retained% long-waits peak 95%-vs-variation")
        sweep = compare(exe, 2, 0, TRAIN, BUDGETS)
        winner = select(sweep)
        print("selected seconds:", winner, flush=True)
        # Freeze the selection before the holdout. Additional 0 and 5 s probes
        # are exploratory and never influence the primary selection.
        candidates = tuple(dict.fromkeys((() if winner is None else (winner,)) + (0, 5)))
        validation = {}
        for i, name in [(2, "closures"), (1, "guests"), (0, "quiet")]:
            print("holdout", name, flush=True)
            validation[name] = compare(exe, i, TRAIN, HOLD, candidates)
    output = dict(kind="synthetic", training_pairs=TRAIN, holdout_pairs_per_mode=HOLD,
                  selected_seconds=winner, development=sweep, validation=validation)
    if args.write:
        RESULT.write_text(json.dumps(output, indent=2) + "\n")
    else:
        ensure(output == json.loads(RESULT.read_text()), "Study differs from the reference")
        print("Matched all development and confirmation aggregates.")


if __name__ == "__main__":
    main()
