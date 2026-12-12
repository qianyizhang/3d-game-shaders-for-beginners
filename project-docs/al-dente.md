# Al Dente

A fictional diner winds, lifts and eats a forkful of spaghetti in one seven-second
camera move. The [scene recipe](../dcc/shorts/al_dente/film.py) is the editable
master for this independent Blender short. It has no Shader Lab dependency or
gallery pin. The local MP4 and packed `Al Dente.blend` are in
`.artifacts/al-dente/` on the render machine.

## Source and rights

| Material | Origin and use |
| --- | --- |
| Base mesh, morphs and skin weights | [MakeHuman at a8bc2d54](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data), [CC0 assets](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md). The original body is cropped and reposed for this shot. |
| Skin, shirt, teeth and tongue | [MakeHuman system assets](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) by the MakeHuman contributors, including Data Collection AB, Joel Palmius and Jonas Hauquier. [CC0 packs](https://static.makehumancommunity.org/assets/assetpacks/). |
| Expression targets | Mika Suominen, [Faceunits 01](https://static.makehumancommunity.org/assets/assetpacks/faceunits01.html), CC0. The performance combines these with a jaw correction and original eye motion. |
| Restaurant room tone | stephan, [Restaurant ambience](https://commons.wikimedia.org/wiki/File:Restaurant_ambience.ogg), public domain. Two filtered excerpts run beneath synthesized Foley. |
| Original work for this short | The diner design, motion, groom, eyes, food, cutlery, room, lighting, camera and Foley come from the local recipes. Kept for local use. No third-party performance, reference footage or mill conversion is included. |

## Replay

The packed file carries the geometry, textures, animation and stereo mix. The
camera starts on the plate at frame 1. The saved view opens near the bite.
Use a rendered camera view for the final materials. The torso, hand and mouth
use baked shape keys. Retiming the action is easiest in
[motion.py](../dcc/shorts/al_dente/motion.py), followed by a rebuild.

The plate is a settled mesh. The forkful is choreographed in utensil and lip
coordinates, with the four free ends integrated at 96 Hz. The wrapped portion
is removed once inside the mouth. This is a shot-specific animation with
simplified contact and no internal swallowing simulation.

### Rebuild from source

Tested on macOS with Blender 5.2.3, the bundled Cycles renderer, FFmpeg 8.1
with libx264, and Python 3.12 with NumPy 2.5.5 and SciPy 1.18.1. Run from the
repository root. Set `BLENDER` to the Blender executable. Keep the archives
named `makehuman.zip`, `system.zip` and `faceunits.zip` in `$out/inputs/` using
the URLs and digests in [prep.py](../dcc/shorts/al_dente/prep.py). Save the
[original recording](https://upload.wikimedia.org/wikipedia/commons/b/b5/Restaurant_ambience.ogg)
as `$out/inputs/restaurant.ogg`. The audio recipe verifies its digest.

```sh
out=.artifacts/al-dente-rebuild
src=dcc/shorts/al_dente
python3.12 "$src/prep.py" "$out/inputs" "$out/stage"
python3.12 "$src/check.py" "$out/stage"
python3.12 "$src/sound.py" "$out/inputs/restaurant.ogg" "$out/mix.wav"
"$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$src/film.py" -- "$out" --source "$out/stage" --mix "$out/mix.wav" --save
for first in $(seq 1 12 168)
do
  last=$((first + 11))
  if [ "$last" -gt 168 ]; then last=168; fi
  "$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python "$src/film.py" -- "$out/frames" --load "$out/Al Dente.blend" \
    --frames $(seq "$first" "$last") --width 1920 --samples 96 || break
done
python3.12 "$src/encode.py" "$out/frames" "$out/mix.wav" "$out/al-dente.mp4"
```

On the render Mac, a single 1080p Metal session stalled while waiting for a
shader on frame 30. The saved scene can be reopened for any range. Use the first
missing frame to resume and keep the last frame at 168. For example, to
recover a single frame, pass `--frames 30 --width 1920 --samples 96`.
The smaller preview rendered in one pass with `--all --width 768 --samples 16`
in a separate folder.

Check the lift, the empty fork withdrawing and the last strand clearing the lip. The encoder
requires a complete 168-frame sequence and verifies both tracks before
replacing an existing movie.
