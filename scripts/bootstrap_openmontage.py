#!/usr/bin/env python3
"""
Bootstrap & integrate OpenMontage (https://github.com/OpenMontageInc/OpenMontage.git)
into TechHanu Instagram Studio, wiring TechHanu's custom cinema-grade compositions
into openmontage/remotion-composer.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
OPENMONTAGE_REPO = "https://github.com/OpenMontageInc/OpenMontage.git"
OPENMONTAGE_DIR = ROOT_DIR / os.environ.get("OPENMONTAGE_DIR", "openmontage")
CUSTOM_SRC_DIR = ROOT_DIR / "openmontage_custom"


def clone_if_missing() -> None:
    composer_pkg = OPENMONTAGE_DIR / "remotion-composer" / "package.json"
    if composer_pkg.is_file():
        print(f"[openmontage] Engine already present at {OPENMONTAGE_DIR}")
        return

    if OPENMONTAGE_DIR.exists() and not any(OPENMONTAGE_DIR.iterdir()):
        OPENMONTAGE_DIR.rmdir()

    print(f"[openmontage] Cloning {OPENMONTAGE_REPO} -> {OPENMONTAGE_DIR}...")
    subprocess.run(
        ["git", "clone", "--depth", "1", OPENMONTAGE_REPO, str(OPENMONTAGE_DIR)],
        check=True,
    )


def install_remotion_composer(skip_npm: bool = False) -> None:
    if skip_npm:
        return
    composer_dir = OPENMONTAGE_DIR / "remotion-composer"
    if not (composer_dir / "node_modules" / "@remotion").exists():
        print("[openmontage] Installing OpenMontage remotion-composer dependencies...")
        subprocess.run(["npm", "install", "--legacy-peer-deps"], cwd=composer_dir, check=True)


def sync_custom_compositions() -> None:
    """Copy TechHanu cinema-grade OpenMontage components and register them in Root.tsx."""
    composer_src = OPENMONTAGE_DIR / "remotion-composer" / "src"
    if not composer_src.is_dir():
        raise RuntimeError(f"Missing OpenMontage remotion-composer/src at {composer_src}")

    target_dir = composer_src / "techhanu"
    if target_dir.exists():
        shutil.rmtree(target_dir)
    if CUSTOM_SRC_DIR.is_dir():
        shutil.copytree(CUSTOM_SRC_DIR, target_dir)
        print(f"[openmontage] Synced custom TechHanu modules -> {target_dir}")

    root_tsx = composer_src / "Root.tsx"
    if not root_tsx.is_file():
        raise RuntimeError(f"Missing {root_tsx}")

    root_text = root_tsx.read_text(encoding="utf-8")
    marker = "// TECHHANU_OPENMONTAGE_COMPOSITIONS"
    if marker not in root_text:
        import_block = (
            'import {\n'
            '  TechHanuCinemaReel,\n'
            '  calculateTechHanuReelMetadata,\n'
            '  TechHanuThumbnail,\n'
            '  TechHanuFeedSlide,\n'
            '  TechHanuStory,\n'
            '} from "./techhanu/TechHanuRoot";\n'
        )
        # Insert import near top after first import block
        lines = root_text.splitlines()
        insert_at = 0
        for idx, line in enumerate(lines):
            if line.startswith("import ") or line.startswith("} from "):
                insert_at = idx + 1
        lines.insert(insert_at, import_block)
        patched = "\n".join(lines)

        comp_block = f"""
      {marker}
      <Composition
        id="TechHanuCinemaReel"
        component={{TechHanuCinemaReel}}
        durationInFrames={{600}}
        fps={{30}}
        width={{1080}}
        height={{1920}}
        calculateMetadata={{calculateTechHanuReelMetadata}}
        defaultProps={{{{
          topic: "TechHanu WhatsApp + POS Automation",
          vertical: "Restaurant & Cafe",
          hook: "Peak rush me 30% orders leak ho rahe hain?",
          ctaKeyword: "DEMO",
          colorGrade: "kodak-teal-graphite",
          grainOpacity: 0.045,
          durationSec: 20,
          cuts: [],
          captions: [],
          productOverlay: null,
          audioFile: null,
          foleyEvents: [],
        }}}}
      />
      <Composition
        id="TechHanuThumbnail"
        component={{TechHanuThumbnail}}
        durationInFrames={{1}}
        fps={{30}}
        width={{1080}}
        height={{1920}}
        defaultProps={{{{
          headline: "30% ORDERS LOST?",
          subline: "TechHanu WhatsApp + POS",
          badge: "INDIA B2B CASE STUDY",
          backgroundImage: null,
          aspect: "9:16",
        }}}}
      />
      <Composition
        id="TechHanuFeedSlide"
        component={{TechHanuFeedSlide}}
        durationInFrames={{1}}
        fps={{30}}
        width={{1080}}
        height={{1350}}
        defaultProps={{{{
          slideIndex: 1,
          totalSlides: 3,
          eyebrow: "TECHHANU AUTOMATION",
          headline: "Zero Manual Register Errors",
          body: "Automated WhatsApp ordering + KDS + thermal billing.",
          metricBox: "Save ₹35,000+/month",
          backgroundImage: null,
          uiMock: null,
        }}}}
      />
      <Composition
        id="TechHanuStory"
        component={{TechHanuStory}}
        durationInFrames={{1}}
        fps={{30}}
        width={{1080}}
        height={{1920}}
        defaultProps={{{{
          tag: "LIVE CLIENT WORKFLOW",
          headline: "2-Sec Hinglish WhatsApp Reply",
          subtext: "Built for Indian Cafes, Clinics & Restaurants",
          pollQuestion: "Want this for your business?",
          pollOptions: ["YES — SEND DEMO", "SHOW PRICING"],
          backgroundImage: null,
        }}}}
      />
"""
        last_close = patched.rfind("</>")
        if last_close == -1:
            last_close = patched.rfind("</Composition>")
            if last_close != -1:
                last_close += len("</Composition>")
        if last_close == -1:
            raise RuntimeError("Could not locate closing fragment in OpenMontage Root.tsx")
        patched = patched[:last_close] + comp_block + patched[last_close:]
        root_tsx.write_text(patched, encoding="utf-8")
        print("[openmontage] Registered TechHanu compositions inside openmontage/remotion-composer/src/Root.tsx")


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap OpenMontage engine for TechHanu.")
    parser.add_argument("--skip-npm", action="store_true", help="Skip npm install inside remotion-composer")
    args = parser.parse_args()

    clone_if_missing()
    install_remotion_composer(skip_npm=args.skip_npm)
    sync_custom_compositions()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
