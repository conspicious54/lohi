"""Build deterministic paired Umatilla tests and compare only aggregate metrics."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import csv
import io
import json
import os
import subprocess

ROOT = Path(__file__).resolve().parent
RESULT = ROOT / "tests/coupled.json"
SCENARIOS = ["walkers", "guests", "guests_and_closures"]
POLICIES = ["baseline", "variation"]
PAIRS = 24 * 128


def require(condition, message):
    if not condition:
        raise ValueError(message)


def simulate():
    with TemporaryDirectory(dir=ROOT) as temp:
        work = Path(temp)
        for name, source in [("UmatillaStops.h","evidence/UmatillaStops.h.txt"),
                             ("UmatillaVariation.h","UmatillaVariation.h")]:
            (work/name).write_bytes((ROOT/source).read_bytes())
        (work/"VisitPlan.h").write_text("namespace LoHiVisit { inline unsigned Mix(unsigned x){return x;} }\n")
        exe = work/"paired"
        subprocess.run([os.environ.get("CXX","c++"), "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-pedantic", "-I", str(work), str(ROOT/"tests/coupled.cpp"), "-o", str(exe)], check=True, env=dict(os.environ, TMPDIR=str(work)))
        output = subprocess.check_output([str(exe)], text=True)
        return [{key:int(value) for key,value in row.items()} for row in csv.DictReader(io.StringIO(output))]


def aggregate(rows):
    require(len(rows)==PAIRS*len(SCENARIOS)*2, "Incomplete comparison")
    out = {"kind":"synthetic", "request_window_s":1800, "max_drain_s":600,
           "pairs_per_scenario":PAIRS, "scenarios":{}}
    for i,name in enumerate(SCENARIOS):
        case = out["scenarios"][name] = {}
        pair = []
        for p,label in enumerate(POLICIES):
            block = [r for r in rows if r["scenario"]==i and r["policy"]==p]
            require([r["seed"] for r in block]==list(range(PAIRS)), "Seed list changed")
            for r in block:
                require(r["guest_requests"]==r["guest_occupied"]+r["guest_closed"]+r["guest_served"], "Guest accounting")
                require(0<=r["wait_60s"]<=r["delayed"]<=r["retries"], "Wait accounting")
                require(0<=r["repeats"]<=r["windows"]<r["trips"], "Window accounting")
                require(r["ties"]>=1, "Missing concurrent decision")
            pair.append(block)
            summary = {k:sum(r[k] for r in block) for k in block[0] if k not in ("scenario","seed","policy","worst_s")
                       and not k.startswith("peak_")}
            summary["worst_s"] = max(r["worst_s"] for r in block)
            worst=next(r for r in block if r["worst_s"]==summary["worst_s"])
            summary["first_longest_wait"] = None
            if worst["worst_s"]:
                summary["first_longest_wait"] = {
                    "seed":worst["seed"], "starting_hour":worst["seed"]%24,
                    "request_second":worst["peak_start_s"],
                    "reserved_second":worst["peak_start_s"]+worst["worst_s"],
                    "side":"east" if worst["peak_east"] else "west",
                    "retry_side_closed":worst["peak_closed"], "retry_no_free_stop":worst["peak_full"]}
            for metric, denominator in [("repeats","windows"), ("last_fallback","trips"), ("retries","trips"),
                                        ("wait_60s","trips"), ("guest_served","guest_requests")]:
                den=summary[denominator]
                summary[metric+"_per_1000_"+denominator] = round(1000*summary[metric]/den,3) if den else None
            require((summary["guest_denials"]>0)==(i>=1), "Guest pressure mismatch")
            require((summary["closure_denials"]>0)==(i==2), "Closure pressure mismatch")
            case[label] = summary
        require(all(a["guest_requests"]==b["guest_requests"] for a,b in zip(*pair)), "Demand mismatch")
        case["variation_vs_baseline"] = {}
        for key in ("trips","repeats","last_fallback","retries","wait_60s","worst_s","guest_served"):
            differences = [b[key]-a[key] for a,b in zip(*pair)]
            case["variation_vs_baseline"][key] = dict(lower=sum(n<0 for n in differences),
                same=differences.count(0),higher=sum(n>0 for n in differences))
    return out


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true",help="Refresh tests/coupled.json")
    args=cli.parse_args()
    actual=aggregate(simulate())
    for name,group in actual["scenarios"].items():
        for p in POLICIES:
            r=group[p]
            print(name,p,*(f"{k}={r[k]}" for k in ["trips","repeats","repeats_per_1000_windows","last_fallback",
                  "retries","wait_60s","worst_s","guest_served","guest_requests","total_wait_s"]))
        print(group["variation_vs_baseline"])
    if args.write:
        RESULT.write_text(json.dumps(actual,indent=2,sort_keys=True)+"\n")
    else:
        require(actual==json.loads(RESULT.read_text()), "Results differ from checked reference")
        print("Matched every aggregate and paired count.")

if __name__=="__main__":
    main()
