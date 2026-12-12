# Scene and part gallery

Open the [local gallery](../.local/mill-assets/scene-gallery/index.html). It shows
the assembled weather station, lantern ferry landing, glasshouse, night market,
and water puppet yard. Each kit supports 20 shared Lab lessons and eight Lab
camera settings. The gallery shows selected views, a matched Waterline A/B,
a material study, and rendered parts. The original mill remains the default
Lab scene when its local assets are installed.

The [DCC governance](dcc-governance.md) defines the separate `dcc/` namespace
and the delivery boundary. Browse assets in the [independent DCC catalog](../dcc/README.md)
or use the Lab gallery for shader comparisons.

The scene kits are compact, authored interpretations of the [single-scene parts
lists](research/single-scenes.md). They use authored geometry and maps for stone,
timber, metal, clay, lacquer and glazed tile. Planar UVs use a shared physical
scale; wood grain follows the length of the board; curved charts wrap at tile
boundaries. The material study shows the UV checker, albedo, and flat and sampled
normals from the actual Lab buffers. No vendor files are needed to build the kits.
When present locally, concept art appears as a gallery reference and does not
appear in the renderer.
The original mill’s art and captures remain for local use.

## Run locally

On a new device, [rebuild the selected DCC payloads](dcc-governance.md#rebuild-the-current-selection)
first. Then, from the checkout root:

```sh
npm --prefix mill-shader-lab ci
python3.12 mill-shader-lab/tools/build_scene_gallery.py
npm --prefix mill-shader-lab run dev -- --port 4317 --strictPort
```

The gallery’s live links use this port. To open the weather station before
generating the gallery, use
`http://127.0.0.1:4317/?scene=/mill-assets/scene-gallery/weather-station/waterline.json`.

**Scenes** switches between prepared kits and the original mill when installed.
The full adapter run writes the scene list. The capture tool below adds thumbnail
images. Closing the picker keeps the current exercise. Following a scene link
starts fresh and discards edits. The DCC gallery remains a separate art inspector.

Night views open **Bloom**, daytime overviews open **Spaces**, and Waterline
opens **Screen-space refraction**. The Lesson menu puts three suggestions first.
Selecting a lesson opens its staged camera and updates the link. **Reset exercise**
returns to the opening camera, sun and frame of the current exercise, including
an exact gallery shot until another lesson is selected. Links preserve the scene
and lesson selection only.

The mill and the kits' overview and night entries start playing unless the
browser requests reduced motion. Explicit lesson links, Waterline entries and
Reset stay paused. Opening Scenes, hiding the tab or selecting a comparison
holds the animation. Play resumes it. Camera contains pan, orbit and zoom.

Choose **Split** to drag the boundary between A on the left and B on the right.
With the handle focused, arrow keys move it and Home or End reveals one side.
The divider reveals more of either image. The lesson sliders change the effect.
**Changes** shows the largest absolute RGB channel difference at each pixel,
multiplied by eight and capped at white. Black means identical display values.
Forward and deferred lighting should match closely. Other comparisons can be
local to the highlight, water or contact edge.
**Inspect** lists the lesson’s buffers first. The pass explanation and shader
source follow B during Split and Changes. A and B remain available individually.

Waterline opens with **A · Base** at 1.050 and **B · Edit** at 0.935. The patterned
bed and submerged part shift while the dry part holds. In the glasshouse and
puppet yard, **Play** and **Step frame** move the creature joints. Use
**Scene & effects → Animate creatures** to hold the current pose independently
of the scene clock. The reset pose is the reference for gallery captures.

The glasshouse and puppet yard also have **Pose joints: refraction and shadows**.
Play or step, then click **Freeze frame**. This locks the clock and starts A and
B at the same pose. Select a joint and change its rotation in B. Switch A/B in
**Refracted color**, **Refraction hit UV**, and **Shadow visibility**. Only the
pose changes between sides; the camera, light and water settings are shared.
**Save B as A** sets a new reference. **Unfreeze frame** clears the edits and
lets you play or step again.

**Play circuit** in the puppet yard opens Spaces at the pond overview and
restarts the dragon. The front leap carries a full roll from head to tail.
The dragon stays upright on the return leap. Five strokes travel down the
spine per 7.2-second lap. Pause and step through a landing to see the neck
lead, the legs fold and the tip of the tail follow the hips.
Overview fits the puppet at 72% scale for the turns.
The other settings and manual pose lesson retain
the full-size, anchored rig so the gold stripe along the jade tail stays
available for refraction.
The [circuit](../mill-shader-lab/src/dragon.ts) steers the rigid links, with
timed spray and radial waves in the water passes. These are visual effects,
without fluid simulation.

To regenerate the gallery captures and HTML, run the capture tool from
`mill-shader-lab/` using Chrome with a disposable profile:

```sh
npm run build
node tools/capture_scene_gallery.mjs
```

The concept boards, sourcing review, and first Waterline prototype are optional
local research files. They are not included in the restore. The gallery can be
generated without them. See [verification](mill-shader-lab-verification.md#run-the-checks)
for the lesson tests.

The [DCC library](../dcc/README.md) owns the art. The Lab’s
[adapter](../mill-shader-lab/tools/build_scene_gallery.py) verifies and unpacks
the [pinned deliveries](../mill-shader-lab/dcc-lock.json), adds lesson staging
and maps, and writes the existing v1 scene manifests under the ignored
`.local/mill-assets/scene-gallery/` directory. No working DCC source is read.
The Lab gallery renders parts from the prepared mesh ranges. A Water mask shows the
water plane in context. Optional night anchors specify a world position,
positive falloff, and linear RGB intensity. Creature rigs attach opaque parts
to named, parented hinge joints. Joint pivots use the authored rest pose and
both water and opaque passes see the same animated geometry.

The Lab adapter converts the two Brisk swim tracks and Crest and snap from
degrees and cycles into the Lab's rest-relative joint motion. The DCC gallery
retains all nine clip choices. The [Lab animation code](../mill-shader-lab/src/animation.ts)
steers the koi on opposite curves, turns the station instruments, moves the
ferry as one assembly and swings the work lamp with its light pool. The market
sign pulses slowly. These motions use the prop clock, with zero offsets at
frame 60. For Night Market the adapter also narrows the light pools and reduces
their intensity so the shutter remains legible in Bloom.

The smoke lesson uses a flue or vessel as appropriate to the kit. Both smoke
modes share an emitter and clock. The gallery demonstrates rigid hinges for
two koi and the dragon; it does not cover skinning, pathfinding, physical water
interaction or cloth. The glasshouse uses open bays and opaque tinted panels.
The three research journeys remain separate.

| Scene | Good lesson starting points |
| --- | --- |
| Canal weather station | Compare copper specular with sandstone and timber; use the painted gauge to see the refraction boundary. |
| Lantern ferry landing | Trace the curved roof UVs and watch the lantern and ferry reflection disappear when the source leaves the frame. |
| Glasshouse and koi pond | Compare painted iron with glazed tiles. Step the submerged koi, then freeze their pose before changing the index. |
| Night market repair stall | Compare bright extraction from the sign and work light. Use the ribbed shutter to distinguish material detail from geometry. |
| Water puppet maker’s yard | Watch the dragon jump in Overview. In Waterline, freeze the tail and compare its refracted image and shadow. |
