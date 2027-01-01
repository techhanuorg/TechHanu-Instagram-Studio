"""Shared utilities, brand guardrails, Gemini client, and content_registry.json helpers."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT_DIR / "content_registry.json"
OUTPUT_DIR = ROOT_DIR / "output"

IST_OFFSET = dt.timezone(dt.timedelta(hours=5, minutes=30))

TECHHANU_SERVICES = [
    {
        "service_id": "whatsapp_ai_bots",
        "name": "Custom WhatsApp Automation Systems & AI Bots",
        "target_industries": ["Cafes", "Restaurants", "Clinics", "Salons", "Coaching", "Retail"],
        "ui_showcase_type": "whatsapp_flow",
        "real_locations": [
            "Busy Indian cafe counter during evening rush with espresso machine steam and phone notifications",
            "Small business owner checking WhatsApp orders on phone inside a bustling shop office",
        ],
    },
    {
        "service_id": "crm_erp_platforms",
        "name": "Customizable CRM & ERP Platforms",
        "target_industries": ["Multi-branch Retail", "Distributors", "Service Agencies", "Manufacturing"],
        "ui_showcase_type": "crm_erp_dashboard",
        "real_locations": [
            "Indian SME operations desk with laptop dashboard, invoices, and warehouse ledger",
            "Founder reviewing live branch revenue and staff follow-ups in a modern Indian office",
        ],
    },
    {
        "service_id": "restaurant_cafe_pos",
        "name": "Restaurant & Cafe POS Systems (KDS, QR Menus, Thermal Printing)",
        "target_industries": ["Family Restaurants", "Cafes", "Cloud Kitchens", "Bakeries", "QSR"],
        "ui_showcase_type": "pos_kds_thermal",
        "real_locations": [
            "Indian restaurant kitchen pass with stainless steel pans, steam, and KDS order screen",
            "Cashier desk with 80mm thermal receipt printer buzzing out a crisp KOT bill",
        ],
    },
    {
        "service_id": "hospital_clinic_automation",
        "name": "Hospital & Clinic Automation Systems",
        "target_industries": ["Dental Clinics", "OPD Hospitals", "Diagnostic Labs", "Eye Clinics"],
        "ui_showcase_type": "clinic_queue_bot",
        "real_locations": [
            "Clean Indian clinic reception desk with patients checking token display and appointment SMS",
            "Doctor consultation desk with digital patient history and automated WhatsApp follow-up",
        ],
    },
    {
        "service_id": "growth_ads_review_funnels",
        "name": "Digital Marketing, Paid Ads & Automated Review/Growth Funnels",
        "target_industries": ["Local Hospitality", "Clinics", "Gyms", "Banquet Lawns", "Salons"],
        "ui_showcase_type": "growth_review_funnel",
        "real_locations": [
            "Restaurant table tent QR scan leading to instant 5-star Google review & repeat offer",
            "Local business storefront with steady walk-in footfall and live Meta Ads lead alerts",
        ],
    },
]

BANNED_AI_PHRASES = [
    "in today's fast-paced digital world",
    "in today's digital era",
    "game-changer",
    "game changer",
    "unlock your potential",
    "revolutionize",
    "skyrocket",
    "unleash",
    "delve",
    "tapestry",
    "elevate your",
    "buckle up",
    "here's the secret",
    "seamless synergy",
    "cutting-edge",
    "next-level",
    "future is here",
    "hustle hard",
    "dream big",
    "motivational",
]

BANNED_VISUAL_MOTIFS = [
    "neon cyan",
    "neon purple",
    "cyberpunk",
    "hologram",
    "floating sci-fi",
    "glowing matrix",
    "futuristic robot",
    "laser grid",
    "synthwave",
    "plastic 3d",
]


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


def now_ist() -> dt.datetime:
    return dt.datetime.now(IST_OFFSET)


def load_registry() -> dict[str, Any]:
    if REGISTRY_PATH.is_file():
        return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return {
        "brand": "TechHanu (@techhanu.io)",
        "used_topic_keys": [],
        "used_hooks": [],
        "used_script_hashes": [],
        "used_shot_sequences": [],
        "used_broll_urls": [],
        "daily_counters": {"reel": 0, "feed_post": 0, "story": 0},
        "pending_retry_queue": [],
        "publish_history": [],
    }


def save_registry(registry: dict[str, Any]) -> None:
    REGISTRY_PATH.write_text(
        json.dumps(registry, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9\u0900-\u097F\s]", "", text.lower())).strip()


def sha256_norm(text: str) -> str:
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()[:16]


def call_gemini_json(
    prompt: str,
    *,
    temperature: float = 0.65,
    dry_run: bool = False,
) -> dict[str, Any] | None:
    """Call Gemini REST API expecting strict JSON output; returns None if offline/dry-run."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if dry_run or not api_key:
        return None

    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
        },
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}

    for attempt in range(1, 4):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=45)
            if resp.ok:
                data = resp.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    return None
                parts = candidates[0].get("content", {}).get("parts", [])
                raw_text = "".join(p.get("text", "") for p in parts).strip()
                if raw_text.startswith("```"):
                    raw_text = raw_text.strip("`")
                    if raw_text.lower().startswith("json"):
                        raw_text = raw_text[4:].strip()
                return json.loads(raw_text)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 * attempt)
                continue
            print(f"[gemini warn] HTTP {resp.status_code}: {resp.text[:250]}")
            return None
        except Exception as exc:
            if attempt < 3:
                time.sleep(2 * attempt)
                continue
            print(f"[gemini warn] Exception: {exc}")
            return None
    return None
