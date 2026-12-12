"""Build the two portrait takes in Blender and render selected frames."""

from pathlib import Path
import sys
import argparse
import bpy

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "al_dente"))
import film
import look
import noodles
import supper
import studio
from timing import take
from cues import END, HERO, FPS


def build(source, frames, comic):
    takes = [take(f, comic) for f in frames]
    sc = look.set_up(takes, comic)
    look.actor(takes, source, comic)
    col = studio.group("02   |   Spaghetti")
    food = supper.wheat()
    ramp = next(n for n in food.node_tree.nodes if n.type == "VALTORGB").color_ramp
    for el, hue in zip(ramp.elements, ["ac5509", "d67716", "ed9d33", "ffcb69"], strict=True):
        el.color = studio.color(hue)
    supper.plate(col, source, food)
    if comic:
        import handful

        handful.build(col, takes)
    else:
        supper.silverware(col, takes)
        noodles.animate(col, takes, food)
    return sc


def run():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--frames", nargs="+", type=int, default=[])
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--comic", action="store_true")
    p.add_argument("--load", type=Path)
    p.add_argument("--save", action="store_true")
    p.add_argument("--cpu", action="store_true")
    p.add_argument("--audio", type=Path)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if a.save and a.load:
        p.error("Choose --load or --save")
    if not a.frames and not a.save:
        p.error("Choose --frames or --save")
    if a.width < 32 or a.width % 2 or a.samples < 1:
        p.error("Invalid width or sample count")
    full = range(1, END + 1)
    if any(f not in full for f in a.frames):
        p.error("Outside the take")
    a.out = a.out.resolve()
    a.out.mkdir(exist_ok=True, parents=True)
    if a.load:
        bpy.ops.wm.open_mainfile(filepath=str(a.load.resolve()), use_scripts=False)
        sc = bpy.context.scene
        if (sc.frame_start, sc.frame_end, sc.render.fps, sc.render.fps_base) != (1, END, FPS, 1):
            p.error(f"Use a {FPS} fps scene covering frames 1 through {END}")
    else:
        sc = build(a.source.resolve(), full if a.save else sorted(set(a.frames)), a.comic)
    if a.save:
        if a.audio:
            editor = sc.sequence_editor_create()
            editor.strips.new_sound("Foley", str(a.audio.resolve()), 1, 1)
            sc.render.use_sequencer = False
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    v = area.spaces.active
                    v.region_3d.view_perspective = "CAMERA"
                    v.region_3d.view_camera_zoom = 9
                    v.overlay.show_overlays = False
                    v.shading.color_type = "MATERIAL"
        sc.frame_set(HERO)
        bpy.ops.file.pack_all()
        sc.render.filepath = "//frames/"
        bpy.ops.wm.save_as_mainfile(
            filepath=str(a.out / ("Handful.blend" if a.comic else "Forkful.blend")), compress=True
        )
    if not a.cpu and a.frames:
        film.device(sc)
    sc.render.resolution_x = sc.render.resolution_y = a.width
    sc.cycles.samples = a.samples
    if len(a.frames) == 1 and not a.load:
        sc.render.use_motion_blur = False
    for f in a.frames:
        sc.frame_set(f)
        sc.render.filepath = str(a.out / f"{f:04d}.png")
        print("Rendering", f, sc.cycles.device, flush=True)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    run()
