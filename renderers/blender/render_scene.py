"""
Blender 3D vertical 9:16 (1080x1920) studio background/intro renderer for @techhanu.io.

Usage:
  blender --background --python renderers/blender/render_scene.py
"""

import json
import math
from pathlib import Path

try:
    import bpy
except ImportError as exc:
    raise SystemExit("This script must be executed inside Blender: blender --background --python renderers/blender/render_scene.py") from exc

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CONTENT_PATH = ROOT_DIR / "output" / "content.json"
OUT_VIDEO = ROOT_DIR / "output" / "reel.mp4"


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(scene: "bpy.types.Scene", total_frames: int = 150) -> None:
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = str(OUT_VIDEO)


def build_studio_scene(title_text: str) -> None:
    scene = bpy.context.scene

    # Dark studio world background
    world = bpy.data.worlds.new("TechHanuWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.015, 0.025, 0.055, 1.0)
        bg.inputs[1].default_value = 1.0

    # Camera framed for vertical 9:16
    cam_data = bpy.data.cameras.new("ReelCamera")
    cam_obj = bpy.data.objects.new("ReelCamera", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -7.5, 0.4)
    cam_obj.rotation_euler = (math.radians(88), 0.0, 0.0)
    scene.camera = cam_obj

    # Key light
    light_data = bpy.data.lights.new("KeyLight", type="AREA")
    light_data.energy = 350
    light_data.color = (0.25, 0.75, 1.0)
    light_obj = bpy.data.objects.new("KeyLight", light_data)
    scene.collection.objects.link(light_obj)
    light_obj.location = (3.5, -4.5, 4.0)

    # 3D floating studio emblem
    bpy.ops.mesh.primitive_cube_add(size=1.8, location=(0.0, 0.0, 1.1))
    cube = bpy.context.active_object
    cube.rotation_euler = (math.radians(20), math.radians(30), 0.0)
    cube.keyframe_insert(data_path="rotation_euler", frame=1)
    cube.rotation_euler = (math.radians(20), math.radians(390), 0.0)
    cube.keyframe_insert(data_path="rotation_euler", frame=150)

    # 3D handle text
    bpy.ops.object.text_add(location=(0.0, 0.0, -1.2))
    txt = bpy.context.active_object
    txt.data.body = f"@techhanu.io\n{title_text[:28]}"
    txt.data.align_x = "CENTER"
    txt.data.size = 0.45
    txt.data.extrude = 0.04
    txt.rotation_euler = (math.radians(90), 0.0, 0.0)


def main() -> None:
    title = "TechHanu Instagram Studio"
    if CONTENT_PATH.is_file():
        data = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))
        title = data.get("topic") or title

    OUT_VIDEO.parent.mkdir(parents=True, exist_ok=True)
    reset_scene()
    setup_render(bpy.context.scene)
    build_studio_scene(title)
    bpy.ops.render.render(animation=True)
    print(f"[ok] Blender rendered 9:16 video to {OUT_VIDEO}")


if __name__ == "__main__":
    main()
