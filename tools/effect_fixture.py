"""Extract only paired percentage estimates and list counts from the private snapshots."""

import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
archive = root / "local/legacy/outputs"


def extract():
    def read(name):
        return json.loads((archive / name).read_text())

    base = read("2026-12-28/current/prices.json")
    matched = read("2026-12-28-cuba-xhigh/matched/current/prices.json")
    assert base.keys() == matched.keys()
    assert read("2026-12-28/current/questions.json") == read(
        "2026-12-28-cuba-xhigh/matched/current/questions.json"
    )

    def seats(row):
        return [[r["yes"], r["base"]] for r in row["providers"]]

    result = {"cuba": [[seats(base[k]), seats(matched[k])] for k in base]}
    for name in ["us", "tw"]:
        case = read("monkey-paw-v0.11/cases/" + name + ".json")
        results = []
        for row in case["discovery"]["items"].values():
            hits = [int(all(v)) for v in row["votes"]]
            assert len(hits) == 88
            results.append([sum(hits[:n]) for n in [2, 12, 36, 52]] + [sum(hits[-36:])])
        result[name] = results
    return result


if __name__ == "__main__":
    (root / "benchmarks/effect-inputs.json").write_text(
        json.dumps(extract(), separators=(",", ":")) + "\n"
    )
