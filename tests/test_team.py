import argparse
import csv
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "plugins/monkey-paw/skills/monkey-paw/scripts"
    ),
)
import paw
import team


def fake(provider, model, effort, web, prompt):
    instruction, raw = prompt.split("\n", 1)
    data = json.loads(raw)
    q = dict(test="binary test", kind="by", start=1, end=12, why="driver")
    f = dict(date="2024-01-01", url="https://example.org", fact="fact", caveat="limit")
    if "Generate " in instruction:
        n = int(instruction.split("Generate ")[1].split()[0])
        r = dict(questions=[q] * n)
    elif "Verify eight" in instruction:
        r = dict(facts=[f] * 8)
    elif "Investigate this direction" in instruction:
        r = dict(facts=[f], analysis="finding", questions=[q])
    elif "nominate" in instruction:
        r = dict(pivots=["test"])
    elif "mechanism and endpoint" in instruction:
        r = dict(pairs=[dict(cause="a", effect="b", mechanism="c", falsifier="d")])
    elif "Blind review" in instruction:
        r = dict(reviews={k: "reason" for k in data["candidates"]})
    elif "direct influences" in instruction:
        r = dict(
            edges=[]
            if "missing causal" in instruction
            else [["new-0", "new-1", 1, 2, "mechanism"]]
        )
    elif "Audit nesting" in instruction:
        r = dict(findings=[], limits="limits")
    elif "checkpoint states" in instruction:
        r = dict(weights={"yes": 0.5, "no": 0.5}, why="why")
    elif "rate every" in instruction:
        r = dict(ratings=dict.fromkeys(data, "usable"))
    elif "estimate every ID" in instruction:
        r = dict(
            answers={
                k: dict(yes=0.35, base=0.15, first=None, why="why")
                for k in data["tests"]
            }
        )
    elif "EACH checkpoint" in instruction:
        r = dict(given={k: [0.4, 0.2] for k in data["tests"]})
    elif "each signal" in instruction:
        r = dict(signals={"new-0": {"new-1": dict(ratio=2, why="why")}})
    elif "judge each" in instruction:
        r = dict(votes=dict.fromkeys(data["pairs"], "+"))
    elif "challenge completeness" in instruction:
        r = dict(gaps=["gap"], assessment="test")
    else:
        raise AssertionError(instruction)
    return dict(models=[model], reportedEffort=effort, reply=r)


class Panel(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        wd = os.getcwd()
        os.chdir(temp.name)
        self.addCleanup(os.chdir, wd)
        self.args = dict(
            event="premise",
            as_of=date(2024, 1, 1),
            start=date(2024, 1, 2),
            end=None,
            months=1,
            focus=["secret focus"],
            alternative="secret contrast",
            provider="codex",
            model="host",
            effort="high",
            collaborator=None,
            collaborator_model=None,
        )

    def create(self):
        output = io.StringIO()
        with redirect_stdout(output):
            paw.new(argparse.Namespace(**self.args))
        return Path(output.getvalue().strip())

    def test_default(self):
        p = self.create()
        s = paw.read(p / "study.json")
        self.assertEqual(s["team"], [["codex", "host"]] * 2)
        self.args.update(provider="claude", model="m", effort="medium")
        s = paw.read(self.create() / "study.json")
        self.assertEqual(s["team"], [["claude", "m"]] * 2)
        self.assertEqual(s["effort"], "medium")
        self.args.update(collaborator="codex", collaborator_model="c")
        self.assertEqual(
            paw.read(self.create() / "study.json")["team"],
            [["claude", "m"], ["codex", "c"]],
        )

    @patch("team.shutil.which", return_value=True)
    @patch("workers.invoke", side_effect=fake)
    def test_full(self, invoke, _):
        p = self.create()
        t = team.Team(p, True)
        t.run("discover")
        self.assertEqual(len(t.inventory), 78)
        for name in ("open", "audit", "free", "soft", "surprise", "pivots"):
            for seat in team.SEATS:
                spec = paw.read(p / "calls" / f"{name}-{seat}.json")["spec"]
                self.assertNotIn("secret", spec["prompt"])
                self.assertEqual((spec["provider"], spec["effort"]), ("codex", "high"))
        paw.write(p / "plan.json", dict(day=2, states=["yes", "no"]))
        t.run("branches")
        q = dict(test="signal", kind="at", start=1, end=1, why="why")
        paw.write(
            p / "contract.json",
            dict(
                screen=dict.fromkeys(t.pairs, "rationale"),
                added=[q, dict(q, test="target", start=20, end=20)],
                signals=["new-0"],
                targets=["new-1"],
            ),
        )
        paw.write(
            p / "rules.json", dict(requires=[], excludes=[], same=[], earliest={})
        )
        t.run("review")
        count = invoke.call_count
        ledger = paw.read(p / "draft.json")
        ledger.update(
            passes=dict.fromkeys(ledger["passes"], "summary"), limitations="limitations"
        )
        for row in ledger["outcomes"]:
            row["sources"] = ["f0"]
        (p / "ledger.json").write_text(json.dumps(ledger))
        (p / "report.md").write_text("test")
        paw.write(
            p / "resolution.json",
            dict(
                a=["addressed"],
                b=["addressed"],
                recursion="a",
                signals="b",
                disagreements="c",
                open_gain="d",
                focused_gain="e",
                limitations="f",
            ),
        )
        paw.check(p)
        self.assertEqual(invoke.call_count, count)
        with (p / "probabilities.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 80)
        self.assertEqual(
            float(next(r for r in rows if r["test"] == "target")["gap_pp"]), -5
        )
        self.assertGreater(paw.read(p / "audit.json")["edges"][0]["uses"], 0)
        (p / "calls/open-b.json").write_bytes((p / "calls/open-a.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "Invalid record"):
            paw.check(p)

    @patch("team.shutil.which", return_value=None)
    @patch("workers.invoke")
    def test_no_silent_fallback(self, invoke, _):
        with self.assertRaisesRegex(ValueError, "Need codex"):
            team.Team(self.create(), True)
        invoke.assert_not_called()

    @patch("team.shutil.which", return_value=True)
    @patch("workers.subprocess.run")
    def test_isolated_worker_processes(self, runner, _):
        from subprocess import CompletedProcess
        import workers

        seen = []

        def launch(argv, cwd, **opts):
            self.assertEqual(list(Path(cwd).iterdir()), [])
            self.assertEqual(opts["input"], "packet")
            seen.append(cwd)
            self.assertEqual(argv[argv.index("--model") + 1], "host")
            self.assertEqual(argv[argv.index("--effort") + 1], "high")
            if argv[0] == "codex":
                self.assertIn("--ephemeral", argv)
                self.assertIn("--no-read-memories", argv)
                self.assertIn("--ignore-user-config", argv)
                self.assertEqual(argv[argv.index("--sandbox") + 1], "read-only")
                self.assertEqual(argv[argv.index("--web-search") + 1], "disabled")
                Path(argv[argv.index("-o") + 1]).write_text('{"value":1}')
                return CompletedProcess(
                    argv, 0, "", "model: host\nreasoning effort: high\n"
                )
            self.assertIn("--no-session-persistence", argv)
            self.assertEqual(argv[argv.index("--tools") + 1], "")
            return CompletedProcess(
                argv,
                0,
                json.dumps(dict(result='{"value":1}', modelUsage={"host": {}})),
                "",
            )

        runner.side_effect = launch
        for provider in ["codex", "codex", "claude"]:
            answer = workers.invoke(provider, "host", "high", False, "packet")
            self.assertEqual(answer["reply"], {"value": 1})
        self.assertEqual(len(set(seen)), 3)
        self.assertFalse(any(Path(p).exists() for p in seen))

    def test_temporal_order(self):
        import worlds

        q = {"start": 1, "kind": "by", "end": 10, "ends": [10], "mass": [0.5], "p": 0.5}
        edge = dict(source="a", target="b", lag=1, factor=2)
        source = dict(q, ends=[3], end=3)
        _, stats, _ = worlds.simulate(
            {"a": source, "b": q}, [edge], "strict", {}, n=100
        )
        self.assertEqual(stats[0]["uses"], 0)
        _, stats, _ = worlds.simulate(
            {"a": source, "b": dict(q, ends=[3, 10], mass=[0, 0.5])},
            [edge],
            "strict",
            {},
            n=100,
        )
        self.assertEqual(stats[0]["uses"], 50)
        self.assertEqual(stats[0]["premature"], 0)

    def test_signal_pooling(self):
        panels = [{"s": {"t": {"ratio": r}}} for r in (2, 0.5)]
        r = team.reconcile_signals({"s": [0.1, 0.4], "t": [0.2, 0.6]}, panels)["s"]["t"]
        self.assertAlmostEqual(r["prior"], 0.4)
        self.assertAlmostEqual(
            r["chance"] * r["yes"] + (1 - r["chance"]) * r["no"], r["prior"]
        )

    def test_nested_projection(self):
        import worlds

        raw = {
            "a": dict(p=0.5, mass=[0.5], end=10, ends=[10]),
            "b": dict(p=0.3, mass=[0.3], end=10, ends=[10]),
        }
        reviewed, edits = worlds.project(
            raw, dict(same=[], requires=[["a", "b"]], earliest={})
        )
        self.assertEqual(raw["a"]["p"], 0.5)
        self.assertEqual([v["p"] for v in reviewed.values()], [0.4, 0.4])
        self.assertEqual(len(edits), 2)
