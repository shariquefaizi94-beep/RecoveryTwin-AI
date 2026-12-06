"""Emit a self-contained static read-only demo for GitHub Pages."""
import json
from pathlib import Path
import shutil
import sys
from recoverytwin.domain import INCIDENTS
from recoverytwin.engine import evaluate

ROOT = Path(__file__).resolve().parents[1]
output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
assets = output / "assets"
assets.mkdir(parents=True, exist_ok=True)
web = ROOT / "recoverytwin" / "web"
shutil.copyfile(web / "index.html", output / "index.html")
for name in ("app.js", "style.css", "architecture.html"):
    shutil.copyfile(web / name, assets / name)
(assets / "demo.json").write_text(json.dumps([evaluate(i.id, run_id="public-demo-"+i.id) for i in INCIDENTS],indent=2)+"\n")
print("Built read-only demo", output)
