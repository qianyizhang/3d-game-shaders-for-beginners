# Handful / Forkful

Both six-second 3D parodies have 288 individually rendered poses at 48 fps.
The current local bundle is `.artifacts/second-helping/`. The earlier 24 fps
cut stays in `.artifacts/spaghetti-twins/`. Open either new packed Blender file
in rendered camera view. Frame 119 shows the fork pose. Play from frame 1.

| Movie | Scene | Action |
| --- | --- | --- |
| `forkful.mp4` | `Forkful.blend` | A glance at the lens, a bite, four strands slipping off the tines and a smile |
| `handful.mp4` | `Handful.blend` | Three lunges at the handful, puffed cheeks and a stray noodle |
| `comparison.mp4` | Both | The comic shot gets a softer, noisy finish on the left. The right keeps the full square render. |

## Source and scope

The user supplied the two-panel Will Smith spaghetti reference for this local
adaptation. The likeness is an approximation. An ImageGen portrait derived
from the right panel supplies neutral facial colour. The [local archive](imagegen-governance.md)
records the input digest, prompt and original under `spaghetti-portrait-01`.
[Complexion](../dcc/shorts/spaghetti_twins/complexion.py) checks the original
and binds colour to the mesh. Eyes, lids, hair, mouth and hands move in 3D.
There is no recorded performance or voice. Keep the media local.

The [Al Dente inputs and licenses](al-dente.md#source-and-rights) cover the
shared CC0 MakeHuman assets, expression targets and public-domain restaurant
bed. This build also uses the middle-aged male dark skin and casual suit 06
from the same system pack. The sculpt, actions, cloth, grooming, lighting,
food motion and stereo effects are specific to these shots. The contact is
choreographed. Loose loops settle into the static plate, and the comic
handful compresses with each bite.

## Rebuild

The [recipe](../dcc/shorts/spaghetti_twins/shoot.py) owns the baked scenes.
[Movement](../dcc/shorts/spaghetti_twins/timing.py) and
[facial expressions](../dcc/shorts/spaghetti_twins/expression.py) share
[cues](../dcc/shorts/spaghetti_twins/cues.py) in the original 24 Hz timebase.
One cue interval spans two rendered frames. Use `frame_at` to find a cue in
Blender. The gaze leads the eyebrow lift, the jaw shifts sideways on each
chew and the shoulders follow a separate curve. Loose noodles swing in
response to the acceleration of the hand.
The [fork](../dcc/shorts/spaghetti_twins/noodles.py) and
[handful](../dcc/shorts/spaghetti_twins/handful.py) have separate paths.

Use the [Al Dente toolchain and inputs](al-dente.md#rebuild-from-source)
from the repository root. Point `archives` at the three pinned ZIPs,
`room` at the original restaurant OGG and `BLENDER` at Blender 5.2.3.
A clean checkout also needs the archived portrait in its original location.
Reopening either packed scene for rendering requires no external art.

```sh
src=dcc/shorts/spaghetti_twins
out=.artifacts/second-helping-replay
work="$out/work"
python3.12 "$src/prepare.py" "$archives" "$work/stage"
python3.12 "$src/check.py" "$work/stage"
python3.12 "$src/mix.py" "$room" "$work"

shoot_spaghetti() {
  "$BLENDER" --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python "$src/shoot.py" -- "$work/stage" "$@"
}
shoot_spaghetti "$out" --save --audio "$work/forkful.wav"
shoot_spaghetti "$out" --comic --save --audio "$work/handful.wav"

for first in $(seq 1 12 288)
do
  last=$((first + 11))
  shoot_spaghetti "$work/forkful-master" --load "$out/Forkful.blend" \
    --width 1080 --samples 80 --frames $(seq "$first" "$last") || break
  shoot_spaghetti "$work/handful-master" --load "$out/Handful.blend" \
    --width 720 --samples 32 --frames $(seq "$first" "$last") || break
done
python3.12 "$src/finish.py" "$work" "$out"
```

For a single recovery frame, pass its number after `--frames` with the same
scene, width and sample count. [Finish](../dcc/shorts/spaghetti_twins/finish.py)
checks the frame sets and audio, then decodes each movie before replacement.
