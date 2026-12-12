import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { Group, PerspectiveCamera, Vector3 } from "three";
import { createServer } from "vite";

const folder = new URL("../../.local/mill-assets/scene-gallery/puppet-yard/", import.meta.url);
const model = JSON.parse(await readFile(new URL("overview.json", folder)));
const geometry = await readFile(new URL(model.geometry, folder));
const loader = await createServer({
  configFile: false, server: { middlewareMode: true, ws: false, watch: null },
  optimizeDeps: { noDiscovery: true, include: [] },
});
const { bindDragon, lapSeconds } = await loader.ssrLoadModule("/src/dragon.ts");
await loader.close();

const scene = new Group();
const nodes = new Map();
const vertices = [];
for (const joint of model.rigs[0].joints) {
  const node = new Group();
  node.name = joint.id;
  nodes.set(node.name, node);
  const parent = joint.parent ? nodes.get(joint.parent) : scene;
  parent.add(node);
  const pivot = new Vector3(...joint.pivot);
  node.position.copy(pivot).sub(parent.getWorldPosition(new Vector3()));
  for (const part of model.meshes.filter(mesh => joint.parts.includes(mesh.part))) {
    const [start, count] = part.vertices;
    const data = new Float32Array(geometry.buffer, geometry.byteOffset + start, count);
    for (let i = 0; i < data.length; i += 14) {
      vertices.push([node, new Vector3().fromArray(data, i).add(new Vector3(...part.origin)).sub(pivot)]);
    }
  }
}
const drive = bindDragon([...nodes.values()]);
assert.ok(drive);
assert.equal(bindDragon([...nodes.values()].filter(n => n.name !== "dragon-neck")), undefined);
const motion = new Map([...nodes.keys()].map(id => [id, []]));
const tip = nodes.get("dragon-streamers");
const lastTip = new Vector3();
const impact = new Vector3();
const point = new Vector3();
const low = new Vector3(Infinity, Infinity, Infinity), high = low.clone().negate();
const steps = Math.round(lapSeconds * 60);
const start = new Map(), previous = new Map();
let maxStep = 0, dry = 0, wet = 0, contacts = 0;
const root = nodes.get("dragon-body");
const rest = root.position.clone();
const quadrants = new Set();
const { fov, near, far, target, offset } = model.waterline;
const camera = new PerspectiveCamera(fov, 4 / 3, near, far);
camera.position.fromArray(target).add(new Vector3(...offset));
camera.lookAt(new Vector3(...target));
camera.updateMatrixWorld();
const projected = new Vector3();
let extent = 0, previousRoll = 0, turns = 0;
const restAxis = nodes.get("dragon-hips").position.clone().normalize();
const up = new Vector3(0, 1, 0);
const dorsal = up.clone().projectOnPlane(restAxis).normalize();
let peak = -Infinity;
for (let i = 0; i <= steps; ++i) {
  drive(i / 60, true, impact);
  scene.updateMatrixWorld(true);
  tip.getWorldPosition(point);
  if (i) assert.ok(lastTip.distanceTo(point) < .2, "Keep the tail from snapping down at splashdown");
  lastTip.copy(point);
  if (impact.z < 1/60) contacts++;
  quadrants.add([Math.sign(root.position.x), Math.sign(root.position.z - 2.07)].join(","));
  assert.ok(root.position.distanceTo(nodes.get("dragon-chest").getWorldPosition(point)) < 1e-7);
  let floor = Infinity;
  for (const [node, v] of vertices) {
    point.copy(v).applyMatrix4(node.matrixWorld);
    low.min(point);
    high.max(point);
    projected.copy(point).project(camera);
    extent = Math.max(extent, Math.abs(projected.x), Math.abs(projected.y));
    floor = Math.min(floor, point.y);
    if (point.x > -4.25 && point.x < -2.55 && point.z < -.215) assert.ok(point.y > -.25, "Rear step");
    if (point.x > -4.25 && point.x < -2.55 && point.z < .25) assert.ok(point.y > -.52, "Lower step");
  }
  // Measure the rendered torso around its longitudinal axis, excluding
  // ordinary pitch on the climb and yaw on the turns.
  const axis = restAxis.clone().applyQuaternion(root.quaternion);
  const vertical = up.clone().projectOnPlane(axis).normalize();
  const back = dorsal.clone().applyQuaternion(root.quaternion);
  const roll = Math.atan2(axis.dot(vertical.clone().cross(back)), vertical.dot(back));
  const change = roll - previousRoll;
  turns += Math.atan2(Math.sin(change), Math.cos(change)) / (2 * Math.PI);
  previousRoll = roll;
  if (back.y < -.5) assert.ok(floor > 0, "The inversion must clear the water");
  peak = Math.max(peak, floor);
  if (floor > 0) dry++;
  if (floor < -.08) wet++;
  for (const [name, node] of nodes) {
    if (!i) start.set(name, node.matrixWorld.clone());
    else {
      const angle = previous.get(name).angleTo(node.quaternion);
      maxStep = Math.max(maxStep, angle);
      motion.get(name).push(angle);
    }
    previous.set(name, node.quaternion.clone());
    if (i === steps) node.matrixWorld.elements.forEach((v, j) => assert.ok(Math.abs(v - start.get(name).elements[j]) < 1e-6));
  }
}
// Local rotation ignores motion inherited from a parent. Even in the turns,
// each hinge should keep working over a fifth of a second, including the seam.
for (const [id, angles] of motion) {
  if (id === "dragon-jaw" || id === "dragon-body") continue;
  for (let i = 0; i < steps; ++i) {
    let travel = 0;
    for (let j = 0; j < 12; ++j) travel += angles[(i + j) % steps];
    assert.ok(travel > .05, `${id} stalled at step ${i}`);
  }
}
assert.ok(Math.abs(turns - 1) < 1e-6, "One full airborne roll");
assert.ok(extent < .95, "Keep the horns and tail in the overview");
assert.equal(contacts, 2, "Two water entries per circuit");
assert.equal(quadrants.size, 4);
assert.ok(maxStep < .18, "Avoid sudden joint snaps at a bend");
assert.ok(dry > 60 && wet > 200 && peak > 3, "Clear the water, then return to it");
assert.ok(low.x > -5.14 && high.x < 4.93 && low.z > -.64 && high.z < 4.83, "Clear the pool rim");
assert.ok(low.y > -.81, "Keep the tail above the tiles");
drive(1, false, impact);
assert.ok(root.position.equals(rest) && root.scale.equals(new Vector3(1, 1, 1)));
assert.equal(impact.z, -1);
console.log("Dragon circuit passed", { dry, wet, peak, contacts, maxStep, extent, turns });
