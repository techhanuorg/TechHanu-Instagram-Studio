#!/usr/bin/env python3
"""
pipeline.py — End-to-end zero-server autonomous pipeline for @techhanu.io.

Flow:
1. Pick next unused topic from catalog_365.json using state.json (or --topic override).
2. Alternate between 9:16 Vaibhav Sisinty-style Reels (Remotion) and 4:5 Editorial Carousels (Playwright).
3. Generate Hinglish script, pacing beats, custom B-roll payload, carousel slides, caption & hashtags via Gemini API.
4. Run prepare_media.py (ElevenLabs clone / edge-tts fallback + word timestamps + SFX + HeyGen / 2.5D fallback).
5. Render output/reel.mp4 (Remotion primary, Playwright fallback) or output/carousel_*.png (Playwright 4:5).
6. Update state.json (skipped in --dry-run unless --commit-state is passed).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent
CATALOG_PATH = ROOT_DIR / "catalog_365.json"
STATE_PATH = ROOT_DIR / "state.json"
OUTPUT_DIR = ROOT_DIR / "output"
CONTENT_PATH = OUTPUT_DIR / "content.json"
CAPTION_PATH = OUTPUT_DIR / "caption.txt"
MANIFEST_PATH = OUTPUT_DIR / "media_manifest.json"
TIMESTAMPS_PATH = OUTPUT_DIR / "word_timestamps.json"
REMOTION_PROPS_PATH = OUTPUT_DIR / "remotion-props.json"
RENDER_META_PATH = OUTPUT_DIR / "render_result.json"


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


def load_state() -> dict[str, Any]:
    if STATE_PATH.is_file():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return {"day_index": 0, "used_topic_ids": [], "last_format": "carousel", "last_run_at": None, "history": []}


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def pick_topic(state: dict[str, Any], custom_topic: str | None) -> dict[str, Any]:
    if custom_topic and custom_topic.strip():
        return {
            "id": 0,
            "vertical": "Local Indian Business",
            "feature": custom_topic.strip(),
            "angle": "Custom Drop",
            "broll_theme": "whatsapp_chat",
            "title": custom_topic.strip(),
            "brief": f"Show how TechHanu AI, WhatsApp automation & POS solves: {custom_topic.strip()}",
        }

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    used = set(state.get("used_topic_ids") or [])
    for item in catalog:
        if item["id"] not in used:
            return item

    # Reset cycle if all 365 topics are completed
    state["used_topic_ids"] = []
    return catalog[0]


def resolve_format(requested: str, state: dict[str, Any]) -> str:
    req = (requested or "auto").lower().strip()
    if req in ("reel", "reels"):
        return "reel"
    if req in ("carousel", "post", "image"):
        return "carousel"
    last_fmt = (state.get("last_format") or "carousel").lower()
    return "reel" if last_fmt != "reel" else "carousel"


def build_gemini_prompt(topic_obj: dict[str, Any]) -> str:
    return f"""You are the viral content strategist & video director for @techhanu.io (TechHanu — AI, WhatsApp Automation & Smart POS Agency for local Indian businesses like cafes, restaurants, gyms, clinics, salons, kirana & coaching centers).

Topic: {topic_obj['title']}
Business Vertical: {topic_obj['vertical']}
Core Feature: {topic_obj['feature']}
Angle: {topic_obj['angle']}
Brief: {topic_obj['brief']}

Write content in crisp, energetic, conversational HINGLISH (Roman Hindi + natural English business terms, NO Devanagari, NO emojis inside 'script' so TTS reads cleanly).
Style reference: Vaibhav Sisinty / GrowthSchool — punchy hook in first 2.5 seconds, real ₹ numbers, fast pacing, zero fluff, CTA: "Comment or DM DEMO".

Return ONLY valid JSON matching this exact schema:
{{
  "topic": "Short punchy reel title (max 6 words)",
  "vertical": "{topic_obj['vertical']}",
  "hook": "Scroll-stopping Hinglish hook (max 9 words)",
  "script": "Energetic spoken Hinglish voiceover script (70-95 words, clear punctuation, no emojis, ends with Comment or DM DEMO)",
  "cta_keyword": "DEMO",
  "beats": [
    {{
      "label": "HOOK",
      "headline": "Short big headline (max 5 words)",
      "broll_kind": "founder_focus",
      "weight": 0.14
    }},
    {{
      "label": "WHATSAPP AI",
      "headline": "2-Sec Hinglish Order Bot",
      "broll_kind": "whatsapp_chat",
      "weight": 0.25
    }},
    {{
      "label": "SMART POS",
      "headline": "3-Tap Billing + KOT",
      "broll_kind": "pos_billing",
      "weight": 0.24
    }},
    {{
      "label": "RECEIPT FLOW",
      "headline": "Zero-Leakage GST Bill",
      "broll_kind": "thermal_receipt",
      "weight": 0.18
    }},
    {{
      "label": "ROI PROOF",
      "headline": "Extra Monthly Profit",
      "broll_kind": "roi_chart",
      "weight": 0.19
    }}
  ],
  "broll_data": {{
    "business_name": "Realistic Indian local business name for this vertical",
    "customer_msg": "Realistic Hinglish WhatsApp message from a customer",
    "bot_reply": "Smart TechHanu AI reply with price/slot/KOT confirmation",
    "order_items": [
      {{"name": "Item 1", "qty": 2, "price": 240}},
      {{"name": "Item 2", "qty": 1, "price": 180}},
      {{"name": "GST (5%)", "qty": 1, "price": 21}}
    ],
    "total_inr": 441,
    "roi_before_label": "Manual Register / Missed Calls",
    "roi_after_label": "TechHanu AI + WhatsApp + POS",
    "roi_gain_text": "+₹55,000 / mo saved"
  }},
  "carousel_slides": [
    {{
      "eyebrow": "PROBLEM",
      "headline": "Slide 1 bold hook headline",
      "body": "2-line Hinglish problem breakdown with ₹ leakage",
      "highlight_box": "Short stat or wake-up call"
    }},
    {{
      "eyebrow": "AUTOMATION SYSTEM",
      "headline": "Slide 2 solution headline",
      "body": "How WhatsApp AI + Smart POS automates it in 24 hours",
      "highlight_box": "Key result metric"
    }},
    {{
      "eyebrow": "TRY IT LIVE",
      "headline": "Want This For Your Business?",
      "body": "Zero tech headache. Full setup by TechHanu team.",
      "highlight_box": "Comment or DM 'DEMO'"
    }}
  ],
  "caption": "High-converting Hinglish Instagram caption (3-4 short lines + Comment/DM 'DEMO' CTA for @techhanu.io)",
  "hashtags": ["#techhanu", "#whatsappautomation", "#possystem", "#indianbusiness", "#smallbusinessindia", "#aiautomation", "#businessgrowth", "#digitalindia"]
}}"""


def call_gemini(api_key: str, model: str, prompt: str) -> dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.72, "responseMimeType": "application/json"},
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}

    resp = None
    for attempt in range(1, 4):
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        if resp.ok:
            break
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < 3:
            wait_sec = 2 * attempt
            print(f"[warn] Gemini API {resp.status_code}; retrying in {wait_sec}s...")
            time.sleep(wait_sec)
            continue
        raise RuntimeError(f"Gemini API error ({resp.status_code}): {resp.text[:500]}")

    data = resp.json()
    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini returned no candidates: {json.dumps(data)[:400]}")
    parts = candidates[0].get("content", {}).get("parts", [])
    raw_text = "".join(p.get("text", "") for p in parts).strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.lower().startswith("json"):
            raw_text = raw_text[4:].strip()
    return json.loads(raw_text)


def build_fallback_content(topic_obj: dict[str, Any]) -> dict[str, Any]:
    vert = topic_obj["vertical"]
    feat = topic_obj["feature"]
    return {
        "topic": f"{feat[:34]}",
        "vertical": vert,
        "hook": f"{vert} me daily ₹2,000 leakage kaise rokein?",
        "script": (
            f"Agar aap ek {vert} chalate ho aur abhi bhi orders ya billing manually handle kar rahe ho, "
            f"toh aap har mahine kam se kam tees hazaar rupaye ka nuksan kar rahe ho. "
            f"TechHanu ke {feat} system se aapka customer seedha WhatsApp par Hinglish me message karta hai, "
            f"AI do second me reply aur UPI link bhejta hai, aur kitchen ya counter par instant bill print ho jata hai. "
            f"Zero mistake, zero commission, aur owner ko phone par live profit dikhta hai. "
            f"Apne business ke liye live setup dekhne ke liye comment ya DM me DEMO likho."
        ),
        "cta_keyword": "DEMO",
        "beats": [
            {"label": "HOOK", "headline": f"Stop {vert} Leakage!", "broll_kind": "founder_focus", "weight": 0.14},
            {"label": "WHATSAPP AI", "headline": "2-Sec Hinglish Reply Bot", "broll_kind": "whatsapp_chat", "weight": 0.25},
            {"label": "SMART POS", "headline": "3-Tap Billing + KOT", "broll_kind": "pos_billing", "weight": 0.24},
            {"label": "THERMAL FLOW", "headline": "80mm GST Receipt Sync", "broll_kind": "thermal_receipt", "weight": 0.18},
            {"label": "ROI PROOF", "headline": "+₹55,000/mo Saved", "broll_kind": "roi_chart", "weight": 0.19},
        ],
        "broll_data": {
            "business_name": f"Royal {vert.split('&')[0].strip()} Hub",
            "customer_msg": "Bhaiya jaldi se 2 combo aur bill WhatsApp pe bhej do!",
            "bot_reply": "Order Confirmed ✅ KOT #108 ready! Total ₹480 • UPI link attached.",
            "order_items": [
                {"name": "Signature Combo", "qty": 2, "price": 360},
                {"name": "Add-On Special", "qty": 1, "price": 98},
                {"name": "GST (5%)", "qty": 1, "price": 22},
            ],
            "total_inr": 480,
            "roi_before_label": "Manual Register + Missed Calls",
            "roi_after_label": "TechHanu AI + WhatsApp + POS",
            "roi_gain_text": "+₹55,000 / mo profit",
        },
        "carousel_slides": [
            {
                "eyebrow": f"{vert.upper()} REALITY",
                "headline": "Manual Billing = Silent Profit Loss",
                "body": "Peak rush me missed WhatsApp chats aur register mistakes se ₹30,000+/month leak hota hai.",
                "highlight_box": "⚠️ 34% Walk-In Leads Never Follow Up",
            },
            {
                "eyebrow": "TECHHANU STACK",
                "headline": f"{feat}",
                "body": "2-second Hinglish WhatsApp AI + 3-tap Thermal POS + Live Owner Profit Alerts.",
                "highlight_box": "⚡ Live in 24 Hours • Zero Commission",
            },
            {
                "eyebrow": "FREE LIVE WALKTHROUGH",
                "headline": "Upgrade Your Business Today",
                "body": "Cafes, Restaurants, Gyms, Clinics & Retail Stores across India trust TechHanu.",
                "highlight_box": "💬 Comment or DM 'DEMO'",
            },
        ],
        "caption": (
            f"{vert} owners, manual billing aur missed WhatsApp inquiries band karo!\n\n"
            f"TechHanu ka {feat} system 24 ghante me live ho jata hai — zero commission, full automation.\n"
            "Comment ya DM me 'DEMO' likho, main aapko live setup dikhata hoon.\n"
            "Follow @techhanu.io for daily Indian business automation drops!"
        ),
        "hashtags": [
            "#techhanu",
            "#whatsappautomation",
            "#possystem",
            "#indianbusiness",
            "#smallbusinessindia",
            "#aiautomation",
            "#businessgrowth",
            "#digitalindia",
        ],
    }


def build_remotion_props(content: dict[str, Any], manifest: dict[str, Any], words: list[dict[str, Any]]) -> dict[str, Any]:
    duration = float(manifest.get("audio_duration_sec") or 24.0)
    raw_beats = content.get("beats") or []
    if not raw_beats:
        raw_beats = [
            {"label": "HOOK", "headline": content.get("hook", ""), "broll_kind": "founder_focus", "weight": 0.16},
            {"label": "WHATSAPP AI", "headline": "WhatsApp AI Bot", "broll_kind": "whatsapp_chat", "weight": 0.28},
            {"label": "SMART POS", "headline": "3-Tap POS Billing", "broll_kind": "pos_billing", "weight": 0.28},
            {"label": "ROI PROOF", "headline": "Monthly Profit Boost", "broll_kind": "roi_chart", "weight": 0.28},
        ]

    total_weight = sum(float(b.get("weight", 0.2)) for b in raw_beats) or 1.0
    cursor = 0.0
    timed_beats = []
    for idx, b in enumerate(raw_beats):
        w = float(b.get("weight", 0.2)) / total_weight
        seg_len = duration * w
        start_sec = round(cursor, 2)
        end_sec = round(duration if idx == len(raw_beats) - 1 else cursor + seg_len, 2)
        cursor += seg_len
        timed_beats.append({
            "label": b.get("label", f"BEAT {idx + 1}"),
            "headline": b.get("headline", content.get("topic", "")),
            "broll_kind": b.get("broll_kind", "whatsapp_chat"),
            "start_sec": start_sec,
            "end_sec": end_sec,
        })

    return {
        "topic": content.get("topic", "TechHanu Automation"),
        "vertical": content.get("vertical", "Local Indian Business"),
        "hook": content.get("hook", ""),
        "cta_keyword": content.get("cta_keyword", "DEMO"),
        "avatarMode": "heygen" if manifest.get("has_heygen_clip") else "fallback_founder",
        "hasHeygenClip": bool(manifest.get("has_heygen_clip")),
        "hasFounderVideo": bool(manifest.get("has_founder_video")),
        "hasFounderPhoto": bool(manifest.get("has_founder_photo")),
        "hasBlenderBg": bool(manifest.get("has_blender_bg")),
        "hasAudio": True,
        "hasSfx": True,
        "audioDurationSec": round(duration, 2),
        "words": words,
        "beats": timed_beats,
        "brollData": content.get("broll_data") or {},
    }


def render_reel(skip_render: bool) -> Path:
    reel_path = OUTPUT_DIR / "reel.mp4"
    if skip_render:
        print("[dry-run] Skipping heavy Remotion video render (--skip-render).")
        return reel_path

    remotion_dir = ROOT_DIR / "remotion"
    npx_bin = shutil.which("npx")
    if npx_bin and (remotion_dir / "node_modules" / "@remotion").exists():
        print("[render] Rendering Vaibhav Sisinty-style 9:16 Reel via Remotion...")
        cmd = [
            npx_bin,
            "remotion",
            "render",
            "src/index.ts",
            "TechReel",
            "../output/reel.mp4",
            f"--props={REMOTION_PROPS_PATH}",
        ]
        subprocess.run(cmd, cwd=remotion_dir, check=True)
        return reel_path

    print("[warn] Remotion dependencies not installed locally; falling back to Playwright 9:16 renderer.")
    subprocess.run(["node", "renderers/playwright/render_reel.mjs"], cwd=ROOT_DIR, check=True)
    return reel_path


def render_carousel(skip_render: bool) -> list[Path]:
    if skip_render:
        print("[dry-run] Skipping Playwright 4:5 carousel render (--skip-render).")
        return []
    print("[render] Rendering 4:5 (1080x1350) editorial Carousel via Playwright...")
    subprocess.run(["node", "renderers/playwright/render_carousel.mjs"], cwd=ROOT_DIR, check=True)
    return sorted(OUTPUT_DIR.glob("carousel_*.png"))


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="TechHanu autonomous daily content & video pipeline.")
    parser.add_argument("--format", default="auto", choices=["auto", "reel", "carousel"], help="Post format")
    parser.add_argument("--topic", default="", help="Optional custom topic override")
    parser.add_argument("--dry-run", action="store_true", help="Run safely without paid APIs or mutating state.json")
    parser.add_argument("--skip-render", action="store_true", help="Validate scripts & prompts without rendering MP4/PNG")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    state = load_state()
    topic_obj = pick_topic(state, args.topic)
    chosen_format = resolve_format(args.format, state)
    print(f"[pipeline] Day #{state.get('day_index', 0) + 1} | Format: {chosen_format.upper()} | Topic: {topic_obj['title']}")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    if api_key and not args.dry_run:
        print(f"[gemini] Generating Hinglish script & B-roll data ({model})...")
        content = call_gemini(api_key, model, build_gemini_prompt(topic_obj))
    else:
        print("[pipeline] Using deterministic local template (dry-run or missing GEMINI_API_KEY).")
        content = build_fallback_content(topic_obj)

    hashtags = content.get("hashtags") or []
    hashtag_str = " ".join(hashtags) if isinstance(hashtags, list) else str(hashtags)
    full_caption = f"{content.get('caption', '').strip()}\n\n{hashtag_str}".strip()
    content["full_caption"] = full_caption
    content["catalog_topic_id"] = topic_obj["id"]
    content["chosen_format"] = chosen_format
    content["generated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()

    CONTENT_PATH.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    CAPTION_PATH.write_text(full_caption, encoding="utf-8")

    artifacts: list[str] = []
    if chosen_format == "reel":
        prep_cmd = [sys.executable, str(ROOT_DIR / "prepare_media.py")]
        if args.dry_run:
            prep_cmd.append("--dry-run")
        subprocess.run(prep_cmd, cwd=ROOT_DIR, check=True)

        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        words = json.loads(TIMESTAMPS_PATH.read_text(encoding="utf-8"))
        props = build_remotion_props(content, manifest, words)
        REMOTION_PROPS_PATH.write_text(json.dumps(props, indent=2, ensure_ascii=False), encoding="utf-8")
        reel_file = render_reel(args.skip_render)
        if reel_file.is_file():
            artifacts.append(str(reel_file.relative_to(ROOT_DIR)))
    else:
        slides = render_carousel(args.skip_render)
        artifacts = [str(p.relative_to(ROOT_DIR)) for p in slides]

    render_result = {
        "format": chosen_format,
        "topic_id": topic_obj["id"],
        "topic": content.get("topic"),
        "artifacts": artifacts,
        "caption_file": str(CAPTION_PATH.relative_to(ROOT_DIR)),
        "dry_run": args.dry_run,
    }
    RENDER_META_PATH.write_text(json.dumps(render_result, indent=2, ensure_ascii=False), encoding="utf-8")

    if not args.dry_run:
        if topic_obj["id"] and topic_obj["id"] not in state.get("used_topic_ids", []):
            state.setdefault("used_topic_ids", []).append(topic_obj["id"])
        state["day_index"] = int(state.get("day_index", 0)) + 1
        state["last_format"] = chosen_format
        state["last_run_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        history = state.get("history") or []
        history.append({
            "day": state["day_index"],
            "topic_id": topic_obj["id"],
            "title": topic_obj["title"],
            "format": chosen_format,
            "at": state["last_run_at"],
        })
        state["history"] = history[-60:]
        save_state(state)
        print("[ok] Updated state.json")
    else:
        print("[dry-run] Left state.json untouched.")

    print(f"[ok] Pipeline complete: {json.dumps(render_result)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
