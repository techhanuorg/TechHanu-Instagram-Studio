#!/usr/bin/env python3
"""
publisher.py — Autonomous GitHub Releases asset staging + Instagram Graph API publisher.

Supports:
- Reels (9:16 MP4)
- Editorial Image Post (4:5 PNG)
- Multi-slide Carousel (4:5 PNGs)
- --dry-run flag to inspect payloads without creating releases or posting to Instagram.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT_DIR / "output"
CAPTION_PATH = OUTPUT_DIR / "caption.txt"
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


def mask_secret(val: str) -> str:
    if not val or len(val) <= 8:
        return "***"
    return f"{val[:4]}...{val[-4:]}"


def resolve_graph_base_url(access_token: str) -> str:
    explicit = os.environ.get("INSTAGRAM_GRAPH_BASE_URL", "").strip().rstrip("/")
    if explicit:
        return explicit
    version = os.environ.get("INSTAGRAM_GRAPH_API_VERSION", "v21.0").strip() or "v21.0"
    host = "graph.facebook.com" if access_token.startswith("EAA") else "graph.instagram.com"
    return f"https://{host}/{version}"


def resolve_ig_account_id(dry_run: bool) -> str:
    ig_id = (
        os.environ.get("INSTAGRAM_ACCOUNT_ID", "").strip()
        or os.environ.get("IG_USER_ID", "").strip()
    )
    if ig_id:
        return ig_id
    if dry_run:
        return "DRY_RUN_IG_ACCOUNT_ID"
    raise RuntimeError("Missing INSTAGRAM_ACCOUNT_ID (or IG_USER_ID) environment variable.")


def upload_to_github_release(files: list[Path], repo: str, token: str) -> list[str]:
    """Create a dated GitHub Release and upload media assets so Instagram gets public HTTPS URLs."""
    tag = f"media-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    rel_resp = requests.post(
        f"https://api.github.com/repos/{repo}/releases",
        headers=headers,
        json={
            "tag_name": tag,
            "name": f"TechHanu Auto-Media {tag}",
            "body": "Automated media staging release for Instagram Graph API publish.",
            "draft": False,
            "prerelease": True,
        },
        timeout=30,
    )
    if not rel_resp.ok:
        raise RuntimeError(f"Failed creating GitHub Release ({rel_resp.status_code}): {rel_resp.text[:400]}")

    upload_url_tpl = rel_resp.json()["upload_url"]
    upload_base = upload_url_tpl.split("{", 1)[0]
    public_urls: list[str] = []

    for fpath in files:
        mime = "video/mp4" if fpath.suffix.lower() == ".mp4" else "image/png"
        up_headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": mime,
        }
        up_resp = requests.post(
            f"{upload_base}?name={fpath.name}",
            headers=up_headers,
            data=fpath.read_bytes(),
            timeout=120,
        )
        if not up_resp.ok:
            raise RuntimeError(f"Failed uploading {fpath.name} to Release ({up_resp.status_code}): {up_resp.text[:400]}")
        public_urls.append(up_resp.json()["browser_download_url"])

    return public_urls


def graph_post(url: str, params: dict[str, Any]) -> dict[str, Any]:
    clean_params = {k: str(v) for k, v in params.items() if v is not None and v != ""}
    resp = requests.post(url, data=clean_params, timeout=45)
    data = resp.json() if resp.content else {}
    if not resp.ok or "error" in data:
        err = data.get("error") or {}
        raise RuntimeError(f"Instagram Graph POST failed ({resp.status_code}): {err.get('message') or resp.text[:400]}")
    return data


def poll_container(base_url: str, creation_id: str, token: str, poll_sec: int = 5, max_polls: int = 40) -> None:
    print(f"[ig] Polling container {creation_id} until FINISHED...")
    for attempt in range(1, max_polls + 1):
        resp = requests.get(
            f"{base_url}/{creation_id}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=30,
        )
        data = resp.json() if resp.content else {}
        if not resp.ok or "error" in data:
            raise RuntimeError(f"Container poll error: {data}")
        status_code = data.get("status_code", "UNKNOWN")
        print(f"[ig] Poll {attempt}/{max_polls}: status_code={status_code}")
        if status_code == "FINISHED":
            return
        if status_code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container failed: {json.dumps(data)}")
        time.sleep(poll_sec)
    raise RuntimeError(f"Timed out waiting for container {creation_id}.")


def resolve_media_files(fmt: str) -> tuple[str, list[Path]]:
    if fmt == "reel":
        reel = OUTPUT_DIR / "reel.mp4"
        return "reel", [reel] if reel.is_file() else []
    slides = sorted(OUTPUT_DIR.glob("carousel_*.png"))
    if len(slides) > 1:
        return "carousel", slides
    if len(slides) == 1:
        return "image", slides
    post = OUTPUT_DIR / "post.png"
    return "image", [post] if post.is_file() else []


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Publish rendered TechHanu Reel/Carousel to Instagram.")
    parser.add_argument("--format", default="auto", choices=["auto", "reel", "carousel", "image"])
    parser.add_argument("--media-url", default="", help="Optional pre-hosted public media URL")
    parser.add_argument("--dry-run", action="store_true", help="Validate payloads without uploading or posting")
    args = parser.parse_args()

    fmt = args.format
    if fmt == "auto" and RENDER_META_PATH.is_file():
        meta = json.loads(RENDER_META_PATH.read_text(encoding="utf-8"))
        fmt = meta.get("format", "reel")
    if fmt == "auto":
        fmt = "reel"

    caption = (
        CAPTION_PATH.read_text(encoding="utf-8").strip()
        if CAPTION_PATH.is_file()
        else "AI & WhatsApp Automation by @techhanu.io — Comment or DM 'DEMO'! #techhanu #aiautomation"
    )

    ig_token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
    if not ig_token and not args.dry_run:
        print("[error] INSTAGRAM_ACCESS_TOKEN is required.", file=sys.stderr)
        return 1
    if not ig_token:
        ig_token = "DRY_RUN_TOKEN"

    ig_id = resolve_ig_account_id(args.dry_run)
    base_url = resolve_graph_base_url(ig_token)

    resolved_kind, files = resolve_media_files(fmt)
    if args.dry_run and fmt == "carousel" and not files:
        resolved_kind = "carousel"
    if args.media_url.strip():
        public_urls = [args.media_url.strip()]
    elif args.dry_run:
        public_urls = (
            ["https://github.com/techhanuorg/TechHanu-Instagram-Studio/releases/download/dry-run/reel.mp4"]
            if resolved_kind == "reel"
            else [
                f"https://github.com/techhanuorg/TechHanu-Instagram-Studio/releases/download/dry-run/{p.name}"
                for p in (files or [Path("carousel_1.png"), Path("carousel_2.png"), Path("carousel_3.png")])
            ]
        )
    else:
        if not files:
            print(f"[error] No rendered media files found in {OUTPUT_DIR} for format '{fmt}'.", file=sys.stderr)
            return 1
        gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
        gh_repo = os.environ.get("GITHUB_REPOSITORY", "techhanuorg/TechHanu-Instagram-Studio").strip()
        base_override = os.environ.get("PUBLIC_MEDIA_BASE_URL", "").strip().rstrip("/")
        if base_override:
            public_urls = [f"{base_override}/{f.name}" for f in files]
        elif gh_token:
            print(f"[release] Uploading {len(files)} file(s) to GitHub Releases ({gh_repo})...")
            public_urls = upload_to_github_release(files, gh_repo, gh_token)
        else:
            raise RuntimeError("Set GITHUB_TOKEN (for GitHub Releases) or PUBLIC_MEDIA_BASE_URL / --media-url.")

    print(f"[config] Kind: {resolved_kind.upper()} | Account: {ig_id} | Base: {base_url} | Token: {mask_secret(ig_token)}")
    print(f"[config] Public URLs: {public_urls}")

    if args.dry_run:
        if resolved_kind == "reel":
            payload = {"media_type": "REELS", "video_url": public_urls[0], "caption": caption, "share_to_feed": "true"}
        elif resolved_kind == "carousel" and len(public_urls) > 1:
            payload = {"media_type": "CAROUSEL", "children_urls": public_urls, "caption": caption}
        else:
            payload = {"image_url": public_urls[0], "caption": caption}
        print("[dry-run] Would execute 3-step Instagram Graph API publish with payload:")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    media_endpoint = f"{base_url}/{ig_id}/media"
    publish_endpoint = f"{base_url}/{ig_id}/media_publish"

    if resolved_kind == "reel":
        created = graph_post(media_endpoint, {
            "media_type": "REELS",
            "video_url": public_urls[0],
            "caption": caption,
            "share_to_feed": "true",
            "access_token": ig_token,
        })
        creation_id = created["id"]
        poll_container(base_url, creation_id, ig_token)
    elif resolved_kind == "carousel" and len(public_urls) > 1:
        child_ids = []
        for idx, img_url in enumerate(public_urls, start=1):
            child = graph_post(media_endpoint, {
                "image_url": img_url,
                "is_carousel_item": "true",
                "access_token": ig_token,
            })
            cid = child["id"]
            print(f"[ig] Created carousel child {idx}/{len(public_urls)}: {cid}")
            poll_container(base_url, cid, ig_token)
            child_ids.append(cid)

        parent = graph_post(media_endpoint, {
            "media_type": "CAROUSEL",
            "children": ",".join(child_ids),
            "caption": caption,
            "access_token": ig_token,
        })
        creation_id = parent["id"]
        poll_container(base_url, creation_id, ig_token)
    else:
        created = graph_post(media_endpoint, {
            "image_url": public_urls[0],
            "caption": caption,
            "access_token": ig_token,
        })
        creation_id = created["id"]
        poll_container(base_url, creation_id, ig_token)

    published = graph_post(publish_endpoint, {
        "creation_id": creation_id,
        "access_token": ig_token,
    })
    print(f"[ok] Published to @techhanu.io! Media ID: {published.get('id')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
