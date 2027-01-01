"""Sub-Agent 5: 15-Second Retention Scriptwriter (Conversational Hindi/Hinglish for TechHanu)."""

from __future__ import annotations

from typing import Any

from .common import BANNED_AI_PHRASES, call_gemini_json


def run(
    *,
    format_type: str,
    mapped_service: dict[str, Any],
    strategy_output: dict[str, Any],
    used_hooks: list[str],
    revision_notes: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    cta_word = strategy_output.get("cta_trigger_word", "DEMO")
    banned_list = ", ".join(BANNED_AI_PHRASES[:12])

    prompt = f"""You are Sub-Agent 5 (15-Second Retention Scriptwriter) for TechHanu (@techhanu.io).
Format: {format_type}
Industry: {mapped_service['industry_vertical']}
Service: {mapped_service['service_name']}
Pain Point: {mapped_service['pain_point']}
Solution: {mapped_service['techhanu_solution']}
Outcome: {mapped_service['measurable_outcome']}
CTA Keyword: {cta_word}

RULES (CRITICAL):
1. Write grounded, natural, spoken Indian Hinglish (Roman script only, NO Devanagari, NO emojis inside 'voiceover_script' so TTS reads naturally with real pauses).
2. Immediate 2-second pattern-interrupt hook: sound like a sharp Indian agency founder talking on location, NOT an AI bot.
3. Engineer the script to hold attention past the 15-second mark (~55-75 words for 18-24s Reel) using a concrete pain -> live fix -> measurable business result -> DM/Comment "{cta_word}" CTA.
4. NEVER use banned robotic clichés: {banned_list}.
5. Never repeat these past hooks: {used_hooks[-25:]}.
{f'REVISION REQUIRED FROM QA: {revision_notes}' if revision_notes else ''}

Return ONLY valid JSON:
{{
  "hook_line": "Punchy 2-second Hinglish hook (max 10 words)",
  "voiceover_script": "55-75 word natural spoken Hinglish script with comma/period pauses for human cadence",
  "feed_carousel_slides": [
    {{"eyebrow": "PROBLEM", "headline": "Short sharp slide 1 headline", "body": "2-line concrete Indian business bottleneck", "metric": "₹/time cost"}},
    {{"eyebrow": "TECHHANU SYSTEM", "headline": "Short slide 2 headline", "body": "Exact workflow we deploy", "metric": "Speed / accuracy gain"}},
    {{"eyebrow": "NEXT STEP", "headline": "Comment or DM '{cta_word}'", "body": "Custom setup for your {mapped_service['industry_vertical']}", "metric": "@techhanu.io"}}
  ],
  "story_copy": {{
    "tag": "LIVE WORKFLOW",
    "headline": "Short 5-word story hook",
    "subtext": "1 crisp line connecting to TechHanu",
    "poll_question": "Want this automated in your business?",
    "poll_options": ["YES — DM {cta_word}", "SHOW LIVE PREVIEW"]
  }},
  "caption": "Save-worthy 3-4 line Hinglish Instagram caption ending with Comment/DM '{cta_word}'",
  "hashtags": ["#techhanu", "#indianbusiness", "#whatsappautomation", "#businessautomation", "#smallbusinessindia", "#restaurantpos", "#clinicautomation", "#crmindia"]
}}"""

    res = call_gemini_json(prompt, temperature=0.72, dry_run=dry_run)
    if res and res.get("hook_line") and res.get("voiceover_script"):
        return res

    vert = mapped_service["industry_vertical"]
    svc_id = mapped_service["service_id"]
    fallback_scripts = {
        "whatsapp_ai_bots": (
            f"{vert} me shaam ko ek miss hua WhatsApp message matlab seedha lost customer.",
            f"{vert} me shaam ko ek miss hua WhatsApp message matlab seedha lost customer. "
            "Customer price poochta hai, aur reply 20 minute late jaane par woh competitor ke paas chala jata hai. "
            "TechHanu ka custom WhatsApp AI bot 2 second me natural Hinglish me reply deta hai, catalog aur slot dikhata hai, aur booking confirm karke aapke team ko alert karta hai. "
            f"Apne setup ke liye comment ya DM me {cta_word} likho."
        ),
        "crm_erp_platforms": (
            "Leads Excel me padi hain aur follow-up koi nahi kar raha?",
            "Leads Excel me padi hain aur follow-up koi nahi kar raha? "
            "Ad budget roz kharch hota hai, lekin sales team ko yaad hi nahi rehta kis client ko kab call karna tha. "
            "TechHanu ka custom CRM aur ERP har inquiry ko capture karta hai, automatic follow-up reminders chalata hai, aur aapko phone par har branch ka live cashflow dikhata hai. "
            f"Live walkthrough ke liye comment ya DM me {cta_word} likho."
        ),
        "restaurant_cafe_pos": (
            "Friday rush me galat KOT aur slow billing se profit leak ho raha hai.",
            "Friday rush me galat KOT aur slow billing se profit leak ho raha hai. "
            "Kitchen me parchi gum hoti hai, waiter confuse rehta hai, aur counter par line lagti hai. "
            "TechHanu POS me QR menu se order seedha kitchen KDS screen par aata hai, 80mm thermal printer turant bill nikalta hai, aur zero mistake hoti hai. "
            f"Apne outlet ka demo dekhne ke liye DM me {cta_word} likho."
        ),
        "hospital_clinic_automation": (
            "OPD reception ki bheed aur missed follow-ups aapka clinic slow kar rahe hain.",
            "OPD reception ki bheed aur missed follow-ups aapka clinic slow kar rahe hain. "
            "Patients ko wait timing pata nahi chalti aur staff poora din phone calls par atka rehta hai. "
            "TechHanu Clinic Automation se patient WhatsApp par slot book karta hai, live token screen par number dekhta hai, aur reports auto-deliver hoti hain. "
            f"Clinic demo ke liye comment ya DM me {cta_word} likho."
        ),
        "growth_ads_review_funnels": (
            "Customer khush hokar gaya, par Google review zero mila?",
            "Customer khush hokar gaya, par Google review zero mila? "
            "Yahi reason hai ki aapka competitor maps par aapse upar rank karta hai. "
            "TechHanu ka automated review aur growth funnel bill bante hi customer ko WhatsApp par 1-tap review link aur next-visit offer bhejta hai. "
            f"Apne business par chalane ke liye comment ya DM me {cta_word} likho."
        ),
    }

    hook, script = fallback_scripts.get(svc_id, fallback_scripts["whatsapp_ai_bots"])
    return {
        "hook_line": hook,
        "voiceover_script": script,
        "feed_carousel_slides": [
            {
                "eyebrow": f"{vert.upper()} BOTTLENECK",
                "headline": hook,
                "body": mapped_service["pain_point"],
                "metric": "Silent Daily Leakage",
            },
            {
                "eyebrow": "TECHHANU ARCHITECTURE",
                "headline": mapped_service["service_name"][:44],
                "body": mapped_service["techhanu_solution"],
                "metric": mapped_service["measurable_outcome"],
            },
            {
                "eyebrow": "BOOK LIVE WALKTHROUGH",
                "headline": f"Comment or DM '{cta_word}'",
                "body": f"Custom built for {vert} owners across India — deployed fast by TechHanu.",
                "metric": "@techhanu.io",
            },
        ],
        "story_copy": {
            "tag": "TECHHANU IN ACTION",
            "headline": hook[:46],
            "subtext": mapped_service["techhanu_solution"],
            "poll_question": f"Automate this in your {vert}?",
            "poll_options": [f"YES — DM {cta_word}", "NEED MORE INFO"],
        },
        "caption": (
            f"{hook}\n\n"
            f"{mapped_service['techhanu_solution']}\n"
            f"Save this post & share with your operations partner.\n"
            f"Comment or DM '{cta_word}' for a custom TechHanu walkthrough."
        ),
        "hashtags": [
            "#techhanu",
            "#indianbusiness",
            "#whatsappautomation",
            "#businessautomation",
            "#smallbusinessindia",
            "#posindia",
            "#crmindia",
            "#clinicautomation",
        ],
    }
