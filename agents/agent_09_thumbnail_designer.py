"""Sub-Agent 9: High-CTR Thumbnail Designer (0.5s mobile readability, Kodak/teal-graphite framing)."""

from __future__ import annotations

from typing import Any

from .common import call_gemini_json


def run(
    *,
    mapped_service: dict[str, Any],
    script_output: dict[str, Any],
    strategy_output: dict[str, Any],
    dry_run: bool = False,
) -> dict[str, Any]:
    prompt = f"""You are Sub-Agent 9 (High-CTR Thumbnail Designer) for TechHanu (@techhanu.io).
Topic: {mapped_service['service_name']} ({mapped_service['industry_vertical']})
Hook: {script_output['hook_line']}
CTA: {strategy_output.get('cta_trigger_word', 'DEMO')}

Design a bold, scroll-stopping Instagram Reel & Feed Cover readable in 0.5 seconds on a mobile grid.
Rules:
- Max 4 words in 'cover_headline' (high contrast, sharp commercial typography).
- Max 6 words in 'cover_subline'.
- No clickbait lies, no neon sci-fi buzzwords.

Return ONLY valid JSON:
{{
  "cover_headline": "MAX 4 WORDS BOLD",
  "cover_subline": "Short 4-6 word TechHanu proof",
  "cover_badge": "INDIA B2B • TECHHANU",
  "accent_hex": "#E09F3E"
}}"""

    res = call_gemini_json(prompt, temperature=0.55, dry_run=dry_run)
    if res and res.get("cover_headline"):
        return res

    defaults = {
        "whatsapp_ai_bots": ("MISSED WHATSAPP ORDERS?", "2-Sec Hinglish AI Reply Bot"),
        "crm_erp_platforms": ("LEADS LOST IN EXCEL?", "Custom CRM + Live ERP"),
        "restaurant_cafe_pos": ("KITCHEN KOT CHAOS?", "QR Menu + 80mm Thermal POS"),
        "hospital_clinic_automation": ("OPD QUEUE MESS?", "WhatsApp Token & Clinic Flow"),
        "growth_ads_review_funnels": ("ZERO GOOGLE REVIEWS?", "Automated 1-Tap Growth Funnel"),
    }
    head, sub = defaults.get(mapped_service["service_id"], ("MANUAL WORKFLOW LEAK?", "TechHanu Business Automation"))
    return {
        "cover_headline": head,
        "cover_subline": sub,
        "cover_badge": f"{mapped_service['industry_vertical'].upper()} • TECHHANU",
        "accent_hex": "#E09F3E",
    }
