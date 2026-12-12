// Measure real A/B output and the full travel of each visible lesson range.
// Run after building the Lab and preparing the gallery. stdout is JSON.
import assert from "node:assert/strict";
import { withLab, labPage, watchErrors } from "./browser.mjs";

const report = {};
await withLab(async ({ base, context }) => {
  const session = await context({ viewport: { width: 960, height: 760 }, reducedMotion: "reduce" });
  const page = await session.newPage();
  const clean = watchErrors(page);
  for (const kit of ["mill", "weather-station", "ferry-landing", "glasshouse", "night-market", "puppet-yard"]) {
    const query = kit === "mill" ? "" : "?scene=/mill-assets/scene-gallery/" + kit + "/overview.json";
    await page.goto(new URL(query, base).href);
    await labPage(page).ready();
    const results = await page.evaluate(async () => {
      const el = id => document.getElementById(id);
      const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
      const gl = el("scene").getContext("webgl2");
      const { drawingBufferWidth: w, drawingBufferHeight: h } = gl;
      const pixels = async action => {
        action();
        await frame();
        const data = new Uint8Array(w * h * 4);
        gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, data);
        if (!data[3]) throw Error("No rendered frame");
        return data;
      };
      function compare(a, b) {
        let sum = 0, changed = 0;
        for (let i = 0; i < a.length; i += 4) {
          const d = Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i+1] - b[i+1]), Math.abs(a[i+2] - b[i+2]));
          sum += d;
          if (d >= 12) changed++;
        }
        return { percent: 100 * changed / (w * h), mean: sum / (w * h) };
      }
      const results = { width: w, height: h, lessons: {} };
      const set = (input, value, event) => {
        input.value = value;
        input.dispatchEvent(new Event(event, { bubbles: true }));
      };
      for (const option of el("lesson").options) {
        const reset = () => set(el("lesson"), option.value, "change");
        reset();
        const pair = {};
        if (el("split").getClientRects().length && !el("split").disabled) {
          pair.ab = compare(await pixels(() => el("side-a").click()), await pixels(() => el("side-b").click()));
        }
        for (const { id } of document.querySelectorAll('#lesson-controls input[type="range"]')) {
          reset();
          const range = el(id);
          const conditional = !range.getClientRects().length;
          if (conditional) {
            if (id === "fogFar") set(el("fog"), "1", "change");
            if (id === "sharpness" || id === "blockSize") {
              el("poster").click();
              el(id === "sharpness" ? "sharpen" : "pixel").click();
            }
          }
          if (range.disabled || !range.getClientRects().length) throw Error("Unreachable control " + id);
          const end = key => pixels(() => set(range, range[key], "input"));
          pair[id] = { ...compare(await end("min"), await end("max")), conditional };
        }
        results.lessons[option.value] = pair;
      }
      return results;
    });
    for (const [lesson, measures] of Object.entries(results.lessons)) {
      if (lesson !== "pose") assert.ok(measures.ab, kit + " / " + lesson);
      for (const [name, metric] of Object.entries(measures)) {
        // Lighting parity is intentional. The pose comparison needs an edit.
        if (lesson === "deferred" || lesson === "pose") continue;
        assert.ok(metric.percent > 0, [kit, lesson, name].join(" / ") + " had no visible response");
      }
    }
    report[kit] = results;
  }
  clean();
});
console.log(JSON.stringify(report, null, 2));
