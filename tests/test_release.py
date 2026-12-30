import csv
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins/monkey-paw/skills/monkey-paw"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "benchmarks"), str(SKILL / "engine")]
import core as paw
import package
import score


class Release(unittest.TestCase):
    def test_package(self):
        with TemporaryDirectory() as tmp:
            package.build(Path(tmp))
            for p in Path(tmp).glob("*.zip"):
                with ZipFile(p) as z:
                    self.assertIsNone(z.testzip())
                    for f in (
                        "workers.py",
                        "worlds.py",
                        "team.py",
                        "effects.py",
                        "magnitude.py",
                        "comparisons.py",
                        "view/view.js",
                    ):
                        self.assertTrue(
                            any(name.endswith("/engine/" + f) for name in z.namelist())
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
