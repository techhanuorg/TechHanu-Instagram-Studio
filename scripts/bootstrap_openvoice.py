#!/usr/bin/env python3
"""Fetch the official OpenVoice V2 speaker and converter checkpoints."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess

from huggingface_hub import snapshot_download

ROOT_DIR = Path(__file__).resolve().parent.parent
CHECKPOINT_DIR = Path(
    os.environ.get("OPENVOICE_CHECKPOINT_DIR", ROOT_DIR / ".cache" / "openvoice-v2")
).expanduser()
MODEL_REPO = "myshell-ai/OpenVoiceV2"
MODEL_REVISION = "f36e7edfe1684461a8343844af60babc2efbb727"
VOICE_ENGINE_DIR = ROOT_DIR / ".cache" / "voice-engine"
VOICE_REPOSITORIES = {
    "OpenVoice": (
        "https://github.com/myshell-ai/OpenVoice.git",
        "74a1d147b17a8c3092dd5430504bd83ef6c7eb23",
    ),
    "MeloTTS": (
        "https://github.com/myshell-ai/MeloTTS.git",
        "209145371cff8fc3bd60d7be902ea69cbdb7965a",
    ),
}


def ensure_voice_source(name: str, url: str, commit: str) -> None:
    destination = VOICE_ENGINE_DIR / name
    if not (destination / ".git").exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", str(destination)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(destination), "remote", "add", "origin", url], check=True)
    current = subprocess.run(
        ["git", "-C", str(destination), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
    )
    if current.returncode == 0 and current.stdout.strip() == commit:
        print(f"[openvoice] {name} source is ready")
        return
    print(f"[openvoice] Fetching pinned {name} source...")
    subprocess.run(["git", "-C", str(destination), "fetch", "--depth", "1", "origin", commit], check=True)
    subprocess.run(["git", "-C", str(destination), "checkout", "--detach", "FETCH_HEAD"], check=True)


def main() -> int:
    for name, (url, commit) in VOICE_REPOSITORIES.items():
        ensure_voice_source(name, url, commit)

    converter = CHECKPOINT_DIR / "converter"
    speaker_embedding = CHECKPOINT_DIR / "base_speakers" / "ses" / "en-india.pth"
    if (converter / "config.json").is_file() and (converter / "checkpoint.pth").is_file() and speaker_embedding.is_file():
        print(f"[openvoice] Official V2 checkpoints are ready in {CHECKPOINT_DIR}")
        return 0

    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[openvoice] Downloading official {MODEL_REPO} checkpoints...")
    snapshot_download(
        repo_id=MODEL_REPO,
        revision=MODEL_REVISION,
        local_dir=str(CHECKPOINT_DIR),
        allow_patterns=["converter/**", "base_speakers/**"],
    )
    for required in (converter / "config.json", converter / "checkpoint.pth", speaker_embedding):
        if not required.is_file():
            raise FileNotFoundError(f"Checkpoint download is incomplete: {required}")
    print(f"[openvoice] Checkpoints ready in {CHECKPOINT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
