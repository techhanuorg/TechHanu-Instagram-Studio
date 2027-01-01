"""Sub-Agent 3: Pain-Point & Service Mapper (Strictly TechHanu Services Only)."""

from __future__ import annotations

from typing import Any

from .common import TECHHANU_SERVICES, call_gemini_json, normalize_text


def run(
    *,
    trends_output: dict[str, Any],
    strategy_output: dict[str, Any],
    used_topic_keys: list[str],
    topic_override: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    services_json = [
        {
            "service_id": s["service_id"],
            "name": s["name"],
            "target_industries": s["target_industries"],
            "ui_showcase_type": s["ui_showcase_type"],
        }
        for s in TECHHANU_SERVICES
    ]

    prompt = f"""You are Sub-Agent 3 (Pain-Point & Service Mapper) for TechHanu (@techhanu.io).
STRICT RULE: Every piece of content MUST map strictly to one of TechHanu's 5 core services below. Reject generic motivation or unrelated tech news.

Services: {services_json}
Trends: {trends_output.get('selected_trends', [])}
Strategy: {strategy_output}
Already used topic keys (DO NOT reuse): {used_topic_keys[-40:]}
{f'Custom topic override: {topic_override}' if topic_override else ''}

Return ONLY valid JSON:
{{
  "topic_key": "snake_case_unique_topic_slug",
  "service_id": "one of the 5 service_ids",
  "service_name": "exact service name",
  "industry_vertical": "e.g. Indian Cafe & Restaurant / OPD Hospital / Multi-Branch Retail",
  "pain_point": "Specific grounded Indian operational pain point",
  "techhanu_solution": "Exact TechHanu workflow (e.g. WhatsApp AI Bot -> KDS -> Thermal KOT)",
  "measurable_outcome": "Realistic commercial metric (e.g. 22% faster table turn / zero missed OPD calls)",
  "ui_showcase_type": "whatsapp_flow | crm_erp_dashboard | pos_kds_thermal | clinic_queue_bot | growth_review_funnel"
}}"""

    res = call_gemini_json(prompt, temperature=0.6, dry_run=dry_run)
    valid_ids = {s["service_id"]: s for s in TECHHANU_SERVICES}
    if res and res.get("service_id") in valid_ids and res.get("topic_key"):
        svc = valid_ids[res["service_id"]]
        res.setdefault("ui_showcase_type", svc["ui_showcase_type"])
        res.setdefault("service_name", svc["name"])
        return res

    # Deterministic rotation across the 5 core TechHanu pillars + sub-angles
    idx = len(used_topic_keys) % len(TECHHANU_SERVICES)
    svc = TECHHANU_SERVICES[idx]
    trend = (trends_output.get("selected_trends") or [{}])[0]
    raw_key = f"{svc['service_id']}_{normalize_text(topic_override or trend.get('b2b_keyword', 'ops'))}_{len(used_topic_keys) + 1}"
    topic_key = raw_key.replace(" ", "_")[:48]

    pain_defaults = {
        "whatsapp_ai_bots": "Busy rush hours me missed WhatsApp inquiries aur late manual replies se daily orders lose ho rahe hain.",
        "crm_erp_platforms": "Excel sheets aur scattered registers me leads, follow-ups, aur branch inventory track nahi ho paati.",
        "restaurant_cafe_pos": "Handwritten KOT slips aur manual table billing se rush hour me wrong orders aur cash leakage hoti hai.",
        "hospital_clinic_automation": "Clinic reception par lambi queue, lost paper slips, aur unconfirmed appointments se OPD capacity waste hoti hai.",
        "growth_ads_review_funnels": "Satisfied dine-in aur walk-in customers bina Google review aur repeat offer ke chale jaate hain.",
    }
    sol_defaults = {
        "whatsapp_ai_bots": "TechHanu 24/7 Hinglish WhatsApp AI Bot jo 2 second me menu/slot/quote bhejkar booking confirm karta hai.",
        "crm_erp_platforms": "TechHanu Custom CRM + ERP jo har Meta ad lead, payment follow-up, aur branch stock live sync karta hai.",
        "restaurant_cafe_pos": "TechHanu Smart POS with instant KDS kitchen sync, QR table menu, aur 80mm thermal KOT printing.",
        "hospital_clinic_automation": "TechHanu Clinic Automation with WhatsApp slot booking, live OPD token screen, aur auto follow-up reminders.",
        "growth_ads_review_funnels": "TechHanu Automated Review & Growth Funnel jo bill ke turant baad Google review aur repeat coupon trigger karta hai.",
    }

    return {
        "topic_key": topic_key,
        "service_id": svc["service_id"],
        "service_name": svc["name"],
        "industry_vertical": svc["target_industries"][len(used_topic_keys) % len(svc["target_industries"])],
        "pain_point": pain_defaults[svc["service_id"]],
        "techhanu_solution": sol_defaults[svc["service_id"]],
        "measurable_outcome": "Zero manual leakage + 24x7 automated customer response",
        "ui_showcase_type": svc["ui_showcase_type"],
    }
