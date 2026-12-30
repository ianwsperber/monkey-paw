"""Build portable archives from an explicit file list, without research data."""

import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/monkey-paw"
SKILL = PLUGIN / "skills/monkey-paw"
FILES = [
    "SKILL.md",
    "RUNNER.md",
    "agents/openai.yaml",
    "engine/paw.py",
    "engine/team.py",
    "engine/forecast.py",
    "engine/review.py",
    "engine/discovery.py",
    "engine/core.py",
    "engine/effects.py",
    "engine/comparisons.py",
    "engine/magnitude.py",
    "engine/deliver.py",
    "engine/view/index.html",
    "engine/view/view.js",
    "engine/view/tokens.css",
    "engine/view/components.css",
    "engine/worlds.py",
    "engine/workers.py",
    "engine/domains.json",
]


def build(dest):
    manifest = json.loads((PLUGIN / "plugin.json").read_text())
    claude = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text())
    if any(manifest[key] != value for key, value in claude.items()):
        raise ValueError("Inconsistent plugin metadata")
    version = manifest["version"]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected a release version")
    dest.mkdir(parents=True, exist_ok=True)
    for kind in ["skill", "plugin"]:
        paths = {"monkey-paw/" + f: SKILL / f for f in FILES}
        paths["monkey-paw/LICENSE"] = ROOT / "LICENSE"
        if kind == "plugin":
            paths = {"skills/" + s: p for s, p in paths.items()}
            paths["plugin.json"] = PLUGIN / "plugin.json"
        target = dest / f"monkey-paw-{kind}.zip"
        with ZipFile(target, "w") as output:
            for name, path in sorted(paths.items()):
                if path.is_symlink() or ROOT not in path.resolve().parents:
                    raise ValueError(str(path))
                info = ZipInfo(name)
                info.external_attr = 0o100644 << 16
                output.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED)
        print(target.name, version)


if __name__ == "__main__":
    build(ROOT / "dist")
