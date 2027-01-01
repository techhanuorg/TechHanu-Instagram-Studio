#!/usr/bin/env python3
"""
orchestrator.py — TechHanu 10-Agent Autonomous Production Orchestrator.

Runs all 10 specialized sub-agents sequentially before rendering through OpenMontage:
  1. Market Trend Researcher
  2. Instagram Algorithm & Reach Strategist
  3. Pain-Point & Service Mapper (TechHanu Only)
  4. Zero-Repetition Guard (content_registry.json)
  5. 15-Second Retention Scriptwriter
  6. Real-World Cinematography Director
  7. 3D & Real-World Asset Sourcer (OpenMontage stock_sources + UI showcases)
  8. Senior Film Editor & Sound Designer (1.2s-2.0s cuts, Foley, natural VO)
  9. High-CTR Thumbnail Designer
 10. Strict Quality Assurance (Anti-AI Gatekeeper) with automatic revision loop
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from agents import (
    agent_01_trend_researcher,
    agent_02_algorithm_strategist,
    agent_03_service_mapper,
    agent_04_zero_repetition_guard,
    agent_05_retention_scriptwriter,
    agent_06_cinematography_director,
    agent_07_asset_sourcer,
    agent_08_film_editor_sound,
    agent_09_thumbnail_designer,
    agent_10_qa_gatekeeper,
)
from agents.common import OUTPUT_DIR, load_dotenv, load_registry, now_ist
from engine.openmontage_runner import render_production

ROOT_DIR = Path(__file__).resolve().parent
PLAN_PATH = OUTPUT_DIR / "production_plan.json"
CAPTION_PATH = OUTPUT_DIR / "caption.txt"
RENDER_META_PATH = OUTPUT_DIR / "render_result.json"


def run_agents_pipeline(
    *,
    format_type: str,
    topic_override: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    registry = load_registry()
    used_keys = list(registry.get("used_topic_keys") or [])
    used_hooks = list(registry.get("used_hooks") or [])
    used_broll = list(registry.get("used_broll_urls") or [])

    print("[agent 1/10] Market Trend Researcher...")
    trends = agent_01_trend_researcher.run(
        format_type=format_type,
        used_topic_keys=used_keys,
        topic_override=topic_override,
        dry_run=dry_run,
    )

    print("[agent 2/10] Instagram Algorithm & Reach Strategist...")
    strategy = agent_02_algorithm_strategist.run(
        format_type=format_type,
        trends_output=trends,
        dry_run=dry_run,
    )

    print("[agent 3/10] Pain-Point & Service Mapper (TechHanu Only)...")
    service = agent_03_service_mapper.run(
        trends_output=trends,
        strategy_output=strategy,
        used_topic_keys=used_keys,
        topic_override=topic_override,
        dry_run=dry_run,
    )

    print("[agent 4/10] Zero-Repetition Guard (pre-check)...")
    rep_pre = agent_04_zero_repetition_guard.run(mapped_service=service, registry=registry)
    service["topic_key"] = rep_pre["verified_topic_key"]

    revision_notes = ""
    final_bundle: dict[str, Any] = {}

    for attempt in range(1, 4):
        print(f"\n[orchestrator] Production pass {attempt}/3...")
        print("[agent 5/10] 15-Second Retention Scriptwriter...")
        script = agent_05_retention_scriptwriter.run(
            format_type=format_type,
            mapped_service=service,
            strategy_output=strategy,
            used_hooks=used_hooks,
            revision_notes=revision_notes,
            dry_run=dry_run,
        )

        print("[agent 6/10] Real-World Cinematography Director...")
        cine = agent_06_cinematography_director.run(
            mapped_service=service,
            script_output=script,
            revision_notes=revision_notes,
            dry_run=dry_run,
        )

        print("[agent 4/10] Zero-Repetition Guard (full payload audit)...")
        rep_full = agent_04_zero_repetition_guard.run(
            mapped_service=service,
            registry=registry,
            candidate_hook=script.get("hook_line", ""),
            candidate_script=script.get("voiceover_script", ""),
            candidate_shots=[s.get("location_desc", "") for s in cine.get("shots", [])],
        )

        print("[agent 7/10] 3D & Real-World Asset Sourcer (OpenMontage stock_sources)...")
        assets = agent_07_asset_sourcer.run(
            mapped_service=service,
            cine_output=cine,
            used_broll_urls=used_broll,
            dry_run=dry_run,
        )

        print("[agent 8/10] Senior Film Editor & Sound Designer (1.2s–2.0s cuts + Foley + VO)...")
        edit = agent_08_film_editor_sound.run(
            script_output=script,
            cine_output=cine,
            asset_output=assets,
            dry_run=dry_run,
        )

        print("[agent 9/10] High-CTR Thumbnail Designer...")
        thumb = agent_09_thumbnail_designer.run(
            mapped_service=service,
            script_output=script,
            strategy_output=strategy,
            dry_run=dry_run,
        )

        print("[agent 10/10] Strict Quality Assurance (Anti-AI Gatekeeper)...")
        qa = agent_10_qa_gatekeeper.run(
            format_type=format_type,
            mapped_service=service,
            script_output=script,
            cine_output=cine,
            edit_output=edit,
            thumb_output=thumb,
            rep_check=rep_full,
            dry_run=dry_run,
        )

        final_bundle = {
            "generated_at_ist": now_ist().isoformat(),
            "format": format_type,
            "dry_run": dry_run,
            "trends": trends,
            "strategy": strategy,
            "service": service,
            "repetition_audit": rep_full,
            "script": script,
            "cinematography": cine,
            "assets": assets,
            "edit": edit,
            "thumbnail": thumb,
            "qa": qa,
        }

        if qa["approved"]:
            print(f"[ok] QA Gatekeeper APPROVED ({qa['qa_badge']})")
            break

        revision_notes = qa["revision_notes"]
        print(f"[qa reject] Attempt {attempt} rejected: {revision_notes}")
        if attempt == 3:
            raise RuntimeError(f"QA Gatekeeper rejected after 3 attempts: {revision_notes}")

    return final_bundle


def main() -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(description="TechHanu 10-Agent Autonomous Production Orchestrator.")
    parser.add_argument("--format", default="reel", choices=["reel", "feed_post", "story"], help="Instagram deliverable format")
    parser.add_argument("--topic", default="", help="Optional TechHanu topic override")
    parser.add_argument("--dry-run", action="store_true", help="Run safely without live publishing")
    parser.add_argument("--sample-frames", action="store_true", help="Render sample Reel frames & thumbnail for dry-run inspection")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plan = run_agents_pipeline(
        format_type=args.format,
        topic_override=args.topic,
        dry_run=args.dry_run,
    )

    script = plan["script"]
    hashtags = script.get("hashtags") or []
    hashtag_str = " ".join(hashtags) if isinstance(hashtags, list) else str(hashtags)
    full_caption = f"{script.get('caption', '').strip()}\n\n{hashtag_str}".strip()
    plan["full_caption"] = full_caption

    PLAN_PATH.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    CAPTION_PATH.write_text(full_caption, encoding="utf-8")

    print("\n[render] Rendering via OpenMontage...")
    render_res = render_production(plan, sample_frames_only=args.sample_frames)
    render_meta = {
        "format": args.format,
        "topic_key": plan["service"]["topic_key"],
        "service_id": plan["service"]["service_id"],
        "hook": script["hook_line"],
        "script_hash": plan["repetition_audit"]["script_hash"],
        "shot_signature": plan["cinematography"]["shot_signature"],
        "broll_urls": plan["assets"]["newly_used_urls"],
        "rendered": render_res,
        "caption_file": str(CAPTION_PATH.relative_to(ROOT_DIR)),
        "dry_run": args.dry_run,
    }
    RENDER_META_PATH.write_text(json.dumps(render_meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[ok] Orchestration + OpenMontage Render Complete: {json.dumps(render_meta, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
