"""
OpenMontage Bridge & Render Runner for TechHanu Instagram Studio.

Routes all Reel, Thumbnail, Feed Post, and Story renders through OpenMontage's
remotion-composer + FFmpeg commercial color grade / film grain pipeline.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output"
OPENMONTAGE_DIR = ROOT_DIR / os.environ.get("OPENMONTAGE_DIR", "openmontage")
COMPOSER_DIR = OPENMONTAGE_DIR / "remotion-composer"
PUBLIC_ASSETS_DIR = COMPOSER_DIR / "public" / "techhanu_assets"


def _ffmpeg() -> str:
    return shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()


def _extract_cover_frame_from_clip(clip_path: Path, out_jpg: Path) -> str | None:
    if not clip_path.is_file():
        return None
    proc = subprocess.run(
        [_ffmpeg(), "-y", "-ss", "0.5", "-i", str(clip_path), "-frames:v", "1", str(out_jpg)],
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0 and out_jpg.is_file():
        return f"techhanu_assets/{out_jpg.name}"
    return None


def stage_assets_for_openmontage(production_plan: dict[str, Any]) -> dict[str, Any]:
    """Copy B-roll, voiceover, and Foley assets into OpenMontage remotion-composer/public."""
    PUBLIC_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old in PUBLIC_ASSETS_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    edit = production_plan["edit"]
    asset_info = production_plan["assets"]

    # Stage voiceover
    vo_rel = ""
    vo_src = ROOT_DIR / edit["voiceover_file"]
    if vo_src.is_file():
        shutil.copy2(vo_src, PUBLIC_ASSETS_DIR / vo_src.name)
        vo_rel = f"techhanu_assets/{vo_src.name}"

    # Stage Foley files
    foley_map: dict[str, str] = {}
    for cue, rel_path in (edit.get("foley_files") or {}).items():
        src = ROOT_DIR / rel_path
        if src.is_file():
            shutil.copy2(src, PUBLIC_ASSETS_DIR / src.name)
            foley_map[cue] = f"techhanu_assets/{src.name}"

    # Stage B-roll clips and rewrite clip_file to staticFile-compatible relative path
    clip_rel_map: dict[str, str] = {}
    first_frame_rel = None
    for idx, clip in enumerate(asset_info.get("clips") or []):
        src = ROOT_DIR / clip["file"]
        if src.is_file():
            dst_name = f"broll_{idx + 1}.mp4"
            shutil.copy2(src, PUBLIC_ASSETS_DIR / dst_name)
            rel = f"techhanu_assets/{dst_name}"
            clip_rel_map[clip["file"]] = rel
            if first_frame_rel is None:
                first_frame_rel = _extract_cover_frame_from_clip(src, PUBLIC_ASSETS_DIR / "cover_bg.jpg")

    cuts = []
    for c in edit.get("cuts") or []:
        copied = dict(c)
        copied["clip_file"] = clip_rel_map.get(c["clip_file"], "")
        cuts.append(copied)

    foley_events = []
    for ev in edit.get("foley_events") or []:
        copied = dict(ev)
        if ev["cue"] in foley_map:
            copied["file"] = foley_map[ev["cue"]]
            foley_events.append(copied)

    return {
        "vo_rel": vo_rel,
        "room_tone_rel": foley_map.get("room_tone"),
        "cuts": cuts,
        "foley_events": foley_events,
        "cover_bg_rel": first_frame_rel,
    }


def _remotion_available() -> bool:
    return bool(shutil.which("npx") and (COMPOSER_DIR / "node_modules" / "@remotion").exists())


def _apply_commercial_post_grade(raw_mp4: Path, final_mp4: Path) -> None:
    """Apply subtle Kodak teal-graphite commercial finish + faststart via FFmpeg."""
    vf = (
        "colorbalance=rs=-0.015:gs=0.0:bs=0.03:rh=0.03:gh=0.01:bh=-0.03,"
        "eq=contrast=1.04:saturation=0.95,"
        "format=yuv420p"
    )
    subprocess.run(
        [
            _ffmpeg(), "-y", "-i", str(raw_mp4),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "medium", "-crf", "21",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            str(final_mp4),
        ],
        check=True,
        capture_output=True,
    )


def _render_fallback_still(
    out_path: Path,
    width: int,
    height: int,
    badge: str,
    headline: str,
    subline: str,
    bg_rel: str | None = None,
) -> None:
    """Deterministic PIL high-CTR still fallback when Remotion node_modules are absent."""
    import textwrap

    def ascii_safe(txt: str) -> str:
        return (
            txt.replace("•", "|")
            .replace("—", "-")
            .replace("–", "-")
            .replace("₹", "Rs.")
        )

    img = Image.new("RGB", (width, height), (14, 18, 22))
    if bg_rel:
        bg_path = COMPOSER_DIR / "public" / bg_rel
        if bg_path.is_file():
            try:
                bg = Image.open(bg_path).convert("RGB").resize((width, height))
                dark = Image.new("RGB", (width, height), (10, 14, 18))
                img = Image.blend(bg, dark, 0.72)
            except Exception:
                pass

    draw = ImageDraw.Draw(img)
    font_lg = ImageFont.load_default(size=max(46, width // 15))
    font_md = ImageFont.load_default(size=max(26, width // 34))
    font_sm = ImageFont.load_default(size=max(20, width // 44))

    clean_badge = ascii_safe(badge)
    clean_head = ascii_safe(headline).upper()
    clean_sub = ascii_safe(subline)

    # Badge bar
    draw.rectangle([(64, 96), (64 + min(width - 128, 560), 152)], fill=(224, 159, 62))
    draw.text((84, 112), clean_badge[:38], fill=(17, 21, 24), font=font_sm)
    draw.text((width - 250, 112), "@techhanu.io", fill=(244, 241, 234), font=font_sm)

    # Amber vertical rule + cleanly wrapped headline
    head_lines = textwrap.wrap(clean_head, width=18)[:4]
    rule_top = int(height * 0.40)
    rule_height = max(180, len(head_lines) * 84 + 20)
    draw.rectangle([(64, rule_top), (76, rule_top + rule_height)], fill=(224, 159, 62))

    y_cursor = rule_top
    for ln in head_lines:
        draw.text((100, y_cursor), ln, fill=(244, 241, 234), font=font_lg)
        y_cursor += 84

    sub_lines = textwrap.wrap(clean_sub, width=42)[:2]
    y_sub = y_cursor + 24
    for sl in sub_lines:
        draw.text((100, y_sub), sl, fill=(203, 213, 225), font=font_md)
        y_sub += 40

    draw.line([(64, height - 120), (width - 64, height - 120)], fill=(60, 70, 82), width=2)
    draw.text((64, height - 92), "TECHHANU | WHATSAPP AI | POS | CRM", fill=(156, 163, 175), font=font_sm)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, quality=94)


def _render_fallback_reel_ffmpeg(staged: dict[str, Any], out_mp4: Path, vo_path: Path) -> None:
    """FFmpeg-only cinema cut stitch fallback when Remotion node_modules are absent."""
    cuts = staged["cuts"]
    concat_file = OUTPUT_DIR / "broll" / "concat_fallback.txt"
    lines = []
    for c in cuts:
        clip_rel = c["clip_file"].replace("techhanu_assets/", "")
        clip_abs = PUBLIC_ASSETS_DIR / clip_rel
        if clip_abs.is_file():
            lines.append(f"file '{str(clip_abs).replace(chr(92), '/')}'")
            lines.append(f"duration {c['duration_sec']:.2f}")
    if not lines:
        raise RuntimeError("No B-roll clips staged for fallback render.")
    concat_file.write_text("\n".join(lines), encoding="utf-8")

    args = [_ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file)]
    if vo_path.is_file():
        args.extend(["-i", str(vo_path), "-c:a", "aac", "-b:a", "192k", "-shortest"])
    args.extend(["-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "23", str(out_mp4)])
    subprocess.run(args, check=True, capture_output=True)


def render_production(production_plan: dict[str, Any], *, sample_frames_only: bool = False) -> dict[str, Any]:
    """Render Reel/Thumbnail/Feed/Story through OpenMontage (with safe local fallback)."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["python", str(ROOT_DIR / "scripts" / "bootstrap_openmontage.py"), "--skip-npm"], check=True)

    staged = stage_assets_for_openmontage(production_plan)
    fmt = production_plan["format"]
    svc = production_plan["service"]
    script = production_plan["script"]
    thumb = production_plan["thumbnail"]
    edit = production_plan["edit"]
    assets = production_plan["assets"]
    strategy = production_plan["strategy"]

    use_remotion = _remotion_available()
    npx = shutil.which("npx") or "npx"
    rendered: dict[str, Any] = {"engine": "openmontage-remotion" if use_remotion else "openmontage-ffmpeg-fallback", "files": []}

    # Always render High-CTR Thumbnail (1080x1920)
    thumb_props = {
        "headline": thumb["cover_headline"],
        "subline": thumb["cover_subline"],
        "badge": thumb["cover_badge"],
        "backgroundImage": staged["cover_bg_rel"],
        "aspect": "9:16",
    }
    thumb_props_path = OUTPUT_DIR / "thumb_props.json"
    thumb_props_path.write_text(json.dumps(thumb_props, indent=2), encoding="utf-8")
    thumb_out = OUTPUT_DIR / "thumbnail.png"

    if use_remotion:
        subprocess.run(
            [npx, "remotion", "still", "src/index.tsx", "TechHanuThumbnail", str(thumb_out), f"--props={thumb_props_path}"],
            cwd=COMPOSER_DIR,
            check=True,
        )
    else:
        _render_fallback_still(thumb_out, 1080, 1920, thumb["cover_badge"], thumb["cover_headline"], thumb["cover_subline"], staged["cover_bg_rel"])
    rendered["thumbnail"] = str(thumb_out.relative_to(ROOT_DIR))
    rendered["files"].append(rendered["thumbnail"])

    if fmt == "reel":
        reel_props = {
            "topic": svc["service_name"],
            "vertical": svc["industry_vertical"],
            "hook": script["hook_line"],
            "ctaKeyword": strategy.get("cta_trigger_word", "DEMO"),
            "colorGrade": "kodak-teal-graphite",
            "grainOpacity": 0.045,
            "durationSec": edit["audio_duration_sec"],
            "cuts": staged["cuts"],
            "captions": edit["words"],
            "uiShowcaseType": assets["ui_showcase_type"],
            "productOverlay": assets["product_ui"],
            "audioFile": staged["vo_rel"],
            "roomToneFile": staged["room_tone_rel"],
            "foleyEvents": staged["foley_events"],
        }
        reel_props_path = OUTPUT_DIR / "reel_props.json"
        reel_props_path.write_text(json.dumps(reel_props, indent=2, ensure_ascii=False), encoding="utf-8")
        raw_reel = OUTPUT_DIR / "reel_raw.mp4"
        final_reel = OUTPUT_DIR / "reel.mp4"

        if sample_frames_only:
            # Render 3 sample inspection frames at t=1s, 6s, 14s
            sample_paths = []
            for idx, sec in enumerate([1, 6, 14], start=1):
                frame_out = OUTPUT_DIR / f"sample_frame_{idx}.png"
                if use_remotion:
                    subprocess.run(
                        [
                            npx, "remotion", "still", "src/index.tsx", "TechHanuCinemaReel",
                            str(frame_out), f"--frame={sec * 30}", f"--props={reel_props_path}",
                        ],
                        cwd=COMPOSER_DIR,
                        check=True,
                    )
                else:
                    _render_fallback_still(
                        frame_out,
                        1080,
                        1920,
                        f"BEAT {idx} | {svc['industry_vertical'].upper()}",
                        script["hook_line"],
                        assets["product_ui"].get("bot_reply", svc["techhanu_solution"]),
                        staged["cover_bg_rel"],
                    )
                sample_paths.append(str(frame_out.relative_to(ROOT_DIR)))
            rendered["sample_frames"] = sample_paths
            rendered["files"].extend(sample_paths)
        else:
            if use_remotion:
                subprocess.run(
                    [npx, "remotion", "render", "src/index.tsx", "TechHanuCinemaReel", str(raw_reel), f"--props={reel_props_path}"],
                    cwd=COMPOSER_DIR,
                    check=True,
                )
            else:
                _render_fallback_reel_ffmpeg(staged, raw_reel, ROOT_DIR / edit["voiceover_file"])
            _apply_commercial_post_grade(raw_reel, final_reel)
            raw_reel.unlink(missing_ok=True)
            rendered["reel"] = str(final_reel.relative_to(ROOT_DIR))
            rendered["files"].append(rendered["reel"])

    elif fmt == "feed_post":
        slides = script.get("feed_carousel_slides") or []
        slide_files = []
        for idx, sl in enumerate(slides[:3], start=1):
            slide_props = {
                "slideIndex": idx,
                "totalSlides": min(len(slides), 3),
                "eyebrow": sl.get("eyebrow", "TECHHANU"),
                "headline": sl.get("headline", script["hook_line"]),
                "body": sl.get("body", svc["techhanu_solution"]),
                "metricBox": sl.get("metric", svc["measurable_outcome"]),
                "backgroundImage": staged["cover_bg_rel"],
            }
            sp_path = OUTPUT_DIR / f"feed_slide_{idx}_props.json"
            sp_path.write_text(json.dumps(slide_props, indent=2), encoding="utf-8")
            out_png = OUTPUT_DIR / f"feed_slide_{idx}.png"
            if use_remotion:
                subprocess.run(
                    [npx, "remotion", "still", "src/index.tsx", "TechHanuFeedSlide", str(out_png), f"--props={sp_path}"],
                    cwd=COMPOSER_DIR,
                    check=True,
                )
            else:
                _render_fallback_still(out_png, 1080, 1350, slide_props["eyebrow"], slide_props["headline"], slide_props["metricBox"], staged["cover_bg_rel"])
            slide_files.append(str(out_png.relative_to(ROOT_DIR)))
        rendered["feed_slides"] = slide_files
        rendered["files"].extend(slide_files)

    elif fmt == "story":
        st = script.get("story_copy") or {}
        story_props = {
            "tag": st.get("tag", "TECHHANU IN ACTION"),
            "headline": st.get("headline", script["hook_line"]),
            "subtext": st.get("subtext", svc["techhanu_solution"]),
            "pollQuestion": st.get("poll_question", "Automate this in your business?"),
            "pollOptions": st.get("poll_options", ["YES — DM DEMO", "SHOW PREVIEW"]),
            "backgroundImage": staged["cover_bg_rel"],
        }
        st_path = OUTPUT_DIR / "story_props.json"
        st_path.write_text(json.dumps(story_props, indent=2), encoding="utf-8")
        story_png = OUTPUT_DIR / "story.png"
        if use_remotion:
            subprocess.run(
                [npx, "remotion", "still", "src/index.tsx", "TechHanuStory", str(story_png), f"--props={st_path}"],
                cwd=COMPOSER_DIR,
                check=True,
            )
        else:
            _render_fallback_still(story_png, 1080, 1920, story_props["tag"], story_props["headline"], story_props["subtext"], staged["cover_bg_rel"])
        rendered["story"] = str(story_png.relative_to(ROOT_DIR))
        rendered["files"].append(rendered["story"])

    return rendered
