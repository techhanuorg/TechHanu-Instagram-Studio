"""Sub-Agent 7: 3D & Real-World Asset Sourcer (Uses OpenMontage stock_sources + product UI data)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import imageio_ffmpeg

from .common import ROOT_DIR, call_gemini_json

OUTPUT_DIR = ROOT_DIR / "output"
BROLL_DIR = OUTPUT_DIR / "broll"


def _get_ffmpeg() -> str:
    return shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()


def _load_openmontage_sources() -> list[Any]:
    """Import Mixkit, Coverr, Pexels, Pixabay stock adapters directly from OpenMontage."""
    om_dir = ROOT_DIR / os.environ.get("OPENMONTAGE_DIR", "openmontage")
    if not (om_dir / "tools" / "video" / "stock_sources").is_dir():
        return []
    if str(om_dir) not in sys.path:
        sys.path.insert(0, str(om_dir))

    adapters: list[Any] = []
    for mod_path, cls_name in [
        ("tools.video.stock_sources.mixkit", "MixkitSource"),
        ("tools.video.stock_sources.coverr", "CoverrSource"),
        ("tools.video.stock_sources.pexels", "PexelsVideoSource"),
        ("tools.video.stock_sources.pixabay_video", "PixabayVideoSource"),
    ]:
        try:
            mod = __import__(mod_path, fromlist=[cls_name])
            cls = getattr(mod, cls_name)
            inst = cls()
            if getattr(inst, "is_available", lambda: True)():
                adapters.append(inst)
        except Exception:
            continue
    return adapters


def _normalize_clip_to_vertical(src_path: Path, dst_path: Path) -> bool:
    """Crop/scale real-world clip cleanly to 1080x1920 30fps with Kodak/teal-graphite tone."""
    ffmpeg = _get_ffmpeg()
    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
        "fps=30,"
        "colorbalance=rs=-0.005:gs=0.0:bs=0.012:rh=0.012:gh=0.004:bh=-0.01,"
        "eq=contrast=1.02:saturation=0.97:brightness=0.015,"
        "format=yuv420p"
    )
    proc = subprocess.run(
        [
            ffmpeg, "-y", "-t", "4.0", "-i", str(src_path),
            "-vf", vf, "-an",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            str(dst_path),
        ],
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0 and dst_path.is_file()


def _create_cinematic_location_plate(dst_path: Path, shot_idx: int) -> bool:
    """Generate an organic warm/graphite film-textured location fallback plate (zero neon)."""
    ffmpeg = _get_ffmpeg()
    palettes = [
        "0x182129",  # deep slate graphite
        "0x1f2421",  # warm charcoal
        "0x1a2629",  # Kodak teal-graphite
        "0x26211c",  # warm tungsten espresso
    ]
    hex_col = palettes[shot_idx % len(palettes)]
    vf = (
        f"color=c={hex_col}:s=1080x1920:d=3.5:r=30,"
        "vignette=PI/4,"
        "noise=alls=8:allf=t+u,"
        "format=yuv420p"
    )
    proc = subprocess.run(
        [ffmpeg, "-y", "-f", "lavfi", "-i", vf, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", str(dst_path)],
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0 and dst_path.is_file()


def _build_product_showcase_data(mapped_service: dict[str, Any], dry_run: bool) -> dict[str, Any]:
    prompt = f"""You are Sub-Agent 7 (3D & Product UI Asset Sourcer) for TechHanu (@techhanu.io).
Service: {mapped_service['service_name']} ({mapped_service['industry_vertical']})
UI Type: {mapped_service['ui_showcase_type']}

Generate realistic, grounded Indian business UI data for a sleek motion-tracked product showcase (real INR amounts, realistic Indian outlet name, no sci-fi nonsense).
Return ONLY valid JSON:
{{
  "business_name": "Realistic Indian cafe/clinic/SME name",
  "customer_msg": "Realistic Hinglish WhatsApp message",
  "bot_reply": "Crisp TechHanu AI reply with booking/order/token",
  "kds_items": [
    {{"item": "Item/Service 1", "qty": 2, "amount": 280}},
    {{"item": "Item/Service 2", "qty": 1, "amount": 190}}
  ],
  "total_inr": 470,
  "kpi_before": "28% Missed Leads / Manual Errors",
  "kpi_after": "1.8s Auto-Reply • Zero Leakage"
}}"""
    res = call_gemini_json(prompt, temperature=0.6, dry_run=dry_run)
    if res and res.get("business_name"):
        return res

    return {
        "business_name": "Aarav Kitchen & Cafe" if "pos" in mapped_service["ui_showcase_type"] else "Shreeji Clinic & Care",
        "customer_msg": "Bhaiya table 4 par 2 Cold Coffee aur 1 Grilled Sandwich bhej do",
        "bot_reply": "Order Confirmed — KOT #48 KDS par sync ho gaya. Total ₹470 (UPI link sent).",
        "kds_items": [
            {"item": "Cold Coffee", "qty": 2, "amount": 280},
            {"item": "Paneer Grill", "qty": 1, "amount": 190},
        ],
        "total_inr": 470,
        "kpi_before": "Manual Slip / 22% Order Leakage",
        "kpi_after": "1.8s WhatsApp + Thermal KOT Sync",
    }


def run(
    *,
    mapped_service: dict[str, Any],
    cine_output: dict[str, Any],
    used_broll_urls: list[str],
    dry_run: bool = False,
) -> dict[str, Any]:
    BROLL_DIR.mkdir(parents=True, exist_ok=True)
    used_set = set(used_broll_urls or [])
    # Dry-run still downloads and renders royalty-free real-world stock so the
    # preview is representative. Dry-run only disables publishing/state writes.
    adapters = _load_openmontage_sources()

    sourced_clips: list[dict[str, Any]] = []
    newly_used_urls: list[str] = []
    fallback_queries = [
        "cafe barista coffee",
        "coffee shop customers",
        "restaurant kitchen chef",
        "hands using tablet",
        "person texting phone",
        "business person laptop office",
    ]

    for idx, shot in enumerate(cine_output.get("shots", [])[:6]):
        dst_clip = BROLL_DIR / f"shot_{idx + 1}.mp4"
        query = shot.get("stock_query", "indian cafe counter")
        downloaded = False
        chosen_url = ""
        source_name = ""

        if adapters:
            from tools.video.stock_sources.base import SearchFilters

            queries = list(dict.fromkeys([query, *fallback_queries]))
            for search_query in queries:
                for adapter in adapters:
                    try:
                        candidates = adapter.search(
                            search_query,
                            SearchFilters(per_page=6, min_duration=2.0, kind="video"),
                        )
                    except Exception as exc:
                        print(f"[stock warn] {getattr(adapter, 'name', 'source')} search '{search_query}' failed: {exc}")
                        continue
                    for cand in candidates:
                        url = getattr(cand, "source_url", "") or getattr(cand, "download_url", "")
                        if not url or url in used_set or url in newly_used_urls:
                            continue
                        raw_tmp = BROLL_DIR / f"raw_{idx + 1}.mp4"
                        try:
                            adapter.download(cand, raw_tmp)
                            if _normalize_clip_to_vertical(raw_tmp, dst_clip):
                                downloaded = True
                                chosen_url = url
                                source_name = getattr(adapter, "name", "openmontage_stock")
                                newly_used_urls.append(url)
                                print(f"[stock] {source_name}: {getattr(cand, 'source_tags', search_query)}")
                                break
                        except Exception as exc:
                            print(f"[stock warn] download {url}: {exc}")
                        finally:
                            raw_tmp.unlink(missing_ok=True)
                    if downloaded:
                        break
                if downloaded:
                    break

        if not downloaded:
            raise RuntimeError(
                f"No real-world stock footage found for shot {idx + 1} ({query}). "
                "Preview stopped instead of substituting synthetic graphics."
            )

        sourced_clips.append({
            "shot_id": shot.get("shot_id", idx + 1),
            "file": str(dst_clip.relative_to(ROOT_DIR)),
            "source": source_name,
            "source_url": chosen_url,
            "query": query,
        })

    product_ui = _build_product_showcase_data(mapped_service, dry_run)
    return {
        "clips": sourced_clips,
        "newly_used_urls": newly_used_urls,
        "product_ui": product_ui,
        "ui_showcase_type": mapped_service["ui_showcase_type"],
    }
