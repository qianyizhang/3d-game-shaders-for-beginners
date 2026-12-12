import { modes, type Effect, type Effects } from "./effects";
import type { BufferName } from "./inspection";
import type { Bookmark } from "./state";

type Range = { key: Effect; label: string; min: number; max: number; step: number; digits?: number };
type Choice = { key: Effect; label: string; choices: readonly string[] };
type Toggle = { key: Effect; label: string };
export type Control = Range | Choice | Toggle;
type Action = "focus" | "sweep" | "edit" | "reflect" | "pose";
export interface Lesson {
  id: string;
  group: "Geometry and light" | "Water and depth" | "Image and color";
  title: string;
  scene: Bookmark;
  task: string;
  comparison: string;
  initial?: Partial<Effects>;
  reference: Partial<Effects>;
  controls?: readonly Control[];
  views: readonly BufferName[];
  action?: Action;
}
const range = (key: Effect, label: string, min: number, max: number, step: number, digits?: number): Range =>
  ({ key, label, min, max, step, digits });
const toggle = (key: Effect, label: string): Toggle => ({ key, label });
const choose = (key: keyof typeof modes, label: string): Choice => ({ key, label, choices: modes[key] });

export const lessons: readonly Lesson[] = [
  {
    id: "spaces", group: "Geometry and light", title: "Spaces, GLSL and render targets", scene: "Overview",
    task: "Pick a point on the mill or wheel. Trace its object, world, view and screen coordinates. Orbit and pick again. Inspect depth and the code that produced it.",
    comparison: "A shows UV squares. B shows the surface colors. Try Split across an edge.",
    reference: { texture: 0 }, views: ["Final color", "Albedo", "Encoded normals", "Raw depth", "Linear depth", "View position"],
  },
  {
    id: "material", group: "Geometry and light", title: "Texturing and normal mapping", scene: "Wall and roof",
    task: "Predict what changes the silhouette. Compare a UV checker with the color map. Then pin the color map as A and switch B between flat, sampled and procedural normals. Move the sun in Scene & effects.",
    comparison: "A uses flat normals. Changes reveals subtle differences in the light.",
    reference: { normals: 0 }, controls: [choose("texture", "Surface color"), choose("normals", "Normal source")],
    views: ["Final color", "Albedo", "Encoded normals"],
  },
  {
    id: "lighting", group: "Geometry and light", title: "Lighting, shadows and specular", scene: "Wall and roof",
    task: "Find a highlight on the roof. Compare diffuse, Phong and Blinn–Phong; change shininess and move the sun. Look at specular and shadow visibility separately.",
    comparison: "A uses diffuse lighting. Shadows and light position stay matched.",
    initial: { shadows: 1, shininess: 8 }, reference: { lighting: 0 },
    controls: [choose("lighting", "Lighting model"), range("shininess", "Shininess", 3, 128, 1), toggle("shadows", "Cast shadows")],
    views: ["Final color", "Specular", "Shadow visibility", "Shadow map"],
  },
  {
    id: "ggx", group: "Geometry and light", title: "GGX microfacet lighting", scene: "Wall and roof",
    task: "Watch the copper-colored swatch. Lower roughness to tighten the highlight, then change metalness and look for the loss of diffuse color.",
    comparison: "A uses Blinn–Phong. B uses GGX. Try Specular in Inspect to isolate the highlight.",
    initial: { swatch: 1, lighting: 3, roughness: 0.36, metalness: 0.45, shininess: 34, shadows: 1 },
    reference: { lighting: 2 },
    controls: [choose("lighting", "Lighting model"), range("roughness", "Roughness", 0.07, 0.95, 0.01, 2), range("metalness", "Metalness", 0, 1, 0.01, 2)],
    views: ["Final color", "Specular"],
  },
  {
    id: "stylized", group: "Geometry and light", title: "Fresnel, rim and cel shading", scene: "Across the pond",
    task: "Toggle Fresnel and lower the viewing angle: reflected light strengthens toward grazing angles. Turn Fresnel off, enable rim, and orbit. For cel bands, switch to Wall and roof and move the sun.",
    comparison: "A holds all three switches off. B starts with Fresnel.",
    initial: { reflection: 1, fresnel: 1 }, reference: { fresnel: 0, rim: 0, cel: 0 },
    controls: [toggle("fresnel", "Water Fresnel"), toggle("rim", "Artistic rim"), toggle("cel", "Cel bands")],
    views: ["Final color", "Fresnel weight", "Reflection color", "Opaque color"],
  },
  {
    id: "deferred", group: "Geometry and light", title: "Forward and deferred lighting", scene: "Overview",
    task: "Switch the lighting pass. The same light should land on the same surfaces. Inspect the G-buffer, then view the separately composited water.",
    comparison: "A and B should look almost identical. Inspect the pass source to see where lighting runs.",
    initial: { deferred: 1, shadows: 1 }, reference: { deferred: 0 },
    controls: [toggle("deferred", "Use deferred lighting")],
    views: ["Final color", "Forward color", "Deferred color", "Albedo", "Encoded normals", "Raw depth", "Refracted color"],
  },
  {
    id: "refraction", group: "Water and depth", title: "Screen-space refraction", scene: "Waterline",
    task: "Predict which part of the wheel will shift. Change the index, then switch A/B. The wheel above the surface should stay fixed. Look for a rust-colored miss in Hit UV.",
    comparison: "A uses the original index of 1.050. B starts at 0.935.",
    initial: { rior: 0.935 }, reference: { rior: 1.05 }, controls: [range("rior", "Relative index", 0.75, 1.34, 0.005, 3)],
    views: ["Final color", "Water mask", "Refraction hit UV", "Refracted color", "Opaque color", "Water depth"], action: "edit",
  },
  {
    id: "reflection", group: "Water and depth", title: "Screen-space reflection", scene: "Across the pond",
    task: "Compare mirror and rippled normals. Orbit or aim down until the reflected dock or bank is no longer in frame. Look for rust in Hit UV where the ray could not find a source.",
    comparison: "A starts with mirror normals. A missed ray samples the sky fallback.",
    initial: { reflection: 1, fresnel: 1 }, reference: { ripples: 0 },
    controls: [choose("ripples", "Water normal"), toggle("reflection", "Reflection")],
    views: ["Final color", "Reflection mask", "Reflection hit UV", "Reflection color", "Water normals"], action: "reflect",
  },
  {
    id: "foam", group: "Water and depth", title: "Foam and flow maps", scene: "Waterline",
    task: "Widen the contact band by increasing foam depth. Inspect the direction field, then step a frame in Flow UV. The water mesh stays put. Turn off flow in Scene & effects to stop the legacy wheel.",
    comparison: "A uses the legacy 1.5-unit foam depth. Step changes the clock for both sides.",
    initial: { foam: 1, foamDepth: 3 }, reference: { foamDepth: 1.5 },
    controls: [range("foamDepth", "Foam depth", 0, 4, 0.1, 1), toggle("foam", "Foam")],
    views: ["Final color", "Foam", "Flow direction", "Flow UV", "Water depth"],
  },
  {
    id: "fog", group: "Water and depth", title: "Depth fog", scene: "Near to far",
    task: "Watch the distant bank and a near wheel spoke. Switch the ramp to exponential, then vary density and check how the fog amount changes with depth.",
    comparison: "A uses the legacy linear ramp. Both curves use distance from the scene's reference plane.",
    initial: { fog: 2 }, reference: { fog: 1, fogNear: 2, fogFar: 9 },
    controls: [choose("fog", "Fog curve"), range("fogNear", "Fog start", -2, 7, 0.25, 2), range("fogFar", "Ramp far", 5, 18, 0.25, 2), range("density", "Density", 0.02, 0.65, 0.01, 2)],
    views: ["Final color", "Fog amount", "Linear depth"],
  },
  {
    id: "smoke", group: "Water and depth", title: "Chimney smoke: sprites and volume", scene: "Chimney",
    task: "Switch A/B with the clock paused. Orbit the chimney and compare how the outline and swirls change. Open Smoke mask to compare opacity, then step a frame to move both plumes together.",
    comparison: "A stacks flat images that face the camera. B steps along each camera ray and accumulates smoke density through 3D space. Both use the same puff positions, sizes and ages.",
    initial: { smoke: 2 }, reference: { smoke: 1 },
    controls: [choose("smoke", "Smoke in B")],
    views: ["Final color", "Smoke mask", "Linear depth"],
  },
  {
    id: "ssao", group: "Water and depth", title: "Screen-space ambient occlusion", scene: "Wall and roof",
    task: "Find a roof corner and a wall seam. Compare raw and filtered occlusion, then increase radius or open Waterline to see the dock joints. The sun stays fixed.",
    comparison: "A has AO off. The AO inspector still runs the diagnostic so you can inspect it before applying it.",
    initial: { ao: 1 }, reference: { ao: 0 },
    controls: [toggle("ao", "Apply AO"), range("aoRadius", "Sample radius", 0.12, 2.2, 0.02, 2)],
    views: ["Final color", "SSAO raw", "SSAO filtered", "Encoded normals"],
  },
  {
    id: "outline", group: "Water and depth", title: "Outlines", scene: "Wall and roof",
    task: "Find a silhouette and a crease. Compare position edges with depth/normal edges. Raise the threshold until small creases drop out.",
    comparison: "A uses position edges. B uses depth and normals.",
    initial: { outline: 2 }, reference: { outline: 1, outlineThreshold: 0.22 },
    controls: [choose("outline", "Edge source"), range("outlineThreshold", "Edge threshold", 0.03, 1.2, 0.01, 2)],
    views: ["Final color", "Outline edges", "View position", "Encoded normals"],
  },
  {
    id: "focus", group: "Water and depth", title: "Depth of field and dilation", scene: "Near to far",
    task: "Pick the near dock, then the far mill. Look at the focus mask. Compare the ordinary blurred source and the dilated blur at a foreground edge.",
    comparison: "A keeps the original blur. In B, dilation fills the area behind near edges.",
    initial: { dof: 1, dilation: 1 }, reference: { dilation: 0, aperture: 1.3 },
    controls: [toggle("dof", "Depth of field"), toggle("dilation", "Dilate far colors"), range("aperture", "Blur sensitivity", 0.2, 3, 0.1, 1)],
    views: ["Final color", "Focus / blur mask", "Blurred source", "Dilated source", "Dilated blur", "Depth of field"], action: "focus",
  },
  {
    id: "motion", group: "Water and depth", title: "Camera motion blur", scene: "Camera sweep",
    task: "Replay the camera sweep or inspect one sweep frame. Compare A and B there, then use Stopped camera. A stationary camera produces no streak.",
    comparison: "A has blur off. A/B shares the same sampled sweep frame and fixed scene clock.",
    initial: { motion: 1, motionStrength: 2.4 }, reference: { motion: 0 },
    controls: [toggle("motion", "Camera blur"), range("motionStrength", "Shutter length", 0, 3, 0.1, 1)],
    views: ["Final color", "Motion direction", "Motion blur"], action: "sweep",
  },
  {
    id: "filter", group: "Image and color", title: "Blur and painterly filtering", scene: "Wall and roof",
    task: "Look at a roof window edge. Compare box blur, separable Gaussian, and Kuwahara. The last picks a low-variance quadrant. A median filter selects a middle value; it was documented but not wired into the native demo.",
    comparison: "A is unfiltered. Pin one filter as A to compare two kernels.",
    initial: { filter: 1 }, reference: { filter: 0 },
    controls: [choose("filter", "Spatial filter"), range("blurSize", "Sample spacing", 1, 5, 0.5, 1)],
    views: ["Final color", "Filtered color"],
  },
  {
    id: "bloom", group: "Image and color", title: "Bloom", scene: "Night window",
    task: "Compare the bright window and the dull wall. Inspect the HDR extraction, then the half-resolution blur, add, and tone-mapped result. Switch to the legacy thresholded neighborhood filter.",
    comparison: "A keeps legacy bloom. B starts with HDR. Watch the halo, not the brightest spot.",
    initial: { bloom: 2 }, reference: { bloom: 1, bloomStrength: 0.7 },
    controls: [choose("bloom", "Bloom pipeline"), range("bloomStrength", "Bloom strength", 0, 4, 0.05, 2)],
    views: ["Final color", "Bloom extraction", "Bloom blur", "Bloom combined", "Display linear"],
  },
  {
    id: "sampling", group: "Image and color", title: "Posterize, pixelize and sharpen", scene: "Wall and roof",
    task: "Change the number of color steps. Then switch off Posterize and try Pixelize or Sharpen on a roof edge.",
    comparison: "A starts with all three effects off. Pin A before trying a second variant.",
    initial: { poster: 1, levels: 4 }, reference: { poster: 0, pixel: 0, sharpen: 0 },
    controls: [toggle("poster", "Posterize"), choose("posterStyle", "Band source"), range("levels", "Color steps", 2, 24, 1), toggle("pixel", "Pixelize"), range("blockSize", "Block size", 2, 34, 1),
      toggle("pixelBackground", "Preserve background"), toggle("sharpen", "Sharpen"), range("sharpness", "Sharpen strength", 0, 2, 0.05, 2)],
    views: ["Final color", "Display linear"],
  },
  {
    id: "grain", group: "Image and color", title: "Film grain and chromatic aberration", scene: "Night window",
    task: "Freeze and step the grain. Then use picked-focus fringing and move the focus marker. Compare a window edge near the marker with a distant edge.",
    comparison: "A has no grain and uses centered fringing. Pick a focus point to shift the fringe in B.",
    initial: { grain: 1, chromatic: 2 }, reference: { grain: 0, chromatic: 1, fringe: 0.017 },
    controls: [toggle("grain", "Film grain"), range("grainAmount", "Grain amount", 0, 0.2, 0.005, 3), choose("chromatic", "Fringe origin"), range("fringe", "Fringe strength", 0, 0.08, 0.002, 3)],
    views: ["Final color", "Display linear"], action: "focus",
  },
  {
    id: "grade", group: "Image and color", title: "LUT and color output", scene: "Overview",
    task: "Compare the neutral, day and night tables with split toning. Turn on the gray ramp and pin A before switching the output curve. The bottom ramp isolates values near black.",
    comparison: "A starts with the neutral table and exact sRGB. The selected output encoding runs once.",
    initial: { grade: 2 }, reference: { grade: 1, encoding: 0 },
    controls: [choose("grade", "Color grade"), choose("encoding", "Output encoding"), toggle("grayRamp", "Gray ramp")],
    views: ["Final color", "Display linear", "Graded linear"],
  },
];
export const firstLesson = lessons.find(lesson => lesson.id === "refraction")!;
const authoredLighting = { ao: 1, shadows: 1, reflection: 1, fresnel: 1, foam: 1, foamDepth: 0.58 };
export const waterlineLesson = (subject = "the striped gauge"): Lesson => ({
  ...firstLesson,
  task: `Find ${subject} where it enters the water. Drag Split over the submerged part. The dry edge should stay fixed. Try changing the index.`,
  initial: { ...authoredLighting, ...firstLesson.initial },
});

const posingLesson: Lesson = {
  id: "pose", group: "Water and depth", title: "Pose joints: refraction and shadows", scene: "Waterline",
  task: "Play or step to find a pose, then freeze the frame. Choose a tail joint and rotate it in B. Look for the new ray hits and the shadow it casts on the bed.",
  comparison: "A starts with the frozen pose. Save B as A to set a new reference. Both views share the camera, clock, sun and refraction index.",
  initial: { shadows: 1, rior: 0.935 }, reference: {}, action: "pose",
  views: ["Final color", "Opaque color", "Refracted color", "Refraction hit UV", "Shadow visibility", "Shadow map"],
};

export function practiceLessons(subject: string | undefined, hasRigs: boolean, kit?: string): readonly Lesson[] {
  const tasks: Record<string, string> = {
    spaces: kit === "puppet-yard"
      ? "Follow the dragon around the pool. Pause at the top of a leap, pick a scale and inspect its depth."
      : `Pick a point on ${subject ?? "a visible object"}. Orbit and pick it again. Which coordinates changed? Inspect Linear depth and View position.`,
    lighting: "Find a highlight on a metal or lacquered edge. Compare diffuse, Phong and Blinn–Phong, then change shininess and sun pitch. Inspect specular and shadow visibility separately.",
    reflection: "Compare mirror and rippled normals. Orbit or aim down until the reflected object leaves the frame. Rust in Reflection hit UV marks a miss.",
    foam: "Widen the contact band with Foam depth. Inspect Flow direction, then step a frame in Flow UV. Turn off Flow map and step again. The water mesh stays put.",
    fog: "Find one foreground object and one farther surface. Compare the linear ramp with exponential fog, then vary density and inspect Fog amount.",
    smoke: "Switch A/B with the clock paused. Orbit the smoke source and compare the plume outline. Open Smoke mask, then step a frame to move both plumes together.",
    ssao: "Find a corner, seam or bevel. Compare raw and filtered occlusion, then increase radius or open Waterline to see the joints at the water’s edge. The sun stays fixed.",
    focus: "Pick a near edge and then a farther object. Look at the focus mask, then compare ordinary blur with dilated blur at the foreground edge.",
    filter: "Follow a sharp edge. Compare box blur, separable Gaussian and Kuwahara. Kuwahara picks a low-variance quadrant. The native tutorial documents median filtering separately.",
    bloom: kit === "night-market"
      ? "Choose Split and drag the handle across the pink sign. Which filter keeps the shutter ridges visible? Inspect Bloom extraction, then Bloom blur."
      : "Compare the glow around a light against a dark surface. Inspect Bloom extraction, then Bloom blur and Bloom combined.",
    grain: "Freeze and step the grain. Then use picked-focus fringing and click a visible edge. Compare an edge near the marker with a distant edge.",
  };
  return [...lessons, ...(hasRigs ? [posingLesson] : [])].map(lesson => lesson.id === "refraction" ? waterlineLesson(subject) : {
    ...lesson,
    task: tasks[lesson.id] ?? lesson.task,
    ...(lesson.id === "spaces" ? { initial: authoredLighting } : {}),
    ...(lesson.id === "material" ? {
      reference: { texture: 0 },
      comparison: "A shows the UV checker. Pin the color map as A to compare normals.",
    } : {}),
    ...(lesson.id === "smoke" ? { title: "Smoke: sprites and volume" } : {}),
  });
}

// Keep controls with no effect on the selected technique out of the lesson.
export function applies(key: Effect, fx: Readonly<Effects>, moving: boolean) {
  switch (key) {
    case "shininess": return fx.lighting === 1 || fx.lighting === 2;
    case "roughness": case "metalness": return fx.lighting === 3;
    case "rior": return !!fx.refraction;
    case "ripples": return !!fx.reflection;
    case "foamDepth": return !!fx.foam;
    case "fogNear": return !!fx.fog;
    case "fogFar": return fx.fog === 1;
    case "density": return fx.fog === 2;
    case "aoRadius": return !!fx.ao;
    case "outlineThreshold": return !!fx.outline;
    case "aperture": case "dilation": return !!fx.dof;
    case "motionStrength": return moving && !!fx.motion;
    case "blurSize": return !!fx.filter;
    case "bloomStrength": return !!fx.bloom;
    case "levels": case "posterStyle": return !!fx.poster;
    case "blockSize": case "pixelBackground": return !!fx.pixel;
    case "sharpness": return !!fx.sharpen;
    case "grainAmount": return !!fx.grain;
    case "fringe": return !!fx.chromatic;
    default: return true;
  }
}

export const effectGroups: Record<string, Control[]> = {
  "Materials & light": [
    choose("texture", "Surface color"), choose("normals", "Normal source"), choose("lighting", "Lighting model"),
    toggle("shadows", "Shadows"), toggle("fresnel", "Fresnel"), toggle("rim", "Rim"),
    toggle("cel", "Cel bands"), toggle("deferred", "Deferred"), toggle("ao", "SSAO"),
  ],
  "Water & depth": [
    toggle("refraction", "Refraction"), toggle("reflection", "Reflection"), choose("ripples", "Water normal"), toggle("foam", "Foam"),
    choose("fog", "Fog"), choose("outline", "Outlines"), toggle("dof", "Depth of field"), toggle("dilation", "Dilate far colors"), toggle("motion", "Motion blur"),
  ],
  "Image & color": [
    choose("filter", "Spatial filter"), choose("bloom", "Bloom"), toggle("poster", "Posterize"),
    toggle("pixel", "Pixelize"), toggle("sharpen", "Sharpen"), toggle("grain", "Grain"),
    choose("chromatic", "Fringing"), choose("grade", "Grade"), choose("encoding", "Output encoding"), choose("smoke", "Smoke"),
  ],
};
export const effectPanel = Object.values(effectGroups).flat();
