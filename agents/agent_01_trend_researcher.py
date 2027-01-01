"""Sub-Agent 1: Market Trend Researcher (India B2B, Hospitality, Healthcare & Local Automation)."""

from __future__ import annotations

from typing import Any

from .common import TECHHANU_SERVICES, call_gemini_json, now_ist


CURATED_INDIA_TRENDS = [
    {
        "trend_title": "Direct WhatsApp Ordering vs 30% Aggregator Commissions in Tier-2/3 Restaurants",
        "industry": "Restaurants & Cafes",
        "urgency_driver": "Margins shrinking due to Zomato/Swiggy commissions and uncaptured repeat diners",
        "b2b_keyword": "direct ordering whatsapp",
    },
    {
        "trend_title": "Zero-Wait OPD Token & WhatsApp Appointment Automation for Indian Clinics",
        "industry": "Hospitals & Clinics",
        "urgency_driver": "Reception chaos and 28% patient no-shows during evening OPD hours",
        "b2b_keyword": "clinic queue whatsapp",
    },
    {
        "trend_title": "Thermal KOT + KDS Sync Eliminating Wrong-Order Wastage in Rush-Hour Kitchens",
        "industry": "Restaurants & Cloud Kitchens",
        "urgency_driver": "Handwritten kitchen slips getting lost or misread during Friday-Sunday peaks",
        "b2b_keyword": "kds thermal pos",
    },
    {
        "trend_title": "Automated WhatsApp Lead Follow-Up & CRM Pipeline for Local Service Founders",
        "industry": "SMEs & Service Agencies",
        "urgency_driver": "Meta ad leads going cold within 15 minutes because receptionists reply late",
        "b2b_keyword": "crm lead follow up",
    },
    {
        "trend_title": "QR Table Menu + Auto Google Review Funnel Turning Walk-Ins into 4.9-Star Growth",
        "industry": "Cafes, Salons & Hospitality",
        "urgency_driver": "Happy dine-in customers leave without posting Google reviews or saving the brand number",
        "b2b_keyword": "google review funnel",
    },
    {
        "trend_title": "Multi-Branch Custom ERP Inventory & Daily Cash/UPI Reconciliation on Mobile",
        "industry": "Multi-Outlet Retail & Food Chains",
        "urgency_driver": "Owner dependency and stock pilferage discovered too late at month-end",
        "b2b_keyword": "custom erp india",
    },
]


def run(
    *,
    format_type: str,
    used_topic_keys: list[str],
    topic_override: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    ist_date = now_ist().strftime("%Y-%m-%d")
    services_summary = [f"{s['service_id']}: {s['name']}" for s in TECHHANU_SERVICES]

    prompt = f"""You are Sub-Agent 1 (Market Trend Researcher) for TechHanu (@techhanu.io), an Indian B2B digital automation & software engineering agency.
Today (IST): {ist_date}. Target Instagram format: {format_type}.
TechHanu ONLY builds: {services_summary}.
Avoid these already-used topic keys: {used_topic_keys[-30:]}.
{f'Mandatory topic focus: {topic_override}' if topic_override else ''}

Return ONLY valid JSON:
{{
  "selected_trends": [
    {{
      "trend_title": "Specific real-world Indian business bottleneck solved by TechHanu",
      "industry": "Restaurants / Cafes / Hospitals / Clinics / SMEs",
      "urgency_driver": "Concrete operational or revenue leak in INR",
      "b2b_keyword": "2-4 word search keyword"
    }}
  ],
  "market_insight": "1 crisp sentence on why Indian local founders care right now"
}}"""

    res = call_gemini_json(prompt, temperature=0.7, dry_run=dry_run)
    if res and isinstance(res.get("selected_trends"), list) and res["selected_trends"]:
        return res

    # Deterministic fallback rotated by registry count
    offset = len(used_topic_keys) % len(CURATED_INDIA_TRENDS)
    ordered = CURATED_INDIA_TRENDS[offset:] + CURATED_INDIA_TRENDS[:offset]
    if topic_override:
        ordered[0] = {
            "trend_title": topic_override,
            "industry": "Indian Local Business",
            "urgency_driver": "Manual operational leakage & slow customer response",
            "b2b_keyword": "techhanu automation",
        }
    return {
        "selected_trends": ordered[:3],
        "market_insight": "Indian hospitality, healthcare, and local retail owners are actively replacing manual registers and missed WhatsApp chats with integrated POS, CRM, and WhatsApp bots.",
    }
