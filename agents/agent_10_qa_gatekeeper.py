"""Sub-Agent 10: Strict Quality Assurance (Anti-AI Gatekeeper)."""

from __future__ import annotations

from typing import Any

from .common import BANNED_AI_PHRASES, BANNED_VISUAL_MOTIFS, TECHHANU_SERVICES, call_gemini_json


def run(
    *,
    format_type: str,
    mapped_service: dict[str, Any],
    script_output: dict[str, Any],
    cine_output: dict[str, Any],
    edit_output: dict[str, Any],
    thumb_output: dict[str, Any],
    rep_check: dict[str, Any],
    dry_run: bool = False,
) -> dict[str, Any]:
    issues: list[str] = []

    # 1) Zero-Repetition Check
    if not rep_check.get("passed", False):
        issues.append(f"Repetition detected: {rep_check.get('collisions')}")

    # 2) Strict TechHanu Service Scope Check
    valid_ids = {s["service_id"] for s in TECHHANU_SERVICES}
    if mapped_service.get("service_id") not in valid_ids:
        issues.append("Topic is outside TechHanu core services.")

    # 3) Anti-AI Script & Copy Audit
    combined_copy = " ".join([
        script_output.get("hook_line", ""),
        script_output.get("voiceover_script", ""),
        script_output.get("caption", ""),
        thumb_output.get("cover_headline", ""),
    ]).lower()

    for phrase in BANNED_AI_PHRASES:
        if phrase in combined_copy:
            issues.append(f"Banned robotic/AI phrase found: '{phrase}'")

    # 4) Anti-AI Visual Motif Audit
    visual_blob = " ".join([
        str(cine_output.get("shots", [])),
        str(cine_output.get("color_grade_profile", "")),
        str(thumb_output.get("accent_hex", "")),
    ]).lower()
    for motif in BANNED_VISUAL_MOTIFS:
        if motif in visual_blob:
            issues.append(f"Banned AI/sci-fi visual motif found: '{motif}'")

    # 5) Reel Pacing & 15s Retention Check
    if format_type == "reel":
        dur = float(edit_output.get("audio_duration_sec", 0))
        if dur < 14.0:
            issues.append(f"Reel audio too short ({dur:.1f}s) — must hold viewers past 15s mark.")
        avg_cut = float(edit_output.get("avg_cut_sec", 99))
        if avg_cut > 2.25:
            issues.append(f"Cut pacing too slow ({avg_cut}s avg) — target 1.2s–2.0s cuts.")
        if not edit_output.get("voiceover_file"):
            issues.append("Missing voiceover track.")

    # 6) Optional Gemini Semantic Anti-AI Audit when online
    if not issues and not dry_run:
        prompt = f"""You are Sub-Agent 10 (Strict Anti-AI Quality Gatekeeper) for TechHanu (@techhanu.io).
Audit this production package. Reject ONLY if it feels robotic, generic motivational fluff, off-brand, or neon/sci-fi AI slop.
Hook: {script_output.get('hook_line')}
Script: {script_output.get('voiceover_script')}
Cinematography: {cine_output.get('color_grade_profile')} / {len(cine_output.get('shots', []))} shots
Thumbnail: {thumb_output.get('cover_headline')}

Return ONLY valid JSON:
{{"approved": true, "score_out_of_10": 9, "reason": "Short commercial QA verdict", "revision_notes": ""}}"""
        sem = call_gemini_json(prompt, temperature=0.2, dry_run=dry_run)
        if sem and sem.get("approved") is False:
            issues.append(sem.get("revision_notes") or sem.get("reason") or "Failed semantic Anti-AI QA check.")

    approved = len(issues) == 0
    return {
        "approved": approved,
        "issues": issues,
        "revision_notes": "; ".join(issues),
        "qa_badge": "CINEMA_GRADE_APPROVED" if approved else "REVISION_REQUIRED",
    }
