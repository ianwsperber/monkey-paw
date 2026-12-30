import argparse
import contextlib
import io
import json
import os
import sys
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "plugins/monkey-paw/skills/monkey-paw/engine"
    ),
)
import core
import forecast
import paw
import review


def q(i, day=120):
    return dict(
        test=f"Public filing exceeds threshold {i}",
        kind="by",
        start=1,
        end=day,
        why="Next public measurement date",
    )


def fixture(provider, model, effort, web, prompt):
    task, raw = prompt.rsplit("\n", 1)
    data = json.loads(raw)
    f = dict(
        date="2026-01-01",
        url="https://example.org",
        fact="Initial reference observation",
        caveat="Illustrative example only",
    )
    if "Unaided recall." in task:
        r = dict(ideas=[f"Unprompted idea number {i}" for i in range(24)])
    elif "Give your unaided" in task:
        r = dict(prior=dict.fromkeys(data, 0.15))
    elif "Match each anonymous" in task:
        r = dict(hits={k: {next(iter(data["lists"])): 1} for k in data["tests"]})
    elif "Identify comparable quantities" in task:
        key = next(iter(data["tests"]))
        r = dict(
            measures=[
                dict(id=key, unit="ships", quantity="Number of ships transiting")
            ],
            focus={
                k: dict(
                    mode="quantity", tests=[key], reason="Annual movement is measured"
                )
                for k in data["focus"]
            },
        )
    elif "Estimate levels" in task:
        r = dict(
            levels={
                k: dict(
                    scenario=[22, 10, 20, 33],
                    alternative=[12, 5, 11, 18],
                    why="Monthly traffic estimates",
                    sources=["f0"],
                )
                for k in data["measures"]
            }
        )
    elif "Generate exactly" in task:
        n = int(task.split("Generate exactly ")[1].split()[0])
        offset = 100 if data is None else len(data) * 100
        r = dict(questions=[q(offset + i) for i in range(n)])
    elif "Verify eight" in task:
        r = dict(
            facts=[
                dict(f, url=f["url"] + "/" + str(i), fact=f["fact"] + str(i))
                for i in range(8)
            ]
        )
    elif "Research this direction" in task:
        r = dict(questions=[q("focus")], facts=[f], analysis="A four month delay")
    elif "nominate" in task:
        r = dict(
            pivots=[
                dict(
                    test="A binding decision",
                    yes="Firms change contracts",
                    no="Prices rise quickly",
                    falsifier="No new contracts",
                )
            ]
        )
    elif "unexpected consequential" in task:
        r = dict(
            pairs=[
                dict(
                    cause="An early contraction",
                    effect="Spending increases later",
                    mechanism="Public funding responds",
                    falsifier="No change observed",
                )
            ]
        )
    elif "Check the premise" in task:
        r = dict(
            brief="Reviewed initial facts",
            review={
                i: dict(status="retain", reason="Matched dated release") for i in data
            },
        )
    elif "Design the independent" in task:
        r = dict(
            states=[
                "Permanent closure",
                "Partial closure only",
                "Negotiations only",
                "No closure or talks",
            ],
            broad="Any closure occurs",
            resolution="Use signed public notice",
            targets=[q("endpoint-" + str(i), 365) for i in range(10)],
            signals=[q("signal-" + str(i), i + 1) for i in range(5)],
            nominations={
                k: dict(maps_to="broad", reason="Same qualifying event")
                for k in data["nominations"]
            },
        )
    elif "Blindly evaluate" in task:
        r = dict(
            review={
                k: dict(votes="111111", why="Meaningful unmeasured test")
                for k in data["pairs"]
            }
        )
    elif "For each proposal" in task:
        r = dict(
            decisions={
                k: dict(action="add", tests=[q(k)], why="Add missing measurement")
                for k in data["proposals"]
            }
        )
    elif "Forecast a four-state" in task:
        r = dict(
            days={str(d): [0.1, 0.2, 0.3, 0.4] for d in data["days"]},
            base_days={str(d): [0.05, 0.15, 0.3, 0.5] for d in data["days"]},
            given={k: [0.7, 0.5, 0.2, 0.1] for k in data["targets"]},
            why="Materially different response rates",
        )
    elif "Estimate every exact" in task:
        r = dict(
            answers={
                k: dict(
                    yes=0.3,
                    base=0.2,
                    first=[0] * (len(q["ends"]) - 1) + [1] if q["ends"] else None,
                    base_first={"1": 1} if q["ends"] else None,
                    comparison="comparable",
                    sources=["f0"],
                    why="Observed baseline rate",
                )
                for k, q in data["tests"].items()
            }
        )
    elif "Evaluate each signal" in task:
        r = dict(
            signals={
                i: {
                    j: dict(ratio=2, why="Shared demand pressure")
                    for j in data["targets"]
                }
                for i in data["signals"]
            }
        )
    elif "Evaluate each binary" in task:
        r = dict(scores=dict.fromkeys(data, "2211"), groups=[], bad={})
    elif "Give probability fractions" in task:
        r = dict(given={k: [0.7, 0.5, 0.2, 0.1] for k in data["tests"]})
    elif "Find strong direct" in task:
        r = dict(edges=[])
    elif "Judge each pair" in task:
        r = dict(votes={})
    elif "Identify strict" in task:
        r = dict(requires=[], same=[], excludes=[], earliest={}, totals={})
    elif "Challenge completeness" in task:
        r = dict(
            open="A missing question",
            focused="Checked requested focus",
            recursion="Later change expected",
            disagreement="Similar prices recorded",
            limits="Measurement remains uncertain",
            gaps=[q("additional")],
        )
    elif "Write a substantive" in task:
        r = dict(
            sections={
                k: dict(
                    sources=["f0"],
                    tests=[next(iter(data["tests"]))],
                    text=k
                    + " Looking across the two cases, initial commitments could raise production above the previously expected threshold later in the year.",
                )
                for k in data["sections"]
            }
        )
    else:
        raise AssertionError(task)
    return dict(
        models=[model],
        seconds=1,
        reportedEffort=effort,
        searches=1 if web else None,
        reply=r,
    )


def args():
    return argparse.Namespace(
        event="A shipping channel closes",
        start=date(2027, 1, 1),
        end=None,
        months=12,
        focus=["sensitive focus"],
        alternative="sensitive alternative",
        as_of="2026-12-30T01:00:00Z",
        provider="codex",
        model="host",
        collaborator=None,
        collaborator_model=None,
        effort="high",
        parallel=4,
    )


class Full(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        wd = os.getcwd()
        os.chdir(temp.name)
        self.addCleanup(os.chdir, wd)

    def test_fresh(self):
        a = args()
        p = paw.new(a)
        self.assertNotEqual(p, paw.new(a))
        s = core.read(p / "study.json")
        self.assertEqual(s["team"], [["codex", "host"]] * 2)
        self.assertEqual(s["end"], "2027-12-31")
        self.assertEqual(core.month_end(date(2028, 1, 31), 1), date(2028, 2, 29))
        a.collaborator = "claude"
        a.collaborator_model = "other"
        a.effort = "medium"
        self.assertEqual(
            core.read(paw.new(a) / "study.json")["team"][1], ["claude", "other"]
        )

    def test_no_solo(self):
        p = paw.new(args())
        with self.assertRaises(ValueError):
            paw.execute(p, False, 2)

    def test_gates(self):
        with self.assertRaises(ValueError):
            review.rating(dict(scores={"x": ""}, groups=[]), ["x"])
        with self.assertRaises(ValueError):
            core.validate_tests([q(1), q(1)], 200)
        with self.assertRaises(ValueError):
            core.validate_tests([q(1)], 90)
        with self.assertRaises(ValueError):
            core.verify_fact(dict(date="2027-01-01"), dict(as_of="2026-12-31"))
        with self.assertRaises(ValueError):
            forecast.path_check(
                dict(days={"7": [0.4, 0.1, 0.2, 0.3], "30": [0.2, 0.1, 0.3, 0.4]}),
                [7, 30],
                [],
            )
        self.assertEqual(
            review.unlinked(
                ["a", "b", "c"],
                [
                    dict(source="a", target="b", keep=True),
                    dict(source="b", target="c", keep=False),
                ],
            ),
            ["c"],
        )
        self.assertEqual(core.reminders(365), [2, 10, 34, 111, 365])
        self.assertEqual(core.clocks(365), ([7, 30, 90, 180, 365], 30))
        self.assertEqual(core.clocks(1096)[0], [7, 30, 90, 180, 365, 730, 1096])

    def test_full(self):
        a = args()
        with (
            patch("workers.invoke", side_effect=fixture) as mock,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            p = paw.new(a)
            paw.execute(p, True, 4)
            count = mock.call_count
            (p / "personal-notes.md").write_text("Separate notes")
            (p / ".running").write_text("stale process")
            paw.execute(p, False, 4)
            paw.execute(p, True, 4)
            self.assertEqual(mock.call_count, count)
            for job in [
                "open-a",
                "audit-b",
                "free-a",
                "soft-b",
                "nominate-a",
                "surprise-b",
            ]:
                self.assertNotIn(
                    "sensitive",
                    core.read(p / "calls" / f"{job}.json")["spec"]["prompt"],
                )
            for job in [
                "initial-quality-0-0-a",
                "initial-price-0-a",
                "initial-propose-a",
                "initial-gaps-b",
            ]:
                prompt = core.read(p / "calls" / f"{job}.json")["spec"]["prompt"]
                self.assertNotIn("a-open-", prompt)
                self.assertNotIn("a-audit-", prompt)
            self.assertEqual(len(core.read(p / "discovery.json")["inventory"]), 78)
            self.assertEqual(len(core.read(p / "prices.json")), 89)
            self.assertEqual(len((p / "benchmark.csv").read_text().splitlines()), 110)
            self.assertEqual(len(core.read(p / "signals.json")["s0"]), 12)
            self.assertTrue((p / "index.html").is_file())
            effects = core.read(p / "effects.json")
            self.assertEqual(len(effects), 114)
            self.assertAlmostEqual(effects["broad-365"]["change_pp"], 10)
            self.assertEqual(effects["t0"]["hits"], 3)
            self.assertEqual(effects["s0"]["lists"], 36)
            self.assertAlmostEqual(effects["t0"]["revision_pp"], 15)
            self.assertEqual(effects["gap-0-0"]["group"], "outcome")
            self.assertEqual(
                core.read(p / "magnitudes.json")["measures"]["m0"]["change"], 10
            )
            self.assertIn("Measured quantities", (p / "report.md").read_text())
            self.assertEqual(len(list((p / "calls").glob("recall-*.json"))), 36)
            for name in (
                "effects.csv",
                "magnitudes.csv",
                "timing.csv",
                "highlights.json",
            ):
                self.assertIn(name, core.read(p / "complete.json")["files"])
            for name in ("recall-0-a", "initial-prior-0-b", "code-recall-0-0-a"):
                spec = core.read(p / "calls" / (name + ".json"))["spec"]
                self.assertFalse(spec["web"])
                for forbidden in [
                    "example.org",
                    "sensitive alternative",
                    "sensitive focus",
                    "a-open-",
                    "Observed baseline rate",
                ]:
                    self.assertNotIn(forbidden, spec["prompt"])
            self.assertNotIn(
                "Unprompted idea",
                core.read(p / "calls/initial-price-0-a.json")["spec"]["prompt"],
            )
            a.source = p
            m = paw.match(a)
            paw.execute(m, True, 3)
            self.assertTrue((m / "changes.csv").is_file())
            self.assertFalse((m / "calls/open-a.json").exists())
            self.assertFalse((m / "calls/recall-0-a.json").exists())
            self.assertEqual(
                core.read(m / "recall-matches.json"),
                core.read(p / "recall-matches.json"),
            )
            self.assertEqual(
                core.read(m / "calls/initial-price-0-a.json")["spec"]["prompt"],
                core.read(p / "calls/initial-price-0-a.json")["spec"]["prompt"],
            )
            report = p / "report.md"
            report.write_text("placeholder")
            with self.assertRaisesRegex(ValueError, "Changed output report"):
                paw.execute(p, False, 4)
            (p / "calls/open-b.json").write_bytes(
                (p / "calls/open-a.json").read_bytes()
            )
            with self.assertRaises(ValueError):
                paw.execute(p, False, 4)

    def test_retry_then_resume(self):
        p = paw.new(args())
        t = paw.Team(p, True)
        job = (
            "sample",
            0,
            "Generate exactly 3 distinct tests",
            None,
            lambda r: core.validate_tests(r["questions"], 365, 3),
        )
        good = fixture("codex", "host", "high", False, job[2] + "\nnull")
        with patch("workers.invoke", side_effect=[dict(good, reply={}), good]) as mock:
            self.assertEqual(t.call(*job), good["reply"])
            self.assertIn("Validation feedback", mock.call_args.args[-1])
            self.assertTrue((p / "invalid/sample-a-0.json").exists())
            self.assertEqual(paw.Team(p).call(*job), good["reply"])
            self.assertEqual(mock.call_count, 2)
        with patch("workers.invoke", side_effect=RuntimeError("interrupted")):
            with self.assertRaises(RuntimeError):
                paw.execute(p, True, 1)
        self.assertFalse((p / ".running").exists())
        self.assertFalse((p / "complete.json").exists())
        with self.assertRaises(RuntimeError):
            with core.output(p / "incomplete") as f:
                f.write(b"discard")
                raise RuntimeError()
        self.assertFalse((p / "incomplete").exists())

    def test_link_review(self):
        p = paw.new(args())
        t = paw.Team(p, True)
        rows = {k: q(k) for k in "abcd"}

        def response(provider, model, effort, web, prompt):
            task, raw = prompt.rsplit("\n", 1)
            data = json.loads(raw)
            out = fixture(provider, model, effort, web, prompt)
            if "Find strong direct" in task:
                first = "unlinked" not in data
                ids = sorted(data if first else data["unlinked"])
                self.assertEqual(len(ids), 4 if first else 2)
                out["reply"] = dict(edges=[[*ids[:2], 2, 2, "Earlier public release"]])
            if "Judge each pair" in task:
                out["reply"] = dict(votes=dict.fromkeys(data["pairs"], "+"))
            return out

        with patch("workers.invoke", side_effect=response):
            links, _ = review.graph(t, rows, {}, "test-")
            self.assertEqual([x["phase"] for x in links], ["propose", "gaps"])
            self.assertEqual(review.unlinked(rows, links), [])
