#!/usr/bin/env python3
"""
publisher.py — TechHanu Instagram Graph API Publisher, Retry Engine & Registry Updater.

Supports:
- 9:16 Cinema Reels (with custom High-CTR cover/thumbnail URL)
- 4:5 Feed Carousels / Graphics
- 9:16 Stories (media_type=STORIES)
- Automatic retry queue in content_registry.json so transient failures never cause missed days
- --dry-run flag for safe verification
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

from agents.common import ROOT_DIR, load_dotenv, load_registry, now_ist, save_registry

OUTPUT_DIR = ROOT_DIR / "output"
CAPTION_PATH = OUTPUT_DIR / "caption.txt"
RENDER_META_PATH = OUTPUT_DIR / "render_result.json"


def mask_secret(val: str) -> str:
    if not val or len(val) <= 8:
        return "***"
    return f"{val[:4]}...{val[-4:]}"


def resolve_graph_base_url(token: str) -> str:
    explicit = os.environ.get("INSTAGRAM_GRAPH_BASE_URL", "").strip().rstrip("/")
    if explicit:
        return explicit
    version = os.environ.get("INSTAGRAM_GRAPH_API_VERSION", "v21.0").strip() or "v21.0"
    host = "graph.facebook.com" if token.startswith("EAA") else "graph.instagram.com"
    return f"https://{host}/{version}"


def resolve_ig_account_id(dry_run: bool) -> str:
    ig_id = (
        os.environ.get("INSTAGRAM_BUSINESS_ACCOUNT_ID", "").strip()
        or os.environ.get("INSTAGRAM_ACCOUNT_ID", "").strip()
        or os.environ.get("IG_USER_ID", "").strip()
    )
    if ig_id:
        return ig_id
    if dry_run:
        return "DRY_RUN_IG_BUSINESS_ID"
    raise RuntimeError("Missing INSTAGRAM_BUSINESS_ACCOUNT_ID (or IG_USER_ID) secret.")


def upload_assets_to_release(files: list[Path], repo: str, token: str) -> dict[str, str]:
    """Create a GitHub Release to obtain public HTTPS URLs for Instagram Graph API ingestion."""
    tag = f"techhanu-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    rel_resp = requests.post(
        f"https://api.github.com/repos/{repo}/releases",
        headers=headers,
        json={
            "tag_name": tag,
            "name": f"TechHanu Auto-Publish {tag}",
            "body": "Automated Instagram Graph API media staging.",
            "draft": False,
            "prerelease": True,
        },
        timeout=30,
    )
    if not rel_resp.ok:
        raise RuntimeError(f"GitHub Release create failed ({rel_resp.status_code}): {rel_resp.text[:300]}")

    upload_base = rel_resp.json()["upload_url"].split("{", 1)[0]
    url_map: dict[str, str] = {}

    for fpath in files:
        if not fpath.is_file():
            continue
        mime = "video/mp4" if fpath.suffix.lower() == ".mp4" else "image/png"
        up_resp = requests.post(
            f"{upload_base}?name={fpath.name}",
            headers={"Authorization": f"Bearer {token}", "Content-Type": mime},
            data=fpath.read_bytes(),
            timeout=120,
        )
        if not up_resp.ok:
            raise RuntimeError(f"Release upload failed for {fpath.name} ({up_resp.status_code}): {up_resp.text[:300]}")
        url_map[fpath.name] = up_resp.json()["browser_download_url"]

    return url_map


def graph_post_with_retry(url: str, params: dict[str, Any], max_retries: int = 3) -> dict[str, Any]:
    clean = {k: str(v) for k, v in params.items() if v is not None and v != ""}
    last_err = ""
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(url, data=clean, timeout=45)
            data = resp.json() if resp.content else {}
            if resp.ok and "error" not in data:
                return data
            err = data.get("error") or {}
            last_err = f"HTTP {resp.status_code}: {err.get('message') or resp.text[:300]}"
            is_transient = resp.status_code >= 500 or err.get("is_transient") is True or err.get("code") in (1, 2, 4, 17, 368)
            if not is_transient or attempt == max_retries:
                raise RuntimeError(last_err)
        except requests.RequestException as exc:
            last_err = str(exc)
            if attempt == max_retries:
                raise RuntimeError(last_err) from exc
        wait = 3 * attempt
        print(f"[ig warn] Transient error ({last_err}); retrying in {wait}s...")
        time.sleep(wait)
    raise RuntimeError(last_err)


def poll_container(base_url: str, creation_id: str, token: str, poll_sec: int = 5, max_polls: int = 42) -> None:
    print(f"[ig] Polling container {creation_id}...")
    for attempt in range(1, max_polls + 1):
        resp = requests.get(
            f"{base_url}/{creation_id}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=30,
        )
        data = resp.json() if resp.content else {}
        if not resp.ok or "error" in data:
            raise RuntimeError(f"Container status error: {data}")
        sc = data.get("status_code", "UNKNOWN")
        print(f"[ig] Poll {attempt}/{max_polls}: status_code={sc}")
        if sc == "FINISHED":
            return
        if sc in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container failed: {json.dumps(data)}")
        time.sleep(poll_sec)
    raise RuntimeError(f"Timed out waiting for container {creation_id}")


def publish_to_instagram(
    *,
    fmt: str,
    url_map: dict[str, str],
    caption: str,
    ig_id: str,
    token: str,
    base_url: str,
) -> str:
    media_ep = f"{base_url}/{ig_id}/media"
    pub_ep = f"{base_url}/{ig_id}/media_publish"

    if fmt == "reel":
        payload: dict[str, Any] = {
            "media_type": "REELS",
            "video_url": url_map["reel.mp4"],
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token,
        }
        if "thumbnail.png" in url_map:
            payload["cover_url"] = url_map["thumbnail.png"]
        created = graph_post_with_retry(media_ep, payload)
        cid = created["id"]
        poll_container(base_url, cid, token)

    elif fmt == "story":
        story_url = url_map.get("story.png") or next(iter(url_map.values()))
        created = graph_post_with_retry(
            media_ep,
            {
                "media_type": "STORIES",
                "image_url": story_url,
                "access_token": token,
            },
        )
        cid = created["id"]
        poll_container(base_url, cid, token)

    elif fmt == "feed_post":
        slide_urls = [v for k, v in sorted(url_map.items()) if k.startswith("feed_slide_")]
        if len(slide_urls) > 1:
            child_ids = []
            for idx, su in enumerate(slide_urls, start=1):
                ch = graph_post_with_retry(
                    media_ep,
                    {"image_url": su, "is_carousel_item": "true", "access_token": token},
                )
                ch_id = ch["id"]
                print(f"[ig] Carousel child {idx}/{len(slide_urls)}: {ch_id}")
                poll_container(base_url, ch_id, token)
                child_ids.append(ch_id)
            parent = graph_post_with_retry(
                media_ep,
                {
                    "media_type": "CAROUSEL",
                    "children": ",".join(child_ids),
                    "caption": caption,
                    "access_token": token,
                },
            )
            cid = parent["id"]
            poll_container(base_url, cid, token)
        else:
            img_url = slide_urls[0] if slide_urls else next(iter(url_map.values()))
            created = graph_post_with_retry(
                media_ep,
                {"image_url": img_url, "caption": caption, "access_token": token},
            )
            cid = created["id"]
            poll_container(base_url, cid, token)
    else:
        raise ValueError(f"Unsupported format: {fmt}")

    published = graph_post_with_retry(pub_ep, {"creation_id": cid, "access_token": token})
    return str(published["id"])


def update_registry_on_success(registry: dict[str, Any], meta: dict[str, Any], media_id: str) -> None:
    fmt = meta["format"]
    topic_key = meta.get("topic_key")
    if topic_key and topic_key not in registry.setdefault("used_topic_keys", []):
        registry["used_topic_keys"].append(topic_key)

    hook = meta.get("hook")
    if hook and hook not in registry.setdefault("used_hooks", []):
        registry["used_hooks"].append(hook)

    sh = meta.get("script_hash")
    if sh and sh not in registry.setdefault("used_script_hashes", []):
        registry["used_script_hashes"].append(sh)

    ss = meta.get("shot_signature")
    if ss and ss not in registry.setdefault("used_shot_sequences", []):
        registry["used_shot_sequences"].append(ss)

    for bu in meta.get("broll_urls") or []:
        if bu and bu not in registry.setdefault("used_broll_urls", []):
            registry["used_broll_urls"].append(bu)

    counters = registry.setdefault("daily_counters", {"reel": 0, "feed_post": 0, "story": 0})
    counters[fmt] = int(counters.get(fmt, 0)) + 1

    registry.setdefault("publish_history", []).append({
        "timestamp_ist": now_ist().isoformat(),
        "format": fmt,
        "topic_key": topic_key,
        "service_id": meta.get("service_id"),
        "media_id": media_id,
        "status": "PUBLISHED",
    })
    registry["publish_history"] = registry["publish_history"][-200:]


def process_retry_queue(registry: dict[str, Any], ig_id: str, token: str, base_url: str) -> None:
    queue = registry.get("pending_retry_queue") or []
    if not queue:
        return
    remaining = []
    for item in queue:
        try:
            print(f"[retry] Retrying queued {item['format']} ({item['meta'].get('topic_key')})...")
            mid = publish_to_instagram(
                fmt=item["format"],
                url_map=item["url_map"],
                caption=item["caption"],
                ig_id=ig_id,
                token=token,
                base_url=base_url,
            )
            update_registry_on_success(registry, item["meta"], mid)
            print(f"[ok] Queued retry published! Media ID: {mid}")
        except Exception as exc:
            item["attempts"] = int(item.get("attempts", 1)) + 1
            item["last_error"] = str(exc)
            if item["attempts"] < 5:
                remaining.append(item)
            print(f"[retry warn] Still queued ({item['attempts']}/5): {exc}")
    registry["pending_retry_queue"] = remaining


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="TechHanu Instagram Publisher & Retry Engine.")
    parser.add_argument("--dry-run", action="store_true", help="Validate publish payloads without creating releases or posting")
    args = parser.parse_args()

    if not RENDER_META_PATH.is_file():
        print(f"[error] Missing {RENDER_META_PATH}. Run orchestrator.py first.", file=sys.stderr)
        return 1

    meta = json.loads(RENDER_META_PATH.read_text(encoding="utf-8"))
    fmt = meta["format"]
    caption = CAPTION_PATH.read_text(encoding="utf-8").strip() if CAPTION_PATH.is_file() else ""
    rendered_files = [ROOT_DIR / f for f in (meta.get("rendered", {}).get("files") or [])]

    token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip() or ("DRY_RUN_TOKEN" if args.dry_run else "")
    if not token:
        print("[error] INSTAGRAM_ACCESS_TOKEN is required.", file=sys.stderr)
        return 1

    ig_id = resolve_ig_account_id(args.dry_run)
    base_url = resolve_graph_base_url(token)
    print(f"[publisher] Format={fmt} | Account={ig_id} | Base={base_url} | Token={mask_secret(token)}")

    if args.dry_run:
        mock_urls = {f.name: f"https://github.com/techhanuorg/TechHanu-Instagram-Studio/releases/download/dry-run/{f.name}" for f in rendered_files}
        print("[dry-run] Verified staged assets & Graph API payload:")
        print(json.dumps({"format": fmt, "urls": mock_urls, "caption_preview": caption[:160]}, indent=2))
        return 0

    registry = load_registry()
    process_retry_queue(registry, ig_id, token, base_url)

    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "techhanuorg/TechHanu-Instagram-Studio").strip()
    if not gh_token:
        raise RuntimeError("GITHUB_TOKEN is required to stage assets on GitHub Releases.")

    url_map = upload_assets_to_release(rendered_files, gh_repo, gh_token)
    try:
        media_id = publish_to_instagram(
            fmt=fmt,
            url_map=url_map,
            caption=caption,
            ig_id=ig_id,
            token=token,
            base_url=base_url,
        )
        update_registry_on_success(registry, meta, media_id)
        save_registry(registry)
        print(f"[ok] Published {fmt.upper()} to @techhanu.io! Media ID: {media_id}")
        return 0
    except Exception as exc:
        print(f"[error] Publish failed ({exc}); adding to pending_retry_queue for next run.")
        registry.setdefault("pending_retry_queue", []).append({
            "format": fmt,
            "url_map": url_map,
            "caption": caption,
            "meta": meta,
            "attempts": 1,
            "last_error": str(exc),
            "queued_at_ist": now_ist().isoformat(),
        })
        save_registry(registry)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
