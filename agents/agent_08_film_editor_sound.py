"""Sub-Agent 8: Senior Film Editor & Sound Designer (1.2s-2.0s cuts, J/L cuts, Foley, natural VO)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from audio.foley_engine import generate_foley_pack, generate_natural_voiceover
from .common import ROOT_DIR

OUTPUT_DIR = ROOT_DIR / "output"


def run(
    *,
    script_output: dict[str, Any],
    cine_output: dict[str, Any],
    asset_output: dict[str, Any],
    dry_run: bool = False,
) -> dict[str, Any]:
    """Generate voiceover + word timestamps, authentic Foley SFX, and 1.2s-2.0s edit decision list."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    vo_text = script_output["voiceover_script"]
    vo_info = generate_natural_voiceover(vo_text, dry_run=dry_run)
    foley_paths = generate_foley_pack()

    duration = float(vo_info["duration_sec"])
    shots = cine_output.get("shots", [])
    clips = asset_output.get("clips", [])

    # Build rapid 1.2s - 2.0s commercial cuts covering full voiceover duration
    cuts: list[dict[str, Any]] = []
    foley_events: list[dict[str, Any]] = []
    cursor = 0.0
    cut_durations = [1.4, 1.6, 1.8, 1.5, 1.9, 1.3, 1.7, 1.5]
    idx = 0

    while cursor < duration - 0.3:
        target_len = cut_durations[idx % len(cut_durations)]
        if duration - (cursor + target_len) < 1.1:
            target_len = max(1.2, duration - cursor)

        shot = shots[idx % len(shots)] if shots else {}
        clip = clips[idx % len(clips)] if clips else {}
        end_sec = round(min(duration, cursor + target_len), 3)

        # Alternate natural speed ramps and subtle focal push-ins
        playback_rate = 1.08 if idx % 3 == 1 else (0.96 if idx % 4 == 2 else 1.0)
        transition_style = "l_cut" if idx % 2 == 1 else "j_cut"

        cuts.append({
            "cut_index": idx + 1,
            "start_sec": round(cursor, 3),
            "end_sec": end_sec,
            "duration_sec": round(end_sec - cursor, 3),
            "clip_file": clip.get("file", ""),
            "lens": shot.get("lens", "50mm f/1.8"),
            "camera_move": shot.get("camera_move", "handheld_push_in"),
            "playback_rate": playback_rate,
            "transition": transition_style,
            "ui_overlay_mode": shot.get("ui_overlay_mode", "none"),
        })

        cue = shot.get("foley_cue", "room_tone")
        if cue in foley_paths and cue != "room_tone":
            foley_events.append({
                "cue": cue,
                "file": foley_paths[cue],
                "start_sec": round(max(0.05, cursor - 0.12 if transition_style == "j_cut" else cursor + 0.08), 3),
                "volume": 0.30,
            })

        cursor = end_sec
        idx += 1

    avg_cut = round(sum(c["duration_sec"] for c in cuts) / max(len(cuts), 1), 2)
    return {
        "voiceover_file": vo_info["audio_file"],
        "voice_provider": vo_info["provider"],
        "audio_duration_sec": duration,
        "words": vo_info["words"],
        "foley_files": foley_paths,
        "foley_events": foley_events,
        "cuts": cuts,
        "avg_cut_sec": avg_cut,
    }
