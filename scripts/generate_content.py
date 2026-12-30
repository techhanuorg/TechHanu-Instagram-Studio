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


def fetch_trending_github_repos(limit: int = 8) -> list[dict[str, Any]]:
    """Fetch recently created high-star GitHub repositories as topic candidates."""
    since_date = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)).strftime("%Y-%m-%d")
    url = "https://api.github.com/search/repositories"
    params = {
        "q": f"created:>{since_date} stars:>50",
        "sort": "stars",
        "order": "desc",
        "per_page": limit,
    }
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "TechHanu-Instagram-Studio"}
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if gh_token:
        headers["Authorization"] = f"Bearer {gh_token}"

    try:
        resp = requests.get(url, params=params, headers=headers, timeout=15)
        resp.raise_for_status()
        items = resp.json().get("items", [])
        return [
            {
                "full_name": item.get("full_name", ""),
                "description": item.get("description") or "Trending developer repository",
                "stars": item.get("stargazers_count", 0),
                "language": item.get("language") or "Multi-language",
                "html_url": item.get("html_url", ""),
            }
            for item in items
            if item.get("full_name")
        ]
    except Exception as exc:
        print(f"[warn] GitHub trending fetch failed ({exc}); using curated fallback topics.")
        return [
            {
                "full_name": "astral-sh/uv",
                "description": "An extremely fast Python package and project manager, written in Rust.",
                "stars": 45000,
                "language": "Rust",
                "html_url": "https://github.com/astral-sh/uv",
            },
            {
                "full_name": "microsoft/markitdown",
                "description": "Python tool for converting files and office documents to Markdown.",
                "stars": 38000,
                "language": "Python",
                "html_url": "https://github.com/microsoft/markitdown",
            },
        ]


def build_prompt(candidates: list[dict[str, Any]], custom_topic: str | None) -> str:
    """Construct the structured JSON generation prompt for Gemini."""
    today_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    candidates_json = json.dumps(candidates, indent=2)
    topic_instruction = (
        f'Focus specifically on this topic: "{custom_topic}".'
        if custom_topic
        else "Pick ONE high-impact repo or developer trick from the candidates below that Indian developers & tech enthusiasts will love."
    )

    return f"""You are the creative director for Instagram tech creator @techhanu.io.
Today's date is {today_str}.
{topic_instruction}

Candidate trending repos:
{candidates_json}

Return ONLY valid JSON with this exact schema:
{{
  "topic": "Short punchy title (max 6 words)",
  "repo_name": "owner/repo or Tech Trick",
  "repo_url": "https://github.com/...",
  "hook": "Punchy Hinglish hook for first 3 seconds (max 10 words)",
  "script": "Crisp spoken Hinglish voiceover script (65-95 words, energetic, clear, no emojis, easy for TTS)",
  "scenes": [
    {{
      "label": "HOOK",
      "headline": "Short big on-screen title (max 6 words)",
      "subtext": "Supporting 1-line explanation",
      "code": "short command or snippet (optional, max 48 chars)",
      "duration_sec": 5
    }},
    {{
      "label": "PROBLEM",
      "headline": "...",
      "subtext": "...",
      "code": "...",
      "duration_sec": 7
    }},
    {{
      "label": "SOLUTION",
      "headline": "...",
      "subtext": "...",
      "code": "...",
      "duration_sec": 9
    }},
    {{
      "label": "CTA",
      "headline": "Follow @techhanu.io",
      "subtext": "Comment REPO for the link!",
      "code": "git clone ...",
      "duration_sec": 5
    }}
  ],
  "caption": "Engaging Instagram caption in Hinglish + English (3-5 short lines with CTA to follow @techhanu.io)",
  "hashtags": ["#techhanu", "#coding", "#github", "#developers", "#aitools", "#techreels", "#indiatech", "#programming"]
}}"""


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


def build_dry_run_content(candidates: list[dict[str, Any]], custom_topic: str | None) -> dict[str, Any]:
    """Return deterministic sample content when running in --dry-run mode without API calls."""
    picked = random.choice(candidates)
    repo_name = custom_topic or picked["full_name"]
    repo_url = picked.get("html_url") or "https://github.com/techhanuorg/TechHanu-Instagram-Studio"
    return {
        "topic": f"Hidden GitHub Gem: {repo_name.split('/')[-1]}",
        "repo_name": repo_name,
        "repo_url": repo_url,
        "hook": "Ye GitHub tool aapka 2 ghante bachayega!",
        "script": (
            f"Agar aap abhi bhi manual setup me time waste kar rahe ho, toh {repo_name} zaroor try karo. "
            "Ye open source tool seconds me workflows automate kar deta hai aur setup bilkul zero friction hai. "
            "Bas repo clone karo, ek command run karo, aur kaam done. "
            "Aise hi daily tech aur AI drops ke liye techhanu.io ko follow kar lo aur comment me REPO likho."
        ),
        "scenes": [
            {
                "label": "HOOK",
                "headline": "Stop Wasting Dev Time!",
                "subtext": f"Meet {repo_name}",
                "code": f"gh repo clone {repo_name}",
                "duration_sec": 5,
            },
            {
                "label": "PROBLEM",
                "headline": "Manual Workflows = Slow",
                "subtext": "Repetitive setup kills productivity",
                "code": "# old slow manual steps...",
                "duration_sec": 7,
            },
            {
                "label": "SOLUTION",
                "headline": "1-Command Automation",
                "subtext": picked.get("description", "Fast open-source developer automation")[:60],
                "code": "npx techhanu-studio run",
                "duration_sec": 9,
            },
            {
                "label": "CTA",
                "headline": "Follow @techhanu.io",
                "subtext": "Comment REPO for direct link!",
                "code": "github.com/techhanuorg",
                "duration_sec": 5,
            },
        ],
        "caption": (
            f"Developers, ye open-source gem miss mat karna: {repo_name}!\n\n"
            "Setup fast hai, workflow clean hai, aur productivity straight 10x.\n"
            "Comment 'REPO' and I will DM you the direct link.\n"
            "Follow @techhanu.io for daily GitHub & AI tools!"
        ),
        "hashtags": [
            "#techhanu",
            "#github",
            "#coding",
            "#programming",
            "#aitools",
            "#webdevelopment",
            "#techreels",
            "#indiatech",
        ],
    }


def main() -> int:
    load_dotenv(ROOT_DIR / ".env")

    parser = argparse.ArgumentParser(description="Generate daily Instagram content via Gemini API.")
    parser.add_argument("--topic", help="Optional custom tech topic or repo override")
    parser.add_argument("--dry-run", action="store_true", help="Generate sample JSON without calling Gemini API")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    candidates = fetch_trending_github_repos()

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
        content = call_gemini(api_key, model, prompt)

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
