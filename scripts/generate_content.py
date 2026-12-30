#!/usr/bin/env python3
"""
Generate daily Hinglish tech/GitHub repo script, scenes, caption, and hashtags
for @techhanu.io using the Gemini API.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output"
CONTENT_PATH = OUTPUT_DIR / "content.json"
CAPTION_PATH = OUTPUT_DIR / "caption.txt"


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


BUSINESS_TOPICS = [
    "Cafe mein peak-hour WhatsApp enquiries ka handoff",
    "Restaurant billing aur kitchen order status",
    "Clinic appointment reminders aur rescheduling",
    "Self-study library seat availability aur renewals",
    "Cafe repeat orders ka simple follow-up",
    "Restaurant closing report ka manual versus POS flow",
    "Clinic reception par missed calls ka follow-up",
    "Library membership expiry reminders",
    "Cafe order queue mein duplicate entry",
    "Restaurant takeaway status messages",
    "Clinic reception ki daily booking checklist",
    "Library front desk par seat allocation",
]


def build_prompt(candidates: list[str], custom_topic: str | None) -> str:
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    schema = {
        "topic": "Short specific business topic",
        "repo_name": "TechHanu",
        "repo_url": "",
        "hook": "Short spoken Hinglish question or observation",
        "script": "Start with the exact hook, then explain the workflow in natural Hinglish",
        "scenes": [
            {"label": "HOOK", "headline": "Short hook", "subtext": "One short line",
             "visual_type": "text", "steps": [], "duration_sec": 2},
            {"label": "PROBLEM", "headline": "Specific pain point", "subtext": "One short line",
             "visual_type": "checklist", "steps": ["First detail", "Second detail"], "duration_sec": 5},
            {"label": "FLOW", "headline": "How the workflow works", "subtext": "One short line",
             "visual_type": "whatsapp", "steps": ["Enquiry", "Welcome reply", "Staff handoff"], "duration_sec": 6},
            {"label": "CTA", "headline": "Comment or DM 'DEMO'", "subtext": "See the workflow",
             "visual_type": "text", "steps": [], "duration_sec": 2},
        ],
        "caption": "Short natural caption. Comment or DM 'DEMO'.",
        "hashtags": ["#TechHanu", "#WhatsAppAutomation", "#LocalBusiness"],
    }
    focus = custom_topic or "Choose one of these local-business ideas: " + json.dumps(candidates, ensure_ascii=False)
    return f"""You edit short Instagram Reels for TechHanu, serving Indian cafes,
restaurants, clinics and self-study libraries. Date {today}.
Focus: {focus}

Write natural Roman Hinglish as a shop owner might speak. Start with a specific
moment of friction in the first two seconds. Prefer a concrete question such as
'Rush hour mein enquiry miss hui?' over generic hype. Vary the sentence structure.
The script must start with the exact hook. Aim for 55-75 spoken words total.
Show one plausible WhatsApp or POS workflow and a clear human handoff where
relevant. Avoid invented results, guaranteed savings, medical claims, fake
testimonials, '10x', 'game changer', and unverified product capabilities.
If using numbers, label them as an illustrative example. Finish with
'Comment or DM DEMO' in speech and "Comment or DM 'DEMO'" in the caption.
Use four or five scenes with short headlines and one-line subtext. visual_type
must be text, whatsapp, pos or checklist. Steps are up to three short strings.
Return only JSON matching this example structure. Replace example text with
original content appropriate to the selected business.
{json.dumps(schema, ensure_ascii=False)}
"""


def call_gemini(api_key: str, model: str, prompt: str) -> dict[str, Any]:
    """Call Gemini generateContent REST API and parse the JSON response."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.7,
            "responseMimeType": "application/json",
        },
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    resp = None
    for attempt in range(1, 4):
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        if resp.ok:
            break
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < 3:
            wait_sec = 2 * attempt
            print(f"[warn] Gemini API returned {resp.status_code}; retrying in {wait_sec}s...")
            time.sleep(wait_sec)
            continue
        raise RuntimeError(f"Gemini API error ({resp.status_code}): {resp.text[:500]}")

    data = resp.json()
    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini returned no candidates: {json.dumps(data)[:400]}")

    parts = candidates[0].get("content", {}).get("parts", [])
    raw_text = "".join(part.get("text", "") for part in parts).strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.lower().startswith("json"):
            raw_text = raw_text[4:].strip()

    return json.loads(raw_text)


def build_dry_run_content(candidates: list[str], custom_topic: str | None) -> dict[str, Any]:
    """Deterministic sample for renderer testing, without a model call."""
    topic = custom_topic or "Cafe mein peak-hour WhatsApp enquiries ka handoff"
    hook = "Rush hour mein enquiry miss hui?"
    script = (
        hook + " Cafe mein jab sab orders le rahe hote hain, WhatsApp message reh jaata hai. "
        "Pehla reply automate karo, phir enquiry staff ko forward karo. "
        "Team inbox mein request dikhegi, aur koi uska follow-up le sakta hai. "
        "Apne cafe ka flow dekhna hai? Comment or DM DEMO."
    )
    return {
        "topic": topic, "repo_name": "TechHanu", "repo_url": "",
        "hook": hook, "script": script,
        "scenes": [
            {"label": "HOOK", "headline": hook, "subtext": "Cafe owners, ye dekho.",
             "visual_type": "text", "steps": [], "duration_sec": 2},
            {"label": "PROBLEM", "headline": "Busy counter, missed message",
             "subtext": "Orders ke beech enquiry reh sakti hai.",
             "visual_type": "checklist", "steps": ["Counter busy", "Message pending"], "duration_sec": 5},
            {"label": "FLOW", "headline": "Reply karo, route karo",
             "subtext": "Staff ko next step milta hai.",
             "visual_type": "whatsapp", "steps": ["Customer enquiry", "Welcome reply", "Staff handoff"], "duration_sec": 7},
            {"label": "CTA", "headline": "Comment or DM 'DEMO'", "subtext": "See the workflow.",
             "visual_type": "text", "steps": [], "duration_sec": 2},
        ],
        "caption": "Busy cafe mein enquiry track karna easy banayein. Comment or DM 'DEMO'.",
        "hashtags": ["#TechHanu", "#CafeBusiness", "#WhatsAppAutomation"],
    }


def validate_content(content: dict[str, Any]) -> None:
    for key in ("topic", "hook", "script", "caption"):
        if not isinstance(content.get(key), str) or not content[key].strip():
            raise ValueError(f"Missing content field: {key}")
    if not content["script"].casefold().startswith(content["hook"].casefold()):
        raise ValueError("Script must start with the exact hook")
    scenes = content.get("scenes")
    if not isinstance(scenes, list) or not 2 <= len(scenes) <= 6:
        raise ValueError("Expected 2-6 scenes")
    for scene in scenes:
        if not isinstance(scene, dict) or not all(isinstance(scene.get(k), str) for k in ("label", "headline", "subtext")):
            raise ValueError("Invalid scene")
        steps = scene.get("steps", [])
        if not isinstance(steps, list) or len(steps) > 3 or not all(isinstance(x, str) and len(x) <= 60 for x in steps):
            raise ValueError("Invalid scene steps")
    tags = content.get("hashtags")
    if not isinstance(tags, list) or not 1 <= len(tags) <= 5 or not all(isinstance(x, str) and x.startswith("#") for x in tags):
        raise ValueError("Expected 1-5 hashtags")


def main() -> int:
    load_dotenv(ROOT_DIR / ".env")

    parser = argparse.ArgumentParser(description="Generate daily Instagram content via Gemini API.")
    parser.add_argument("--topic", help="Optional custom tech topic or repo override")
    parser.add_argument("--dry-run", action="store_true", help="Generate sample JSON without calling Gemini API")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    candidates = BUSINESS_TOPICS

    if args.dry_run:
        print("[dry-run] Skipping Gemini API call and writing sample content.json")
        content = build_dry_run_content(candidates, args.topic)
    else:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            print("[error] GEMINI_API_KEY environment variable is required.", file=sys.stderr)
            return 1
        model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
        print(f"[gemini] Generating Hinglish Reel script using model '{model}'...")
        prompt = build_prompt(candidates, args.topic)
        for attempt in range(3):
            content = call_gemini(api_key, model, prompt)
            try:
                validate_content(content)
                break
            except ValueError:
                if attempt == 2:
                    raise
                prompt += "\nThe previous response failed validation. Follow the JSON schema and exact hook rule."

    validate_content(content)
    hashtags = content.get("hashtags") or []
    hashtag_str = " ".join(hashtags) if isinstance(hashtags, list) else str(hashtags)
    full_caption = f"{content.get('caption', '').strip()}\n\n{hashtag_str}".strip()
    content["full_caption"] = full_caption
    content["generated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()

    CONTENT_PATH.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    CAPTION_PATH.write_text(full_caption, encoding="utf-8")

    print(f"[ok] Topic selected: {content.get('topic')}")
    print(f"[ok] Saved {CONTENT_PATH.relative_to(ROOT_DIR)} and {CAPTION_PATH.relative_to(ROOT_DIR)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
