"""Check the published study results without compiling or writing files."""
import json

from sweep import BUDGETS, HOLD, RESULT, SOURCE, TRAIN, ensure, select


def main():
    data = json.loads(RESULT.read_text())
    train = data["development"]
    ensure(data["kind"] == "synthetic", "Unexpected data source")
    ensure(data["training_pairs"] == TRAIN and data["holdout_pairs_per_mode"] == HOLD,
           "Unexpected sample size")
    ensure(select(train) == data["selected_seconds"] == 10, "Selection changed")
    ensure(set(data["validation"]) == {"closures", "guests", "quiet"}, "Missing holdout mode")
    reference = json.loads((SOURCE / "tests/coupled.json").read_text())
    for key in ("baseline", "variation"):
        expected = reference["scenarios"]["guests_and_closures"][key]
        ensure(all(train[key][k] == expected[k] for k in train[key] if k in expected),
               "Parent control changed")
    ensure(train["variation"]["guest_served"] - train["baseline"]["guest_served"] == -15,
           "Original gap changed")
    for setting, rows in {"development": train, **data["validation"]}.items():
        n = TRAIN if setting == "development" else HOLD
        budgets = BUDGETS if setting == "development" else (10, 0, 5)
        ensure(set(rows) == {"baseline", "variation", *map(str, budgets)}, "Incomplete budget set")
        ensure(rows["variation"] == rows["10"], "Ten-second budget changed outcomes")
        for row in rows.values():
            ensure(row["guest_requests"] == (0 if setting == "quiet" else n * 128),
                   "Incomplete requests")
            for control in ("baseline", "variation"):
                differences = row["vs_" + control]
                ensure(set(differences) == {"trips", "guest_served", "wait_60s"}, "Missing metric")
                for field, diff in differences.items():
                    ensure(row[field] - rows[control][field] == diff["total"], "Paired delta mismatch")
                    ensure(sum(diff[k] for k in ("higher", "equal", "lower")) == n, "Missing schedule")
                    low, high = diff["paired_95_per_schedule"]
                    ensure(low <= diff["mean"] <= high, "Invalid paired interval")
    val = data["validation"]["closures"]
    ensure(val["variation"]["vs_baseline"]["guest_served"]["total"] == -13, "Confirmatory gap changed")
    ensure(val["variation"]["vs_baseline"]["wait_60s"]["total"] == 231, "Delay counts changed")
    ensure(val["0"]["vs_variation"]["guest_served"]["total"] == -115, "Secondary comparison changed")
    print("Passed development controls, fixed selection, confirmation and sensitivity checks.")


if __name__ == "__main__":
    main()
