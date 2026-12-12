import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { labPage, watchErrors, withLab } from "./browser.mjs";
import { samePixels } from "./pixels.mjs";

const root = new URL("../../.local/mill-assets/scene-gallery/", import.meta.url);
const read = async path => JSON.parse(await readFile(new URL(path, root), "utf8"));

await withLab(async ({ base, context }) => {
  const session = await context({ viewport: { width: 1120, height: 810 } });
  const page = await session.newPage();
  const clean = watchErrors(page);
  const { $, ready, shot, choose, open, side, reveal, stable } = labPage(page);
  for (const { slug, shots } of await read("catalog.json")) {
    for (const { slug: view } of shots) {
      const path = slug + "/" + view + ".json";
      const { practice, waterline } = await read(path);
      await page.goto(new URL("?scene=/mill-assets/scene-gallery/" + path, base).href);
      await ready();
      const lesson = { Overview: "spaces", Waterline: "refraction", "Night window": "bloom" }[practice.start];
      assert.equal(await $("lesson").inputValue(), lesson, path);
      assert.equal(await $("lesson").locator("optgroup").first().locator("option").count(), 3);
      const start = await shot();
      await choose("bookmark", "Across the pond");
      await $("step").click();
      await $("reset").click();
      assert.equal(await $("bookmark").inputValue(), practice.start);
      assert.equal(await $("sun").inputValue(), String(waterline.sun));
      assert.equal(await $("clock").textContent(), "Frame 60 · 1.00 s");
      await samePixels(page, start, await shot(), path + " resets to the entry image");
    }
  }
  await $("browse").click();
  await page.keyboard.press("Escape");
  assert.equal(await page.locator(":focus").getAttribute("id"), "browse");
  await $("browse").click();
  await $("scene-list").getByText("Night market repair stall").click();
  await ready();
  assert.equal(await $("lesson").inputValue(), "bloom");
  await side("a");
  const legacy = await shot();
  await side("b");
  const hdr = await shot();
  await $("split").click();
  const box = await $("scene").boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * .31, box.y + box.height / 2);
  await page.mouse.up();
  assert.equal(await $("divider").inputValue(), "31");
  // Verify the actual wipe, including areas away from the handle. A single
  // full-screen image with a draggable line must not pass this check.
  const regions = await page.evaluate(async sources => {
    const frames = await Promise.all(sources.map(async src => {
      const image = new Image();
      image.src = src;
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = image.width;
      canvas.height = image.height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(image, 0, 0);
      return ctx.getImageData(0, 0, canvas.width, canvas.height);
    }));
    const [a, b, split] = frames;
    const changed = [0, 0];
    for (let i = 0; i < split.data.length; i += 4) {
      const x = i / 4 % split.width;
      if (Math.abs(x - split.width * .31) < 2) continue;
      const half = x < split.width * .31 ? 0 : 1;
      for (let j = i; j < i + 3; j++) {
        if (a.data[j] !== b.data[j]) changed[half]++;
        if (split.data[j] !== frames[half].data[j]) throw new Error("Wrong split image at column " + x);
      }
    }
    return changed;
  }, [legacy, hdr, await shot()].map(png => "data:image/png;base64," + png.toString("base64")));
  assert.ok(regions.every(count => count > 100), "Both sides must contain a visible difference");
  await choose("buffer", "Bloom extraction");
  assert.equal(await $("split").getAttribute("aria-pressed"), "true");
  await choose("buffer", "Bloom blur");
  await $("reset").click();
  assert.equal(await $("divider").isVisible(), false);
  await open("refraction");
  await page.reload();
  await ready();
  assert.equal(await $("lesson").inputValue(), "refraction");
  await reveal("editor");
  await $("bend").fill("2.0");
  await $("apply").click();
  await stable();
  const b = await shot();
  await side("a");
  const a = await shot();
  assert.ok(!a.equals(b));
  await $("split").click();
  await $("divider").press("Home");
  await samePixels(page, b, await shot(), "Full B keeps the edited shader");
  await $("divider").press("End");
  await samePixels(page, a, await shot(), "Full A keeps the stock shader");
  await side("b");
  await samePixels(page, b, await shot(), "Single view restores full-screen rendering");
  clean();
  console.log("Gallery entry/reset, recommendations, picker, URL, split drag, buffers and edited shader passed");
});
