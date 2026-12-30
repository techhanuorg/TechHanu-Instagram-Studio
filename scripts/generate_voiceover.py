#!/usr/bin/env python3
"""
Generate Hinglish/Indian-English voiceover MP3 and VTT subtitles from output/content.json
using edge-tts.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output"
CONTENT_PATH = OUTPUT_DIR / "content.json"
AUDIO_PATH = OUTPUT_DIR / "voiceover.mp3"
SUBTITLES_PATH = OUTPUT_DIR / "subtitles.vtt"


def load_dotenv(env_path: Path) -> None:
    """Load key=value pairs from a local .env file without overriding existing env vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


async def synthesize(text: str, voice: str, rate: str) -> None:
    """Synthesize speech audio and WebVTT subtitles using edge-tts."""
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    submaker = edge_tts.SubMaker()

    with AUDIO_PATH.open("wb") as audio_file:
        async for chunk in communicate.stream():
            chunk_type = chunk.get("type")
            if chunk_type == "audio":
                audio_file.write(chunk["data"])
            elif chunk_type in ("WordBoundary", "SentenceBoundary"):
                if hasattr(submaker, "feed"):
                    submaker.feed(chunk)
                elif hasattr(submaker, "create_sub"):
                    submaker.create_sub((chunk["offset"], chunk["duration"]), chunk["text"])

    if hasattr(submaker, "get_srt"):
        subs_text = submaker.get_srt()
    elif hasattr(submaker, "generate_subs"):
        subs_text = submaker.generate_subs()
    else:
        subs_text = ""
    SUBTITLES_PATH.write_text(subs_text, encoding="utf-8")


def main() -> int:
    load_dotenv(ROOT_DIR / ".env")

    parser = argparse.ArgumentParser(description="Generate voiceover audio with edge-tts.")
    parser.add_argument("--voice", default=os.environ.get("TTS_VOICE", "en-IN-PrabhatNeural"))
    parser.add_argument("--rate", default=os.environ.get("TTS_RATE", "+8%"))
    parser.add_argument("--dry-run", action="store_true", help="Validate content.json without calling TTS")
    args = parser.parse_args()

    if not CONTENT_PATH.is_file():
        print(f"[error] Missing {CONTENT_PATH}. Run scripts/generate_content.py first.", file=sys.stderr)
        return 1

    content = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))
    script_text = (content.get("script") or "").strip()
    if not script_text:
        print("[error] content.json has an empty 'script' field.", file=sys.stderr)
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.dry_run:
        print(f"[dry-run] Would synthesize {len(script_text)} chars with voice '{args.voice}' ({args.rate}).")
        return 0

    print(f"[edge-tts] Synthesizing voiceover ({args.voice}, rate={args.rate})...")
    asyncio.run(synthesize(script_text, args.voice, args.rate))
    print(f"[ok] Saved {AUDIO_PATH.relative_to(ROOT_DIR)} and {SUBTITLES_PATH.relative_to(ROOT_DIR)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
