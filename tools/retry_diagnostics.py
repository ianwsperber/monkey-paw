"""Retry a stopped run, making the existing validation feedback more specific.

Run this only on an isolated copy. It never edits records or relaxes a check.
An unmodified engine of the originating version must still verify the output.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def diagnostic(root, key, data):
    if not (
        key.endswith(("-rules-a", "-gaps-a", "-gaps-b"))
        or key.startswith("code-recall-")
    ):
        return ""
    failed = list((root / "invalid").glob(key + "-*.json"))
    if not failed:
        return ""
    log = []
    decisions = []
    for path in sorted(failed, key=lambda p: int(p.stem.rsplit("-", 1)[-1])):
        packet = json.loads(path.read_text())
        if json.loads(packet["request"]["prompt"].splitlines()[-1]) == data:
            log.append(packet["error"])
            response = packet.get("response") or {}
            result = response.get("reply")
            if isinstance(result, dict) and isinstance(result.get("decisions"), dict):
                decisions.append(result["decisions"])
    if not log:
        return ""
    msg = log[-1]
    if key.startswith("code-recall-") and "Unknown idea or list" in log:
        return (
            "Citation format error. For EACH test use only list keys with actual hits in this packet and their 1-based integer idea number, from 1 through "
            + str(len(next(iter(data["lists"].values()))))
            + ". Always OMIT a nonmatching list key. Never use null, 0, negative numbers, strings or placeholder values. For no matches return {} for that test."
        )
    if key.endswith("-rules-a") and any(
        any(
            cue in error
            for cue in (
                "finer grid",
                "quota",
                "Incompatible",
                "Unaligned",
                "violation",
                "Cycle",
                "isolated",
                "Invalid CDF",
            )
        )
        for error in log
    ):
        clocks = data["clocks"]
        ids = [
            i
            for i, (tag, (a, b)) in data["proposals"].items()
            if tag == "requires" and clocks[a][1][0] < clocks[b][1][0]
        ]
        spec = json.loads((root / "study.json").read_text())
        seed = spec.get("seed", spec["id"])
        prices = json.loads((root / "initial-prices.json").read_text())
        if key.startswith("extended-"):
            prices.update(json.loads((root / "extension-prices.json").read_text()))
        aliases = {
            k: f"x{i}"
            for i, k in enumerate(
                sorted(
                    prices,
                    key=lambda v: hashlib.sha256(
                        (seed + "links" + v).encode()
                    ).hexdigest(),
                )
            )
        }
        failed_ids = sorted(
            {
                aliases[k]
                for k in prices
                if any(e.startswith("Invalid quota " + k + "(") for e in log)
            }
        )
        # A rule can fail only in combination with accepted earliest dates.
        # Identify the proposed pairs whose projected prerequisite would be too early.
        quotes = {aliases[k]: v for k, v in prices.items()}
        for votes in [None, *decisions]:
            earliest = {}
            for i, (tag, (a, d)) in data["proposals"].items():
                if tag == "earliest" and (
                    votes is None or votes.get(i, {}).get("keep")
                ):
                    earliest[a] = max(earliest.get(a, 1), d)
            for i, (tag, (a, b)) in data["proposals"].items():
                if tag != "requires" or i in ids:
                    continue
                quote = quotes[a]
                positive = next(
                    (day for day, w in zip(quote["ends"], quote["mass"]) if w > 0), None
                )
                if positive is None:
                    continue
                day = next(
                    (
                        t
                        for t in quote["ends"]
                        if t >= max(positive, earliest.get(a, 1))
                    ),
                    None,
                )
                if day and not any(
                    earliest.get(b, 1) <= t <= day for t in quotes[b]["ends"]
                ):
                    ids.append(i)
        msg = (
            "Failed quotas "
            + ",".join(failed_ids)
            + ". Requires A before feasible B grid under proposed earliest dates: "
            + ",".join(ids)
            + ". One-pass projection can break chains. Feasible pattern: many leaves to one sink, no leaf also a sink, one prerequisite per leaf, disjoint same/excludes pairs outside those stars, isolated totals. Assess each for joint feasibility."
        )
    if "Target the isolated IDs" in msg:
        linked = set(data["tests"]) - set(data["unlinked"])
        msg = (
            "Invalid if BOTH endpoint numbers already linked. Linked x numbers: "
            + ",".join(str(i) for i in sorted(int(k[1:]) for k in linked))
        )
    return msg[:400]


def resume(engine, root):
    # Only the initialization and reuse of the existing feedback field differ.
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "engine"
        shutil.copytree(engine, dest, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(__file__, dest / "retry_diagnostics.py")
        team = dest / "team.py"
        source = team.read_text()
        old = '            feedback = ""'
        update = 'feedback = (type(exc).__name__ + ": " + str(exc))[:400]'
        if source.count(old) != 1 or source.count(update) != 1:
            raise ValueError("Unknown engine. Check the originating version.")
        source = source.replace(
            old,
            "            from retry_diagnostics import diagnostic\n            feedback = diagnostic(self.root, key, data)",
        )
        team.write_text(
            source.replace(
                update,
                "feedback = diagnostic(self.root, key, data) or ("
                + update.split(" = ", 1)[1]
                + ")",
            )
        )
        subprocess.run(
            [sys.executable, "-B", str(dest / "paw.py"), "resume", str(root), "--live"],
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path)
    parser.add_argument("copy", type=Path)
    args = parser.parse_args()
    resume(args.engine, args.copy)
