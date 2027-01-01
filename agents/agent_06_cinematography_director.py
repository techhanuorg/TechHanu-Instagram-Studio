"""Sub-Agent 6: Real-World Cinematography Director (35mm/50mm/85mm, Natural Light, Indian Locations)."""

from __future__ import annotations

from typing import Any

from .common import BANNED_VISUAL_MOTIFS, TECHHANU_SERVICES, call_gemini_json, sha256_norm


def run(
    *,
    mapped_service: dict[str, Any],
    script_output: dict[str, Any],
    revision_notes: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    svc = next((s for s in TECHHANU_SERVICES if s["service_id"] == mapped_service["service_id"]), TECHHANU_SERVICES[0])
    locations = svc["real_locations"]

    prompt = f"""You are Sub-Agent 6 (Real-World Cinematography Director) for TechHanu (@techhanu.io).
Service: {mapped_service['service_name']} ({mapped_service['industry_vertical']})
Script: {script_output.get('voiceover_script', '')}
Location anchor: {locations}

DIRECTIVES:
- Shoot like a real commercial Indian cinematographer on location (Sony FX3 / ARRI Mini look, 35mm wide context, 50mm OTS, 85mm shallow-DOF close-ups, subtle handheld micro-shake, rack focus, natural tungsten/daylight window light, organic shadows).
- STRICTLY BAN: {', '.join(BANNED_VISUAL_MOTIFS)}. No sci-fi holograms, no neon grids.
- Provide 6 distinct real-world shots (for 1.2s–2.0s commercial cuts) plus 2 motion-tracked UI showcase moments where TechHanu's actual software screen sits naturally on a tablet/countertop/phone in the scene.
{f'QA REVISION: {revision_notes}' if revision_notes else ''}

Return ONLY valid JSON:
{{
  "color_grade_profile": "kodak-teal-graphite",
  "film_grain": "subtle_35mm_organic",
  "shots": [
    {{
      "shot_id": 1,
      "lens": "35mm f/2.0",
      "camera_move": "handheld_micro_shake_push_in",
      "location_desc": "Realistic Indian cafe/restaurant/clinic/office scene",
      "lighting": "Warm practical tungsten + soft window daylight",
      "stock_query": "2-3 word real-world stock search query (e.g. cafe cashier busy, restaurant kitchen chef, clinic reception, office laptop typing)",
      "foley_cue": "kitchen_clatter | thermal_printer | phone_notification | keyboard_typing | room_tone",
      "ui_overlay_mode": "none | motion_tracked_device"
    }}
  ]
}}"""

    res = call_gemini_json(prompt, temperature=0.65, dry_run=dry_run)
    if res and isinstance(res.get("shots"), list) and len(res["shots"]) >= 4:
        res.setdefault("color_grade_profile", "kodak-teal-graphite")
        res.setdefault("film_grain", "subtle_35mm_organic")
        res["shot_signature"] = sha256_norm("|".join(s.get("location_desc", "") for s in res["shots"]))
        return res

    # Real-world cinematography fallback grounded by TechHanu vertical
    queries_by_service = {
        "whatsapp_ai_bots": [
            ("35mm f/1.8", "handheld_push_in", "Indian cafe counter during evening rush, warm tungsten overhead bulb", "cafe barista coffee", "room_tone", "none"),
            ("85mm f/1.4", "rack_focus_to_phone", "Close-up of shop owner hand picking up smartphone at wooden counter", "smartphone message hand", "phone_notification", "motion_tracked_device"),
            ("50mm f/2.0", "over_the_shoulder", "Over-the-shoulder view of customer ordering effortlessly via WhatsApp", "person texting phone", "keyboard_typing", "motion_tracked_device"),
            ("35mm f/2.0", "slow_dolly_left", "Bustling cafe seating area with natural daylight and satisfied guests", "coffee shop customers", "kitchen_clatter", "none"),
            ("50mm f/1.8", "handheld_micro_shake", "Staff checking incoming confirmed orders on counter tablet", "tablet cafe counter", "phone_notification", "motion_tracked_device"),
            ("85mm f/1.8", "static_shallow_dof", "Founder smiling calmly behind clean organized billing counter", "small business owner", "room_tone", "none"),
        ],
        "restaurant_cafe_pos": [
            ("35mm f/2.0", "handheld_whip_pan", "Indian restaurant kitchen pass during dinner rush with steam and pans", "restaurant kitchen cooking", "kitchen_clatter", "none"),
            ("85mm f/1.4", "rack_focus_close", "Waiter tapping table order cleanly on sleek counter POS screen", "restaurant pos tablet", "keyboard_typing", "motion_tracked_device"),
            ("50mm f/1.8", "push_in_macro", "80mm thermal receipt printer feeding crisp KOT paper slip", "receipt printer paper", "thermal_printer", "none"),
            ("35mm f/2.0", "over_the_shoulder", "Chef reading synced KDS order screen above stainless pass", "chef kitchen screen", "kitchen_clatter", "motion_tracked_device"),
            ("50mm f/2.0", "handheld_micro_shake", "Customer scanning QR tent card on wooden dining table", "qr code restaurant table", "phone_notification", "motion_tracked_device"),
            ("85mm f/1.4", "slow_push_in", "Calm restaurant owner checking evening revenue tally on phone", "restaurant manager phone", "room_tone", "none"),
        ],
        "hospital_clinic_automation": [
            ("35mm f/2.0", "handheld_push_in", "Modern Indian clinic reception during morning OPD hours, soft daylight", "medical clinic reception", "room_tone", "none"),
            ("50mm f/1.8", "over_the_shoulder", "Patient confirming OPD appointment on WhatsApp while seated", "patient phone waiting", "phone_notification", "motion_tracked_device"),
            ("85mm f/1.4", "rack_focus", "Clean wall-mounted OPD token display updating automatically", "doctor tablet clinic", "keyboard_typing", "motion_tracked_device"),
            ("50mm f/2.0", "slow_dolly_right", "Doctor reviewing digital patient file cleanly on desk monitor", "doctor desk computer", "keyboard_typing", "motion_tracked_device"),
            ("35mm f/2.0", "handheld_micro_shake", "Reception staff printing receipt smoothly with zero queue", "hospital desk staff", "thermal_printer", "none"),
            ("85mm f/1.8", "static_shallow_dof", "Calm clinic corridor with organized patient flow", "modern hospital corridor", "room_tone", "none"),
        ],
        "crm_erp_platforms": [
            ("35mm f/2.0", "handheld_push_in", "Indian SME office desk with natural window light and ledger books", "office desk laptop", "room_tone", "none"),
            ("50mm f/1.8", "over_the_shoulder", "Sales manager reviewing live CRM follow-up pipeline on laptop", "business analytics laptop", "keyboard_typing", "motion_tracked_device"),
            ("85mm f/1.4", "rack_focus_to_phone", "Automated WhatsApp reminder alert popping up on manager phone", "business phone notification", "phone_notification", "motion_tracked_device"),
            ("35mm f/2.0", "slow_dolly_left", "Warehouse / dispatch counter checking synced stock levels", "warehouse inventory tablet", "keyboard_typing", "motion_tracked_device"),
            ("50mm f/1.8", "handheld_micro_shake", "Branch tally and GST invoice export on clean monitor", "accounting office screen", "thermal_printer", "none"),
            ("85mm f/1.4", "slow_push_in", "Founder wrapping up work on time with live mobile dashboard", "entrepreneur office", "room_tone", "none"),
        ],
        "growth_ads_review_funnels": [
            ("35mm f/2.0", "handheld_push_in", "Busy Indian retail/cafe counter as customer finishes payment", "customer paying counter", "room_tone", "none"),
            ("85mm f/1.4", "rack_focus_to_phone", "Instant WhatsApp thank-you & 1-tap Google review link arriving", "smartphone notification hand", "phone_notification", "motion_tracked_device"),
            ("50mm f/1.8", "over_the_shoulder", "Customer tapping 5-star review in under 5 seconds", "person smartphone cafe", "keyboard_typing", "motion_tracked_device"),
            ("35mm f/2.0", "slow_dolly_right", "Walk-in crowd entering local storefront with warm evening light", "storefront customers walking", "room_tone", "none"),
            ("50mm f/2.0", "handheld_micro_shake", "Owner seeing steady Meta ad leads + review spike on dashboard", "marketing dashboard laptop", "phone_notification", "motion_tracked_device"),
            ("85mm f/1.8", "static_shallow_dof", "Happy customer returning with automated WhatsApp loyalty coupon", "cafe customer smiling", "room_tone", "none"),
        ],
    }

    chosen = queries_by_service.get(mapped_service["service_id"], queries_by_service["whatsapp_ai_bots"])
    shots = [
        {
            "shot_id": idx + 1,
            "lens": lens,
            "camera_move": move,
            "location_desc": loc,
            "lighting": "Natural daylight window + warm practical tungsten, organic shadows",
            "stock_query": query,
            "foley_cue": foley,
            "ui_overlay_mode": ui_mode,
        }
        for idx, (lens, move, loc, query, foley, ui_mode) in enumerate(chosen)
    ]

    return {
        "color_grade_profile": "kodak-teal-graphite",
        "film_grain": "subtle_35mm_organic",
        "shots": shots,
        "shot_signature": sha256_norm("|".join(s["location_desc"] for s in shots)),
    }
