"""Offline fixture for CI rendering. Never published."""
import json
import runpy
from pathlib import Path

generator = runpy.run_path("scripts/generate_content.py")
content = generator["build_dry_run_content"](generator["BUSINESS_TOPICS"], None)
generator["validate_content"](content)
out = Path("output")
out.mkdir(exist_ok=True)
(out / "content.json").write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
