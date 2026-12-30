"""Flag literal cumulative questions whose direct forecasts decline with time."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path


def audit(rows):
    groups = defaultdict(list)
    for row in rows:
        if row["kind"] == "by":
            groups[
                (int(row["start"]), " ".join(row["question"].split()).rstrip(" ?."))
            ].append(row)
    repeated = 0
    conflicts = []
    tested = set()
    flagged = set()
    for members in groups.values():
        if len({v["end"] for v in members}) < 2:
            continue
        repeated += 1
        tested.update(v["id"] for v in members)
        for early in members:
            for late in members:
                if int(early["end"]) >= int(late["end"]):
                    continue
                changes = [
                    round(float(late[key]) - float(early[key]), 8)
                    for key in ["scenario_pct", "comparison_pct"]
                ]
                if min(changes) < 0:
                    flagged.update([early["id"], late["id"]])
                    conflicts.append(
                        dict(
                            early=early["id"],
                            late=late["id"],
                            scenario_pp=changes[0],
                            alternative_pp=changes[1],
                        )
                    )
    return dict(
        repeated_series=repeated,
        tested=sorted(tested),
        flagged=sorted(flagged),
        declines=conflicts,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", type=Path)
    args = p.parse_args()
    with (args.study / "forecasts.csv").open(newline="") as f:
        print(json.dumps(audit(csv.DictReader(f)), indent=2))


if __name__ == "__main__":
    main()
