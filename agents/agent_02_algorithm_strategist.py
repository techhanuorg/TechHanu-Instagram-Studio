"""Sub-Agent 2: Instagram Algorithm & Reach Strategist."""

from __future__ import annotations

from typing import Any

from .common import call_gemini_json


def run(
    *,
    format_type: str,
    trends_output: dict[str, Any],
    dry_run: bool = False,
) -> dict[str, Any]:
    ist_windows = {
        "reel": "19:00 IST (Peak 6:30 PM – 8:00 PM IST)",
        "feed_post": "12:30 PM IST (Lunch Scroll Peak)",
        "story": "14:30 IST & 19:30 IST (Midday + Evening Peak)",
    }

    prompt = f"""You are Sub-Agent 2 (Instagram Algorithm & Reach Strategist) for @techhanu.io (Indian B2B founders & local business owners).
Format: {format_type}
Candidate trends: {trends_output.get('selected_trends', [])[:3]}

Design the exact retention & reach blueprint. For Reels:
- Must break scroll within 0.0s–2.0s via a direct INR loss or operational pain pattern-interrupt.
- Must hold viewers past 15.0 seconds using visual proof escalations at 4s, 9s, 14s, and a clean DM/Comment trigger at 17s–22s.
- Target duration: 18–26 seconds.

Return ONLY valid JSON:
{{
  "optimal_ist_slot": "{ist_windows.get(format_type, '19:00 IST')}",
  "hook_pattern": "loss_aversion | live_audit | split_comparison | behind_the_scenes",
  "retention_beats": [
    {{"window": "0-2s", "goal": "Pattern-interrupt hook on location"}},
    {{"window": "2-7s", "goal": "Agitate real operational chaos (missed order/patient/lead)"}},
    {{"window": "7-15s", "goal": "Reveal TechHanu automated UI live in context"}},
    {{"window": "15-22s", "goal": "Measurable business impact + DM/Comment CTA"}}
  ],
  "cta_trigger_word": "DEMO | AUDIT | POS | BOT",
  "save_share_angle": "Why an owner will bookmark or forward to their manager/partner"
}}"""

    res = call_gemini_json(prompt, temperature=0.55, dry_run=dry_run)
    if res and res.get("cta_trigger_word"):
        return res

    return {
        "optimal_ist_slot": ist_windows.get(format_type, "19:00 IST"),
        "hook_pattern": "loss_aversion",
        "retention_beats": [
            {"window": "0-2s", "goal": "Pattern-interrupt on real cash/time leakage"},
            {"window": "2-7s", "goal": "Show manual register / missed WhatsApp chaos on site"},
            {"window": "7-15s", "goal": "Cut to clean motion-tracked TechHanu system handling it automatically"},
            {"window": "15-22s", "goal": "Concrete monthly savings + Comment/DM 'DEMO' CTA"},
        ],
        "cta_trigger_word": "DEMO",
        "save_share_angle": "Actionable operational checklist a cafe, clinic, or SME owner sends straight to their store manager.",
    }
