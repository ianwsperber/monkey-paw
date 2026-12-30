import csv
import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins/monkey-paw/skills/monkey-paw"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "benchmarks"), str(SKILL / "scripts")]
import package
import paw
import score


class FreshStudy(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)
        self.old = self.cwd / "outputs/chips"
        self.old.mkdir(parents=True)
        (self.old / "plan.json").write_text("Old questions and 12-month prices")
        self.args = [
            "new",
            "--provider",
            "codex",
            "--model",
            "test-model",
            "--event",
            "New chip export rule",
            "--as-of",
            "2026-12-30",
            "--start",
            "2027-01-01",
            "--months",
            "18",
            "--focus",
            "China",
            "--focus",
            "EU",
            "--focus",
            "Production elsewhere",
            "--focus",
            "AI delay",
            "--alternative",
            "Prior law remains",
        ]
        self.run_dir = self.create()
        self.study = paw.read(self.run_dir / "study.json")
        self.ledger = paw.read(self.run_dir / "ledger.json")

    def create(self):
        path = subprocess.check_output(
            [sys.executable, "-B", str(SKILL / "scripts/paw.py"), *self.args],
            cwd=self.cwd,
            text=True,
        ).strip()
        return self.cwd / path

    def test_repeat_never_resumes(self):
        second = self.create()
        self.assertNotEqual(second, self.run_dir)
        self.assertEqual(self.study["end"], "2028-06-30")
        self.assertEqual(len(self.study["focus"]), 4)
        self.assertEqual(self.study["event"], "New chip export rule")
        self.assertEqual(
            (self.old / "plan.json").read_text(), "Old questions and 12-month prices"
        )
        for f in self.run_dir.iterdir():
            self.assertNotIn("Old questions", f.read_text())

    def test_packet_boundaries(self):
        for name in ("open", "systematic", "pivots"):
            packet = (self.run_dir / (name + ".md")).read_text()
            for term in [*self.study["focus"], self.study["alternative"]]:
                self.assertNotIn(term, packet)
        for i, x in enumerate(self.study["focus"], 1):
            packet = (self.run_dir / f"focus-{i}.md").read_text()
            self.assertIn(x, packet)
            self.assertIn(self.study["alternative"], packet)

    def complete(self):
        self.ledger.update(
            passes=dict.fromkeys(self.ledger["passes"], "Test note"),
            sources={
                "s": {
                    "date": "2026-12-29",
                    "url": "https://example.org",
                    "finding": "Fixture",
                }
            },
            checkpoint="2027-02-01",
            worlds={"yes": 0.25, "no": 0.75},
            outcomes=[
                {
                    "test": "Test A",
                    "by": "2027-12-01",
                    "p": 0.35,
                    "given": {"yes": 0.6, "no": 0.2},
                    "alternative": 0.15,
                    "sources": ["s"],
                    "mechanism": "Test",
                }
            ],
            limitations="Fixture only",
        )

    def test_output(self):
        self.complete()
        (self.run_dir / "ledger.json").write_text(json.dumps(self.ledger))
        (self.run_dir / "report.md").write_text("Test")
        with self.assertRaisesRegex(ValueError, "Missing isolated worker"):
            paw.check(self.run_dir)
        row = paw.validate(self.study, self.ledger)[0]
        self.assertEqual(float(row["implied"]), 0.3)
        self.assertEqual(float(row["gap_pp"]), -5)
        self.assertEqual(float(row["difference_pp"]), 20)

    def test_invalid(self):
        self.complete()
        for field, v in [
            ("worlds", {"yes": 0.2, "no": 0.9}),
            ("study", "wrong"),
            ("passes", {}),
            ("checkpoint", "2028-07-01"),
        ]:
            with self.assertRaises(ValueError):
                paw.validate(self.study, {**self.ledger, field: v})
        for field, v in [
            ("by", "2027-01-15"),
            ("p", True),
            ("given", {"yes": 0.2}),
            ("alternative", 1.5),
            ("sources", ["unknown"]),
        ]:
            with self.assertRaises(ValueError):
                paw.validate(
                    self.study,
                    {
                        **self.ledger,
                        "outcomes": [{**self.ledger["outcomes"][0], field: v}],
                    },
                )
        self.ledger["sources"]["s"]["date"] = "2027-01-01"
        with self.assertRaises(ValueError):
            paw.validate(self.study, self.ledger)

    def test_month_rollover(self):
        self.assertEqual(paw.month_end(date(2028, 1, 31), 1), date(2028, 2, 29))


class Release(unittest.TestCase):
    def test_package(self):
        with TemporaryDirectory() as tmp:
            package.build(Path(tmp))
            for p in Path(tmp).glob("*.zip"):
                with ZipFile(p) as z:
                    self.assertIsNone(z.testzip())
                    for f in ("workers.py", "worlds.py", "team.py"):
                        self.assertTrue(
                            any(name.endswith("/scripts/" + f) for name in z.namelist())
                        )
                    prefix = "skills/" if "plugin" in p.name else ""
                    self.assertEqual(
                        z.read(prefix + "monkey-paw/SKILL.md"),
                        (SKILL / "SKILL.md").read_bytes(),
                    )
                    self.assertFalse(
                        any(
                            "examples/" in n or "studies/" in n or "benchmarks/" in n
                            for n in z.namelist()
                        )
                    )

    def test_cuba(self):
        path = ROOT / "examples/cuba"
        self.assertEqual(list((ROOT / "examples").iterdir()), [path])
        data = paw.read(path / "paths.json")
        models = data["models"]
        self.assertAlmostEqual(sum(m["year_any"] for m in models) / len(models), 54.5)
        for m in models:
            self.assertEqual(sum(m["month"]), 100)
        for key, r in data["comparisons"].items():
            for i, v in enumerate(r["conditional"]):
                self.assertAlmostEqual(
                    v,
                    sum(m["month"][i] * m["tests"][key][i] for m in models)
                    / sum(m["month"][i] for m in models),
                )
        with (path / "forecasts.csv").open() as f:
            self.assertEqual(len(list(csv.DictReader(f))), 76)

    def test_scores(self):
        bank = score.read(score.HERE / "questions.json")
        answers = score.read(score.HERE / "answers.json")
        for name, expected in [
            ("direct", 0.178326),
            ("single_pivot", 0.193944),
            ("two_pivots", 0.215042),
        ]:
            p = {k: {i: v[name] for i, v in row.items()} for k, row in answers.items()}
            rows = list(score.evaluate(bank, answers, {"candidate": p}))
            self.assertAlmostEqual(rows[-1][3], expected, places=6)
            self.assertEqual(sum(x[2] for x in rows[:-1]), 52)
        del p["ecb"]["Q01"]
        with self.assertRaises(ValueError):
            score.validate(bank, answers, {"invalid": p})
