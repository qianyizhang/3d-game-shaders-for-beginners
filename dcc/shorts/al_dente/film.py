"""Build the shot, bake an editable .blend, or render a selected frame range."""

import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import dining_room
import motion
import portrait
import studio
import supper
import groom


def make(source, frames):
    sc = studio.setup()
    takes = [motion.action(i) for i in frames]
    studio.lights()
    dining_room.build()
    studio.camera(studio.group("00   |   Cinematography"), takes)
    actor, head = portrait.build(takes, source)
    groom.build(actor, head, takes)
    supper.build(takes, source)
    return sc


def device(sc):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
    except TypeError:
        return
    prefs.refresh_devices()
    if any(d.type == "METAL" for d in prefs.devices):
        for d in prefs.devices:
            d.use = d.type == "METAL"
        sc.cycles.device = "GPU"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--source", type=Path, default=Path(".artifacts/al-dente/stage"))
    p.add_argument("--save", action="store_true")
    p.add_argument("--mix", type=Path)
    p.add_argument("--load", type=Path)
    p.add_argument("--width", type=int, default=800)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--frames", nargs="+", type=int)
    p.add_argument("--cpu", action="store_true")
    p.add_argument("--all", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.width < 16 or args.width % 16 or args.samples <= 0:
        p.error("Choose a positive sample count and a width divisible by 16.")
    if args.save and args.load:
        p.error("Build a new file with --save or reopen a packed one with --load.")
    if args.mix and not args.save:
        p.error("--mix is packed into the scene with --save.")
    if args.all and args.frames:
        p.error("Choose --all or a list of --frames.")
    out = args.out.resolve()
    full = range(1, motion.LAST + 1)
    frames = sorted(set(args.frames or []))
    if args.all:
        frames = full
    if not (frames or args.save):
        p.error("Use --save, --frames or --all.")
    if any(f not in full for f in frames):
        p.error("Frame outside the performance.")
    out.mkdir(parents=True, exist_ok=True)
    if args.load:
        bpy.ops.wm.open_mainfile(filepath=str(args.load.resolve()), use_scripts=False)
        sc = bpy.context.scene
    else:
        sc = make(args.source.resolve(), full if args.save else frames)
    if args.save:
        if args.mix:
            editor = sc.sequence_editor_create()
            editor.strips.new_sound("Bistro", str(args.mix.resolve()), 1, 1)
            sc.render.use_sequencer = False
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    view = area.spaces.active
                    view.region_3d.view_perspective = "CAMERA"
                    view.region_3d.view_camera_zoom = 8
                    view.overlay.show_overlays = False
                    view.shading.color_type = "MATERIAL"
        sc.frame_set(63)
        bpy.ops.file.pack_all()
        sc.render.filepath = "//frames/"
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "Al Dente.blend"), compress=True)
    if not frames:
        return
    if not args.cpu:
        device(sc)
    sc.render.resolution_x = args.width
    sc.render.resolution_y = round(args.width * 9 / 16)
    sc.cycles.samples = args.samples
    for f in frames:
        sc.frame_set(f)
        print(f"Frame {f:04d} • {sc.cycles.device}", flush=True)
        sc.render.filepath = str(out / f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
