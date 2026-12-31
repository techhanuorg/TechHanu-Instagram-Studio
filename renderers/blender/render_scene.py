"""
Blender CPU-lightweight 3D studio backdrop renderer (1080x1920, 9:16) for @techhanu.io.

Usage:
  blender --background --python renderers/blender/render_scene.py -- --out output/blender_bg.mp4
"""

import json
import math
import sys
from pathlib import Path

try:
    import bpy
except ImportError as exc:
    raise SystemExit("Run inside Blender: blender --background --python renderers/blender/render_scene.py") from exc

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CONTENT_PATH = ROOT_DIR / "output" / "content.json"
DEFAULT_OUT = ROOT_DIR / "output" / "blender_bg.mp4"


def parse_out_arg() -> Path:
    if "--" in sys.argv:
        extra = sys.argv[sys.argv.index("--") + 1 :]
        for idx, tok in enumerate(extra):
            if tok == "--out" and idx + 1 < len(extra):
                return Path(extra[idx + 1]).resolve()
    return DEFAULT_OUT


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(scene: "bpy.types.Scene", out_path: Path, total_frames: int = 90) -> None:
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.frame_start = 1
    scene.frame_end = total_frames
    engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 8
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = str(out_path)


def build_studio_scene() -> None:
    scene = bpy.context.scene

    world = bpy.data.worlds.new("TechHanuStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.01, 0.018, 0.045, 1.0)
        bg.inputs[1].default_value = 1.0

    cam_data = bpy.data.cameras.new("StudioCamera")
    cam_obj = bpy.data.objects.new("StudioCamera", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -8.5, 0.2)
    cam_obj.rotation_euler = (math.radians(89), 0.0, 0.0)
    scene.camera = cam_obj

    light_data = bpy.data.lights.new("CyanRim", type="AREA")
    light_data.energy = 260
    light_data.color = (0.2, 0.72, 1.0)
    light_obj = bpy.data.objects.new("CyanRim", light_data)
    scene.collection.objects.link(light_obj)
    light_obj.location = (3.8, -4.0, 4.2)

    bpy.ops.mesh.primitive_torus_add(major_radius=2.1, minor_radius=0.06, location=(0.0, 1.5, 0.5))
    ring = bpy.context.active_object
    ring.rotation_euler = (math.radians(65), 0.0, 0.0)
    ring.keyframe_insert(data_path="rotation_euler", frame=1)
    ring.rotation_euler = (math.radians(65), math.radians(360), 0.0)
    ring.keyframe_insert(data_path="rotation_euler", frame=90)


def main() -> None:
    out_path = parse_out_arg()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    reset_scene()
    setup_render(bpy.context.scene, out_path)
    build_studio_scene()
    bpy.ops.render.render(animation=True)
    print(f"[ok] Blender rendered CPU-lightweight backdrop to {out_path}")


if __name__ == "__main__":
    main()
