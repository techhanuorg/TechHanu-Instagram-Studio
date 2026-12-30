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
    """Write speech, word timings and a valid WebVTT preview."""
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, boundary="WordBoundary")
    words = []
    with AUDIO_PATH.open("wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({"word": chunk["text"], "start": chunk["offset"] / 10_000_000,
                              "end": (chunk["offset"] + chunk["duration"]) / 10_000_000})
    if not words:
        raise RuntimeError("Speech service returned no word timings")
    (OUTPUT_DIR / "words.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")

    def stamp(seconds: float) -> str:
        ms = max(0, round(seconds * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"

    cues = ["WEBVTT\n"]
    for i in range(0, len(words), 4):
        group = words[i:i + 4]
        cues.append(f"{stamp(group[0]['start'])} --> {stamp(group[-1]['end'])}\n" +
                    " ".join(w["word"] for w in group) + "\n")
    SUBTITLES_PATH.write_text("\n".join(cues), encoding="utf-8")



