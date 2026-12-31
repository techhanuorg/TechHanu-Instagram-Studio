#!/usr/bin/env python3
"""
prepare_media.py — Voice, SFX, and Talking-Head Avatar preparation for TechHanu Instagram Studio.

1. Voice Layer (Clone-First + Free Fallback):
   - Uses ElevenLabs (/with-timestamps) when ELEVENLABS_API_KEY + ELEVENLABS_VOICE_ID are set.
   - Falls back to edge-tts (hi-IN-MadhurNeural / en-IN-PrabhatNeural) with word-level timestamps.
2. SFX Layer:
   - Synthesizes subtle UI click, whoosh, and notification SFX WAV files (zero external assets needed).
3. Avatar / Talking-Head Layer (HeyGen + Zero-Crash Fallback):
   - Sends voiceover MP3 to HeyGen when HEYGEN_API_KEY + HEYGEN_AVATAR_ID are set.
   - Falls back gracefully to a polished Remotion + Blender (CPU-lightweight) 2.5D founder badge
     using assets/video_1.mp4 and assets/founder.jpg.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import requests

ROOT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = ROOT_DIR / "assets"
OUTPUT_DIR = ROOT_DIR / "output"
SFX_DIR = OUTPUT_DIR / "sfx"
REMOTION_PUBLIC_DIR = ROOT_DIR / "remotion" / "public" / "media"

CONTENT_PATH = OUTPUT_DIR / "content.json"
VOICEOVER_PATH = OUTPUT_DIR / "voiceover.mp3"
TIMESTAMPS_PATH = OUTPUT_DIR / "word_timestamps.json"
SUBTITLES_PATH = OUTPUT_DIR / "subtitles.vtt"
AVATAR_CLIP_PATH = OUTPUT_DIR / "avatar_clip.mp4"
BLENDER_BG_PATH = OUTPUT_DIR / "blender_bg.mp4"
MANIFEST_PATH = OUTPUT_DIR / "media_manifest.json"

HIGHLIGHT_KEYWORDS = {
    "whatsapp", "pos", "ai", "free", "demo", "roi", "techhanu", "techhanu.io",
    "auto", "automated", "zero", "bill", "billing", "kot", "upi", "qr", "gst",
    "crore", "lakh", "profit", "orders", "order", "cafe", "restaurant", "gym",
    "clinic", "salon", "shop", "fast", "seconds", "24/7", "comment", "dm", "stop",
    "loss", "leakage", "double", "3x", "10x", "secret", "hack", "free", "save",
}


def load_dotenv(env_path: Path = ROOT_DIR / ".env") -> None:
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


def get_ffmpeg_exe() -> str:
    return shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()


def probe_duration_sec(media_path: Path) -> float:
    if not media_path.is_file():
        return 0.0
    ffmpeg = get_ffmpeg_exe()
    proc = subprocess.run([ffmpeg, "-i", str(media_path)], capture_output=True, text=True)
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not match:
        return 0.0
    hrs, mins, secs = float(match.group(1)), float(match.group(2)), float(match.group(3))
    return hrs * 3600 + mins * 60 + secs


def is_highlight_word(word: str, idx: int, total: int, hook_words: set[str]) -> bool:
    clean = re.sub(r"[^a-zA-Z0-9₹%/+.-]", "", word).lower()
    if not clean:
        return False
    if idx < 5:
        return True
    if any(ch.isdigit() for ch in clean) or "₹" in word:
        return True
    if word.isupper() and len(clean) >= 2:
        return True
    if clean in HIGHLIGHT_KEYWORDS or clean in hook_words:
        return True
    return False


def annotate_highlights(words: list[dict[str, Any]], hook: str) -> list[dict[str, Any]]:
    hook_words = {
        re.sub(r"[^a-zA-Z0-9₹]", "", w).lower()
        for w in hook.split()
        if len(w) >= 3
    }
    total = len(words)
    annotated = []
    for idx, item in enumerate(words):
        w = item["word"]
        annotated.append({
            "word": w,
            "start": round(float(item["start"]), 3),
            "end": round(max(float(item["end"]), float(item["start"]) + 0.12), 3),
            "highlight": is_highlight_word(w, idx, total, hook_words),
        })
    return annotated


def align_chars_to_words(
    text: str,
    chars: list[str],
    starts: list[float],
    ends: list[float],
) -> list[dict[str, Any]]:
    words: list[dict[str, Any]] = []
    cur_chars: list[str] = []
    cur_start: float | None = None
    cur_end: float = 0.0

    for ch, st, en in zip(chars, starts, ends):
        if ch.isspace():
            if cur_chars and cur_start is not None:
                words.append({"word": "".join(cur_chars), "start": cur_start, "end": cur_end})
                cur_chars = []
                cur_start = None
        else:
            if cur_start is None:
                cur_start = float(st)
            cur_chars.append(ch)
            cur_end = float(en)

    if cur_chars and cur_start is not None:
        words.append({"word": "".join(cur_chars), "start": cur_start, "end": cur_end})

    if not words and text.strip():
        return estimate_word_timestamps(text, max(ends[-1] if ends else 20.0, 8.0))
    return words


def estimate_word_timestamps(text: str, total_duration: float) -> list[dict[str, Any]]:
    tokens = [t for t in text.split() if t.strip()]
    if not tokens:
        return []
    weights = [max(len(re.sub(r"[^a-zA-Z0-9]", "", t)), 2) for t in tokens]
    total_weight = sum(weights) or len(tokens)
    cursor = 0.15
    usable = max(total_duration - 0.35, 3.0)
    words = []
    for tok, w in zip(tokens, weights):
        dur = usable * (w / total_weight)
        words.append({"word": tok, "start": cursor, "end": cursor + dur})
        cursor += dur
    return words


def generate_elevenlabs_voice(
    script_text: str,
    api_key: str,
    voice_id: str,
) -> tuple[bool, list[dict[str, Any]], str]:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
    }
    payload = {
        "text": script_text,
        "model_id": os.environ.get("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2"),
        "voice_settings": {
            "stability": 0.42,
            "similarity_boost": 0.82,
            "style": 0.35,
            "use_speaker_boost": True,
        },
    }
    try:
        print(f"[voice] Generating cloned voice via ElevenLabs (voice_id={voice_id[:6]}...)...")
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        if not resp.ok:
            print(f"[warn] ElevenLabs API failed ({resp.status_code}): {resp.text[:300]}")
            return False, [], "elevenlabs_error"
        data = resp.json()
        audio_b64 = data.get("audio_base64")
        if not audio_b64:
            print("[warn] ElevenLabs response missing audio_base64")
            return False, [], "elevenlabs_no_audio"
        VOICEOVER_PATH.write_bytes(base64.b64decode(audio_b64))
        alignment = data.get("alignment") or {}
        chars = alignment.get("characters") or []
        starts = alignment.get("character_start_times_seconds") or []
        ends = alignment.get("character_end_times_seconds") or []
        if chars and starts and ends:
            words = align_chars_to_words(script_text, chars, starts, ends)
        else:
            dur = probe_duration_sec(VOICEOVER_PATH) or 25.0
            words = estimate_word_timestamps(script_text, dur)
        return True, words, "elevenlabs"
    except Exception as exc:
        print(f"[warn] ElevenLabs exception ({exc}); falling back to edge-tts.")
        return False, [], "elevenlabs_exception"


async def _edge_tts_async(script_text: str, voice: str, rate: str) -> list[dict[str, Any]]:
    import edge_tts

    communicate = edge_tts.Communicate(text=script_text, voice=voice, rate=rate, boundary="WordBoundary")
    submaker = edge_tts.SubMaker()
    word_events: list[dict[str, Any]] = []

    with VOICEOVER_PATH.open("wb") as audio_file:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype in ("WordBoundary", "SentenceBoundary"):
                if hasattr(submaker, "feed"):
                    submaker.feed(chunk)
                elif hasattr(submaker, "create_sub"):
                    submaker.create_sub((chunk["offset"], chunk["duration"]), chunk["text"])
                if ctype == "WordBoundary":
                    start_sec = float(chunk["offset"]) / 10_000_000.0
                    dur_sec = float(chunk["duration"]) / 10_000_000.0
                    tok = str(chunk.get("text", "")).strip()
                    if tok:
                        word_events.append({
                            "word": tok,
                            "start": start_sec,
                            "end": start_sec + max(dur_sec, 0.14),
                        })

    if hasattr(submaker, "get_srt"):
        subs_text = submaker.get_srt()
    elif hasattr(submaker, "generate_subs"):
        subs_text = submaker.generate_subs()
    else:
        subs_text = ""
    SUBTITLES_PATH.write_text(subs_text, encoding="utf-8")
    return word_events


def generate_edge_tts_voice(script_text: str, voice: str, rate: str) -> tuple[bool, list[dict[str, Any]], str]:
    candidates = []
    for v in [voice, "hi-IN-MadhurNeural", "en-IN-NeerjaNeural"]:
        if v and v not in candidates:
            candidates.append(v)

    for v in candidates:
        try:
            print(f"[voice] Generating voiceover via edge-tts ({v}, rate={rate})...")
            words = asyncio.run(_edge_tts_async(script_text, v, rate))
            dur = probe_duration_sec(VOICEOVER_PATH)
            if VOICEOVER_PATH.is_file() and dur > 1.0:
                if len(words) < max(3, len(script_text.split()) // 3):
                    words = estimate_word_timestamps(script_text, dur)
                return True, words, f"edge-tts:{v}"
        except Exception as exc:
            print(f"[warn] edge-tts ({v}) failed: {exc}")
            time.sleep(1)

    return False, [], "edge_tts_failed"


def generate_gtts_voice(script_text: str) -> tuple[bool, list[dict[str, Any]], str]:
    """100% free HTTP fallback using gTTS (Indian-English tld=co.in) + ffmpeg tempo polish."""
    try:
        from gtts import gTTS

        print("[voice] Falling back to free gTTS (en/co.in)...")
        raw_mp3 = OUTPUT_DIR / "voiceover_raw.mp3"
        tts = gTTS(text=script_text, lang="en", tld="co.in", slow=False)
        tts.save(str(raw_mp3))
        ffmpeg = get_ffmpeg_exe()
        subprocess.run(
            [
                ffmpeg, "-y", "-i", str(raw_mp3),
                "-af", "atempo=1.10,loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(VOICEOVER_PATH),
            ],
            check=True,
            capture_output=True,
        )
        if raw_mp3.exists():
            raw_mp3.unlink()
        dur = probe_duration_sec(VOICEOVER_PATH) or 25.0
        return True, estimate_word_timestamps(script_text, dur), "gtts:co.in"
    except Exception as exc:
        print(f"[warn] gTTS fallback failed: {exc}")
        return False, [], "gtts_failed"


def generate_silent_or_espeak_voice(script_text: str) -> tuple[list[dict[str, Any]], str]:
    """Last-resort offline fallback via espeak-ng or timed silent bed."""
    ffmpeg = get_ffmpeg_exe()
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if espeak:
        try:
            wav_tmp = OUTPUT_DIR / "espeak_tmp.wav"
            subprocess.run([espeak, "-v", "en-in", "-s", "165", "-w", str(wav_tmp), script_text], check=True)
            subprocess.run([ffmpeg, "-y", "-i", str(wav_tmp), "-c:a", "libmp3lame", "-b:a", "192k", str(VOICEOVER_PATH)], check=True)
            wav_tmp.unlink(missing_ok=True)
            dur = probe_duration_sec(VOICEOVER_PATH) or 25.0
            return estimate_word_timestamps(script_text, dur), "espeak-ng"
        except Exception as exc:
            print(f"[warn] espeak fallback failed: {exc}")

    est_dur = max(12.0, min(40.0, len(script_text.split()) * 0.42))
    subprocess.run(
        [ffmpeg, "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono", "-t", f"{est_dur:.2f}", "-c:a", "libmp3lame", str(VOICEOVER_PATH)],
        check=True,
        capture_output=True,
    )
    return estimate_word_timestamps(script_text, est_dur), "silent-fallback"


def write_vtt_from_words(words: list[dict[str, Any]], out_path: Path) -> None:
    def fmt_ts(sec: float) -> str:
        ms = int(round(sec * 1000))
        hrs, rem = divmod(ms, 3_600_000)
        mins, rem = divmod(rem, 60_000)
        s, ms_rem = divmod(rem, 1000)
        return f"{hrs:02d}:{mins:02d}:{s:02d}.{ms_rem:03d}"

    lines = ["WEBVTT", ""]
    chunk_size = 4
    for i in range(0, len(words), chunk_size):
        grp = words[i : i + chunk_size]
        if not grp:
            continue
        lines.append(f"{fmt_ts(grp[0]['start'])} --> {fmt_ts(grp[-1]['end'])}")
        lines.append(" ".join(w["word"] for w in grp))
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_wav_samples(path: Path, samples: list[float], sample_rate: int = 44100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            clamped = max(-0.98, min(0.98, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def generate_sfx_pack() -> dict[str, str]:
    """Synthesize subtle studio UI click, transition whoosh, and notification chime WAVs."""
    sr = 44100
    SFX_DIR.mkdir(parents=True, exist_ok=True)

    # 1) Subtle UI tactile click (45ms)
    click_path = SFX_DIR / "click.wav"
    click_samples = []
    for i in range(int(sr * 0.045)):
        t = i / sr
        env = math.exp(-t * 95.0)
        sig = 0.35 * math.sin(2 * math.pi * (950 - 500 * (t / 0.045)) * t)
        click_samples.append(sig * env)
    write_wav_samples(click_path, click_samples, sr)

    # 2) Soft transition whoosh (280ms)
    whoosh_path = SFX_DIR / "whoosh.wav"
    rng = random.Random(42)
    whoosh_samples = []
    prev = 0.0
    n_whoosh = int(sr * 0.28)
    for i in range(n_whoosh):
        t = i / sr
        norm = i / n_whoosh
        env = math.sin(math.pi * norm) ** 1.6
        white = rng.uniform(-1.0, 1.0)
        # Simple low-pass smoothing for warm airy swoosh
        prev = 0.84 * prev + 0.16 * white
        whoosh_samples.append(prev * env * 0.38)
    write_wav_samples(whoosh_path, whoosh_samples, sr)

    # 3) Clean notification chime (260ms, dual harmonic ping)
    notify_path = SFX_DIR / "notify.wav"
    notify_samples = []
    n_notify = int(sr * 0.26)
    for i in range(n_notify):
        t = i / sr
        env1 = math.exp(-t * 16.0)
        tone = 0.28 * math.sin(2 * math.pi * 880 * t) * env1
        if t >= 0.075:
            t2 = t - 0.075
            env2 = math.exp(-t2 * 14.0)
            tone += 0.32 * math.sin(2 * math.pi * 1318.5 * t2) * env2
        notify_samples.append(tone)
    write_wav_samples(notify_path, notify_samples, sr)

    return {
        "click": str(click_path.relative_to(ROOT_DIR)),
        "whoosh": str(whoosh_path.relative_to(ROOT_DIR)),
        "notify": str(notify_path.relative_to(ROOT_DIR)),
    }


def generate_heygen_avatar(
    api_key: str,
    avatar_id: str,
    audio_path: Path,
    out_path: Path,
) -> tuple[bool, str]:
    """Upload voiceover MP3 to HeyGen and render a lip-synced 9:16 talking-head clip."""
    try:
        print("[avatar] Uploading voiceover MP3 to HeyGen...")
        up_resp = requests.post(
            "https://upload.heygen.com/v1/asset",
            headers={"X-Api-Key": api_key, "Content-Type": "audio/mpeg"},
            data=audio_path.read_bytes(),
            timeout=60,
        )
        if not up_resp.ok:
            print(f"[warn] HeyGen audio upload failed ({up_resp.status_code}): {up_resp.text[:300]}")
            return False, "heygen_upload_failed"
        up_data = up_resp.json().get("data") or {}
        audio_asset_id = up_data.get("id") or up_data.get("asset_id")
        if not audio_asset_id:
            print(f"[warn] HeyGen upload returned no asset id: {up_resp.text[:300]}")
            return False, "heygen_missing_asset_id"

        print(f"[avatar] Submitting HeyGen talking-head job (avatar_id={avatar_id})...")
        gen_payload = {
            "video_inputs": [
                {
                    "character": {
                        "type": "avatar",
                        "avatar_id": avatar_id,
                        "avatar_style": "normal",
                    },
                    "voice": {
                        "type": "audio",
                        "audio_asset_id": audio_asset_id,
                    },
                    "background": {
                        "type": "color",
                        "value": "#090d16",
                    },
                }
            ],
            "dimension": {"width": 1080, "height": 1920},
        }
        gen_resp = requests.post(
            "https://api.heygen.com/v2/video/generate",
            headers={"X-Api-Key": api_key, "Content-Type": "application/json"},
            json=gen_payload,
            timeout=60,
        )
        if not gen_resp.ok:
            print(f"[warn] HeyGen video generate failed ({gen_resp.status_code}): {gen_resp.text[:300]}")
            return False, "heygen_generate_failed"

        video_id = (gen_resp.json().get("data") or {}).get("video_id")
        if not video_id:
            print(f"[warn] HeyGen response missing video_id: {gen_resp.text[:300]}")
            return False, "heygen_missing_video_id"

        print(f"[avatar] Polling HeyGen job {video_id}...")
        for attempt in range(1, 61):
            st_resp = requests.get(
                "https://api.heygen.com/v1/video_status.get",
                headers={"X-Api-Key": api_key},
                params={"video_id": video_id},
                timeout=30,
            )
            if not st_resp.ok:
                time.sleep(5)
                continue
            st_data = st_resp.json().get("data") or {}
            status = st_data.get("status")
            print(f"[avatar] HeyGen poll {attempt}/60: status={status}")
            if status == "completed":
                video_url = st_data.get("video_url")
                if video_url:
                    dl = requests.get(video_url, timeout=120)
                    dl.raise_for_status()
                    out_path.write_bytes(dl.content)
                    print(f"[ok] Downloaded HeyGen lip-synced clip -> {out_path}")
                    return True, "heygen"
                return False, "heygen_no_video_url"
            if status == "failed":
                print(f"[warn] HeyGen render failed: {st_data}")
                return False, "heygen_render_failed"
            time.sleep(6)

        print("[warn] HeyGen timed out; falling back to Remotion + Blender founder composition.")
        return False, "heygen_timeout"
    except Exception as exc:
        print(f"[warn] HeyGen exception ({exc}); falling back safely.")
        return False, "heygen_exception"


def maybe_render_blender_bg() -> bool:
    """Optionally render a CPU-lightweight Blender 3D backdrop if Blender is installed."""
    blender_bin = shutil.which("blender")
    blender_script = ROOT_DIR / "renderers" / "blender" / "render_scene.py"
    if not blender_bin or not blender_script.is_file():
        return False
    try:
        print("[avatar] Blender detected — rendering lightweight 2.5D studio backdrop...")
        subprocess.run(
            [blender_bin, "--background", "--python", str(blender_script), "--", "--out", str(BLENDER_BG_PATH)],
            check=True,
            timeout=120,
        )
        return BLENDER_BG_PATH.is_file()
    except Exception as exc:
        print(f"[warn] Blender optional backdrop skipped ({exc}).")
        return False


def sync_remotion_public_assets() -> None:
    """Copy prepared media and founder assets into remotion/public/media for staticFile()."""
    REMOTION_PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    copies = [
        (VOICEOVER_PATH, REMOTION_PUBLIC_DIR / "voiceover.mp3"),
        (ASSETS_DIR / "video_1.mp4", REMOTION_PUBLIC_DIR / "video_1.mp4"),
        (ASSETS_DIR / "founder.jpg", REMOTION_PUBLIC_DIR / "founder.jpg"),
        (AVATAR_CLIP_PATH, REMOTION_PUBLIC_DIR / "avatar_clip.mp4"),
        (BLENDER_BG_PATH, REMOTION_PUBLIC_DIR / "blender_bg.mp4"),
        (SFX_DIR / "click.wav", REMOTION_PUBLIC_DIR / "click.wav"),
        (SFX_DIR / "whoosh.wav", REMOTION_PUBLIC_DIR / "whoosh.wav"),
        (SFX_DIR / "notify.wav", REMOTION_PUBLIC_DIR / "notify.wav"),
    ]
    for src, dst in copies:
        if src.is_file():
            shutil.copy2(src, dst)
        elif dst.exists():
            dst.unlink()


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Prepare voiceover, timestamps, SFX, and talking-head avatar.")
    parser.add_argument("--dry-run", action="store_true", help="Skip paid external APIs (ElevenLabs/HeyGen) and use local/free fallback")
    args = parser.parse_args()

    if not CONTENT_PATH.is_file():
        print(f"[error] Missing {CONTENT_PATH}. Run pipeline.py content stage first.", file=sys.stderr)
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    content = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))
    script_text = (content.get("script") or "").strip()
    hook_text = (content.get("hook") or "").strip()
    if not script_text:
        print("[error] content.json has empty 'script'.", file=sys.stderr)
        return 1

    # 1) Voice Layer (Clone-First + Free Fallback)
    el_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    el_voice = os.environ.get("ELEVENLABS_VOICE_ID", "").strip()
    voice_ok = False
    raw_words: list[dict[str, Any]] = []
    voice_provider = "none"

    if el_key and el_voice and not args.dry_run:
        voice_ok, raw_words, voice_provider = generate_elevenlabs_voice(script_text, el_key, el_voice)

    if not voice_ok:
        tts_voice = os.environ.get("TTS_VOICE", "en-IN-PrabhatNeural").strip() or "en-IN-PrabhatNeural"
        tts_rate = os.environ.get("TTS_RATE", "+8%").strip() or "+8%"
        voice_ok, raw_words, voice_provider = generate_edge_tts_voice(script_text, tts_voice, tts_rate)

    if not voice_ok:
        voice_ok, raw_words, voice_provider = generate_gtts_voice(script_text)

    if not voice_ok:
        raw_words, voice_provider = generate_silent_or_espeak_voice(script_text)

    audio_duration = probe_duration_sec(VOICEOVER_PATH) or 25.0
    words = annotate_highlights(raw_words, hook_text)
    TIMESTAMPS_PATH.write_text(json.dumps(words, indent=2, ensure_ascii=False), encoding="utf-8")
    if not SUBTITLES_PATH.is_file() or voice_provider == "elevenlabs":
        write_vtt_from_words(words, SUBTITLES_PATH)

    # 2) SFX Layer
    sfx_map = generate_sfx_pack()

    # 3) Avatar / Talking-Head Layer (HeyGen + Zero-Crash Fallback)
    hg_key = os.environ.get("HEYGEN_API_KEY", "").strip()
    hg_avatar = os.environ.get("HEYGEN_AVATAR_ID", "").strip()
    avatar_mode = "fallback_founder"

    if AVATAR_CLIP_PATH.exists():
        AVATAR_CLIP_PATH.unlink()

    if hg_key and hg_avatar and not args.dry_run:
        ok_hg, hg_status = generate_heygen_avatar(hg_key, hg_avatar, VOICEOVER_PATH, AVATAR_CLIP_PATH)
        if ok_hg:
            avatar_mode = "heygen"
        else:
            avatar_mode = f"fallback_founder ({hg_status})"
    else:
        print("[avatar] HEYGEN_API_KEY/HEYGEN_AVATAR_ID not set (or dry-run) -> using polished Remotion + Blender 2.5D founder badge fallback.")
        maybe_render_blender_bg()

    sync_remotion_public_assets()

    manifest = {
        "voice_provider": voice_provider,
        "audio_duration_sec": round(audio_duration, 2),
        "word_count": len(words),
        "avatar_mode": avatar_mode,
        "has_heygen_clip": AVATAR_CLIP_PATH.is_file(),
        "has_founder_video": (ASSETS_DIR / "video_1.mp4").is_file(),
        "has_founder_photo": (ASSETS_DIR / "founder.jpg").is_file(),
        "has_blender_bg": BLENDER_BG_PATH.is_file(),
        "sfx": sfx_map,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[ok] Media prepared: voice={voice_provider}, duration={audio_duration:.1f}s, avatar={avatar_mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
