"""Authentic Foley/ambient SFX synthesizer and natural-cadence voiceover generator."""

from __future__ import annotations

import asyncio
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

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output"
FOLEY_DIR = OUTPUT_DIR / "foley"
VO_PATH = OUTPUT_DIR / "voiceover.mp3"
VTT_PATH = OUTPUT_DIR / "subtitles.vtt"
DEFAULT_REFERENCE_AUDIO = ROOT_DIR / "assets" / "voice_reference.mp3"


def _ffmpeg() -> str:
    return shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()


def probe_duration_sec(media_path: Path) -> float:
    if not media_path.is_file():
        return 0.0
    proc = subprocess.run([_ffmpeg(), "-i", str(media_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not m:
        return 0.0
    return float(m.group(1)) * 3600 + float(m.group(2)) * 60 + float(m.group(3))


def estimate_word_timestamps(text: str, total_duration: float) -> list[dict[str, Any]]:
    tokens = [t for t in text.split() if t.strip()]
    if not tokens:
        return []
    weights = [max(len(re.sub(r"[^a-zA-Z0-9]", "", t)), 2) for t in tokens]
    total_w = sum(weights) or len(tokens)
    cursor = 0.12
    usable = max(total_duration - 0.25, 3.0)
    out = []
    for tok, w in zip(tokens, weights):
        dur = usable * (w / total_w)
        out.append({
            "word": tok,
            "startMs": int(round(cursor * 1000)),
            "endMs": int(round((cursor + max(dur, 0.12)) * 1000)),
        })
        cursor += dur
    return out


def _generate_openvoice_clone(text: str, reference_audio: Path) -> dict[str, Any]:
    """Synthesize speech with MeloTTS and OpenVoice V2 tone-color conversion."""
    import torch

    checkpoint_dir = Path(
        os.environ.get("OPENVOICE_CHECKPOINT_DIR", ROOT_DIR / ".cache" / "openvoice-v2")
    ).expanduser()
    converter_dir = checkpoint_dir / "converter"
    converter_config = converter_dir / "config.json"
    converter_checkpoint = converter_dir / "checkpoint.pth"
    if not reference_audio.is_file():
        raise FileNotFoundError(f"Voice reference audio is missing: {reference_audio}")
    if not converter_config.is_file() or not converter_checkpoint.is_file():
        raise FileNotFoundError(
            f"OpenVoice V2 checkpoints are missing under {checkpoint_dir}; "
            "run scripts/bootstrap_openvoice.py first."
        )

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    for source_dir in (
        Path(os.environ.get("OPENVOICE_SOURCE_DIR", ROOT_DIR / ".cache" / "voice-engine" / "OpenVoice")),
        Path(os.environ.get("MELO_SOURCE_DIR", ROOT_DIR / ".cache" / "voice-engine" / "MeloTTS")),
    ):
        if source_dir.is_dir() and str(source_dir) not in sys.path:
            sys.path.insert(0, str(source_dir))

    # Import from the pinned source checkouts after adding them to Python's path.
    from melo.api import TTS
    from openvoice.api import ToneColorConverter

    converter = ToneColorConverter(str(converter_config), device=device)
    converter.load_ckpt(str(converter_checkpoint))
    reference_wav = OUTPUT_DIR / "voice_reference_trim.wav"
    subprocess.run(
        [
            _ffmpeg(), "-y", "-i", str(reference_audio), "-t", "24",
            "-ac", "1", "-ar", "22050", str(reference_wav),
        ],
        check=True,
        capture_output=True,
    )
    target_se = converter.extract_se([str(reference_wav)])
    reference_wav.unlink(missing_ok=True)

    language = os.environ.get("OPENVOICE_LANGUAGE", "EN").strip() or "EN"
    tts = TTS(language=language, device=device)
    speaker_ids = tts.hps.data.spk2id
    india_keys = [key for key in speaker_ids.keys() if "india" in key.lower()]
    if not india_keys:
        raise RuntimeError(f"MeloTTS has no Indian English base speaker: {list(speaker_ids)}")
    speaker_key = india_keys[0]
    source_embedding = checkpoint_dir / "base_speakers" / "ses" / f"{speaker_key.lower().replace('_', '-')}.pth"
    if not source_embedding.is_file():
        raise FileNotFoundError(f"MeloTTS base-speaker embedding is missing: {source_embedding}")

    base_wav = OUTPUT_DIR / "voiceover_base.wav"
    cloned_wav = OUTPUT_DIR / "voiceover_clone.wav"
    tts.tts_to_file(
        text,
        speaker_ids[speaker_key],
        str(base_wav),
        speed=float(os.environ.get("OPENVOICE_SPEED", "0.96")),
    )
    source_se = torch.load(str(source_embedding), map_location=device)
    converter.convert(
        audio_src_path=str(base_wav),
        src_se=source_se,
        tgt_se=target_se,
        output_path=str(cloned_wav),
        message="TechHanu",
    )
    subprocess.run(
        [
            _ffmpeg(), "-y", "-i", str(cloned_wav),
            "-af", "highpass=f=75,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:a", "libmp3lame", "-b:a", "192k", str(VO_PATH),
        ],
        check=True,
        capture_output=True,
    )
    base_wav.unlink(missing_ok=True)
    cloned_wav.unlink(missing_ok=True)
    duration = probe_duration_sec(VO_PATH)
    if duration < 2.0:
        raise RuntimeError("OpenVoice returned an empty or too-short voiceover.")
    return {
        "audio_file": str(VO_PATH.relative_to(ROOT_DIR)),
        "provider": f"openvoice-v2:{speaker_key.lower()}",
        "duration_sec": round(duration, 2),
        "words": estimate_word_timestamps(text, duration),
    }


async def _edge_tts_stream(text: str, voice: str, rate: str) -> list[dict[str, Any]]:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, boundary="WordBoundary")
    words: list[dict[str, Any]] = []
    with VO_PATH.open("wb") as audio_file:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype == "WordBoundary":
                tok = str(chunk.get("text", "")).strip()
                if tok:
                    start_ms = int(float(chunk["offset"]) / 10_000.0)
                    dur_ms = max(140, int(float(chunk["duration"]) / 10_000.0))
                    words.append({"word": tok, "startMs": start_ms, "endMs": start_ms + dur_ms})
    return words


def _generate_elevenlabs_voiceover(text: str) -> dict[str, Any]:
    """Generate speech using the configured ElevenLabs voice."""
    import requests

    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "").strip()
    if not api_key or not voice_id:
        raise RuntimeError("ElevenLabs API key and voice ID are required.")
    response = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        params={"output_format": "mp3_44100_128"},
        headers={"xi-api-key": api_key, "Accept": "audio/mpeg"},
        json={"text": text, "model_id": "eleven_multilingual_v2"},
        timeout=120,
    )
    if not response.ok:
        raise RuntimeError(f"ElevenLabs speech generation failed (HTTP {response.status_code}).")
    VO_PATH.write_bytes(response.content)
    duration = probe_duration_sec(VO_PATH)
    if duration < 2:
        raise RuntimeError("ElevenLabs returned an invalid voice track.")
    return {"audio_file": str(VO_PATH.relative_to(ROOT_DIR)), "provider": "elevenlabs",
            "duration_sec": round(duration, 2), "words": estimate_word_timestamps(text, duration)}


def generate_natural_voiceover(text: str, dry_run: bool = False) -> dict[str, Any]:
    """Generate realistic-cadence Hinglish voiceover (edge-tts -> gTTS -> espeak/timed bed)."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ref_setting = os.environ.get("VOICE_REFERENCE_AUDIO", "").strip()
    reference_audio = Path(ref_setting).expanduser() if ref_setting else DEFAULT_REFERENCE_AUDIO
    if not reference_audio.is_absolute():
        reference_audio = ROOT_DIR / reference_audio
    provider_setting = os.environ.get("VOICE_PROVIDER", "").strip().lower()
    if provider_setting == "elevenlabs":
        return _generate_elevenlabs_voiceover(text)
    if provider_setting == "openvoice" or (provider_setting != "edge" and reference_audio.is_file()):
        try:
            print(f"[voice] OpenVoice V2 reference clone: {reference_audio}")
            return _generate_openvoice_clone(text, reference_audio)
        except Exception as exc:
            raise RuntimeError(f"OpenVoice reference voice generation failed: {exc}") from exc

    voice = os.environ.get("TTS_VOICE", "en-IN-PrabhatNeural").strip() or "en-IN-PrabhatNeural"
    rate = os.environ.get("TTS_RATE", "+4%").strip() or "+4%"

    # 1) Primary: edge-tts (Indian natural voices)
    for cand_voice in dict.fromkeys([voice, "hi-IN-MadhurNeural", "en-IN-NeerjaNeural"]):
        try:
            words = asyncio.run(_edge_tts_stream(text, cand_voice, rate))
            dur = probe_duration_sec(VO_PATH)
            if VO_PATH.is_file() and dur >= 2.0:
                if len(words) < max(3, len(text.split()) // 3):
                    words = estimate_word_timestamps(text, dur)
                return {
                    "audio_file": str(VO_PATH.relative_to(ROOT_DIR)),
                    "provider": f"edge-tts:{cand_voice}",
                    "duration_sec": round(dur, 2),
                    "words": words,
                }
        except Exception as exc:
            print(f"[voice warn] edge-tts ({cand_voice}) failed: {exc}")
            time.sleep(0.5)

    # 2) Fallback: gTTS (HTTP, zero API key)
    try:
        from gtts import gTTS

        raw_mp3 = OUTPUT_DIR / "vo_raw.mp3"
        gTTS(text=text, lang="en", tld="co.in", slow=False).save(str(raw_mp3))
        subprocess.run(
            [
                _ffmpeg(), "-y", "-i", str(raw_mp3),
                "-af", "atempo=1.08,highpass=f=85,loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(VO_PATH),
            ],
            check=True,
            capture_output=True,
        )
        raw_mp3.unlink(missing_ok=True)
        dur = probe_duration_sec(VO_PATH) or 18.0
        return {
            "audio_file": str(VO_PATH.relative_to(ROOT_DIR)),
            "provider": "gtts:co.in",
            "duration_sec": round(dur, 2),
            "words": estimate_word_timestamps(text, dur),
        }
    except Exception as exc:
        print(f"[voice warn] gTTS fallback failed: {exc}")

    # 3) Offline timed bed fallback
    est_dur = max(16.5, min(26.0, len(text.split()) * 0.36))
    subprocess.run(
        [
            _ffmpeg(), "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
            "-t", f"{est_dur:.2f}", "-c:a", "libmp3lame", str(VO_PATH),
        ],
        check=True,
        capture_output=True,
    )
    return {
        "audio_file": str(VO_PATH.relative_to(ROOT_DIR)),
        "provider": "timed-bed",
        "duration_sec": round(est_dur, 2),
        "words": estimate_word_timestamps(text, est_dur),
    }


def _write_wav(path: Path, samples: list[float], sr: int = 44100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        for s in samples:
            v = max(-0.95, min(0.95, s))
            buf.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(bytes(buf))


def generate_foley_pack() -> dict[str, str]:
    """Synthesize authentic commercial location Foley WAV files."""
    sr = 44100
    FOLEY_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(101)

    # 1) Thermal printer buzz + paper tear (420ms)
    printer_path = FOLEY_DIR / "thermal_printer.wav"
    printer_samples = []
    n_pr = int(sr * 0.42)
    for i in range(n_pr):
        t = i / sr
        if t < 0.30:
            stepper = 0.25 * math.sin(2 * math.pi * 240 * t) + 0.12 * math.sin(2 * math.pi * 720 * t)
            grit = 0.08 * rng.uniform(-1, 1)
            printer_samples.append((stepper + grit) * math.sin(math.pi * (t / 0.30)))
        else:
            tear_t = t - 0.30
            printer_samples.append(0.32 * rng.uniform(-1, 1) * math.exp(-tear_t * 28.0))
    _write_wav(printer_path, printer_samples, sr)

    # 2) Subtle real phone notification chime (240ms)
    phone_path = FOLEY_DIR / "phone_notification.wav"
    phone_samples = []
    for i in range(int(sr * 0.24)):
        t = i / sr
        s = 0.26 * math.sin(2 * math.pi * 1046.5 * t) * math.exp(-t * 18.0)
        if t > 0.065:
            t2 = t - 0.065
            s += 0.28 * math.sin(2 * math.pi * 1396.9 * t2) * math.exp(-t2 * 16.0)
        phone_samples.append(s)
    _write_wav(phone_path, phone_samples, sr)

    # 3) Kitchen clatter transient (320ms)
    kitchen_path = FOLEY_DIR / "kitchen_clatter.wav"
    kitchen_samples = []
    for i in range(int(sr * 0.32)):
        t = i / sr
        clink = (
            0.28 * math.sin(2 * math.pi * 2180 * t) * math.exp(-t * 24.0)
            + 0.18 * math.sin(2 * math.pi * 3420 * t) * math.exp(-t * 32.0)
        )
        if 0.11 < t < 0.22:
            t2 = t - 0.11
            clink += 0.20 * math.sin(2 * math.pi * 1860 * t2) * math.exp(-t2 * 26.0)
        kitchen_samples.append(clink + 0.04 * rng.uniform(-1, 1) * math.exp(-t * 12.0))
    _write_wav(kitchen_path, kitchen_samples, sr)

    # 4) Mechanical keyboard / POS tap burst (280ms)
    typing_path = FOLEY_DIR / "keyboard_typing.wav"
    typing_samples = [0.0] * int(sr * 0.28)
    for tap_t in (0.02, 0.09, 0.17, 0.23):
        start_i = int(tap_t * sr)
        for j in range(int(0.025 * sr)):
            if start_i + j < len(typing_samples):
                tt = j / sr
                typing_samples[start_i + j] += (
                    0.30 * math.sin(2 * math.pi * 480 * tt) + 0.18 * rng.uniform(-1, 1)
                ) * math.exp(-tt * 140.0)
    _write_wav(typing_path, typing_samples, sr)

    # 5) Warm ambient room tone (2.0s loopable)
    room_path = FOLEY_DIR / "room_tone.wav"
    room_samples = []
    prev = 0.0
    for _ in range(sr * 2):
        prev = 0.96 * prev + 0.04 * rng.uniform(-1, 1)
        room_samples.append(prev * 0.08)
    _write_wav(room_path, room_samples, sr)

    return {
        "thermal_printer": str(printer_path.relative_to(ROOT_DIR)),
        "phone_notification": str(phone_path.relative_to(ROOT_DIR)),
        "kitchen_clatter": str(kitchen_path.relative_to(ROOT_DIR)),
        "keyboard_typing": str(typing_path.relative_to(ROOT_DIR)),
        "room_tone": str(room_path.relative_to(ROOT_DIR)),
    }


