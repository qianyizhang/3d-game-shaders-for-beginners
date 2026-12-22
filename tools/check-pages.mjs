import assert from "node:assert/strict";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import { chromium } from "playwright-core";
import { labPage, watchErrors } from "../mill-shader-lab/test/browser.mjs";

const [base, site] = process.argv.slice(2);
const kits = JSON.parse(await readFile(join(site, "lab/scenes/scenes.json"), "utf8"));
const browser = await chromium.launch(process.env.CI
  ? { args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }
  : { channel: "chrome" });
try {
  const page = await browser.newPage({ reducedMotion: "reduce", viewport: { width: 1420, height: 1000 } });
  const clean = watchErrors(page);
  await page.route("**/*", route => route.request().url().startsWith(base) ? route.continue() : route.abort());
  const ui = labPage(page);
  await mkdir(join(site, "views"));
  for (const {slug, title} of kits) {
    await page.goto(base + "lab/?scene=" + slug);
    await ui.ready();
    assert.equal(await ui.$("scene-name").textContent(), title);
    const files = await page.evaluate(() => performance.getEntriesByType("resource")
      .map(entry => new URL(entry.name).pathname).filter(path => path.includes("/lab/scenes/"))
      .map(path => path.split("/").pop()).sort());
    assert.deepEqual(files, ["geometry.gz.bin", "overview.json.gz.bin"]);
    const shot = await ui.shot();
    const webp = await page.evaluate(async ({png, width}) => {
      const image = new Image();
      image.src = "data:image/png;base64," + png;
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = Math.min(width, image.width);
      canvas.height = Math.round(canvas.width * image.height / image.width);
      const ctx = canvas.getContext("2d");
      ctx.imageSmoothingQuality = "high";
      ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
      return canvas.toDataURL("image/webp", 0.87);
    }, {png: shot.toString("base64"), width: slug === "puppet-yard" ? 1024 : 540});
    assert.match(webp, /^data:image\/webp;base64,/);
    await writeFile(join(site, "views", slug + ".webp"), Buffer.from(webp.split(",")[1], "base64"));
  }
  await page.goto(base);
  for (const {slug} of kits) assert.equal(await page.locator(`a[href="lab/?scene=${slug}"]`).count(), 1);
  for (const width of [1440, 1024, 720, 420]) {
    await page.setViewportSize({width, height: 900});
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  }
  await page.setViewportSize({width: 1280, height: 900});
  await page.locator(".launch").focus();
  await page.keyboard.press("Enter");
  await ui.ready();
  await ui.$("browse").click();
  await page.locator("#scene-list a").first().waitFor();
  assert.equal(await page.locator("#scene-list a").count(), kits.length);
  await page.locator("#scene-list a").first().click();
  await ui.ready();
  const badScene = "**/puppet-yard/overview.json.gz.bin";
  // Finish the HTTP transfer. A truncated gzip stream can cancel the request
  // before Chromium reports it complete, obscuring unexpected network errors.
  await page.route(badScene, route => route.fulfill({
    contentType: "application/octet-stream", body: gzipSync('{"version":0}'),
  }));
  await page.goto(base + "lab/");
  await ui.$("fallback").waitFor();
  assert.equal(await ui.$("failure").textContent(), "Unsupported scene manifest");
  await page.unroute(badScene);
  await Promise.all([page.waitForEvent("load"), ui.$("retry").click()]);
  await ui.ready();
  await page.goto(base + "lab/?scene=unknown");
  await ui.$("fallback").waitFor();
  assert.match(await ui.$("failure").textContent(), /Unknown scene/);
  await page.goto(base);
  await page.locator(".inspect").click();
  await page.locator('#viewer-status[data-state="ready"]').waitFor();
  assert.equal(await page.locator("#asset-title").textContent(), "Water dragon");
  await page.goto(base + "guide/");
  await page.locator(".lesson-button").first().waitFor();
  assert.equal(await page.locator(".lesson-button").count(), 17);
  clean();
  console.log("Verified five scenes, scene picker, failure view, dragon rig and Field Guide.");
} finally {
  await browser.close();
}
