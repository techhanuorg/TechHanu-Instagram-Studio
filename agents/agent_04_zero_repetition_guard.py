"""Sub-Agent 4: Zero-Repetition Guard (Queries content_registry.json)."""

from __future__ import annotations

from typing import Any

from .common import normalize_text, sha256_norm


def run(
    *,
    mapped_service: dict[str, Any],
    registry: dict[str, Any],
    candidate_hook: str = "",
    candidate_script: str = "",
    candidate_shots: list[str] | None = None,
) -> dict[str, Any]:
    """Audit candidate topic, hook, script, and shot sequence against content_registry.json."""
    used_keys = set(registry.get("used_topic_keys") or [])
    used_hooks = {normalize_text(h) for h in (registry.get("used_hooks") or [])}
    used_hashes = set(registry.get("used_script_hashes") or [])
    used_shots = set(registry.get("used_shot_sequences") or [])

    topic_key = mapped_service.get("topic_key", "")
    collisions: list[str] = []

    if topic_key in used_keys:
        collisions.append(f"topic_key:{topic_key}")
    if candidate_hook and normalize_text(candidate_hook) in used_hooks:
        collisions.append("hook_duplicate")
    if candidate_script and sha256_norm(candidate_script) in used_hashes:
        collisions.append("script_duplicate")

    shot_sig = ""
    if candidate_shots:
        shot_sig = sha256_norm("|".join(candidate_shots))
        if shot_sig in used_shots:
            collisions.append("shot_sequence_duplicate")

    # Auto-mutate topic_key if only topic_key collided before script generation
    if collisions == [f"topic_key:{topic_key}"]:
        suffix = len(used_keys) + 1
        mutated_key = f"{topic_key}_v{suffix}"
        while mutated_key in used_keys:
            suffix += 1
            mutated_key = f"{topic_key}_v{suffix}"
        mapped_service["topic_key"] = mutated_key
        collisions = []

    return {
        "passed": len(collisions) == 0,
        "collisions": collisions,
        "verified_topic_key": mapped_service.get("topic_key"),
        "script_hash": sha256_norm(candidate_script) if candidate_script else "",
        "shot_signature": shot_sig,
    }
