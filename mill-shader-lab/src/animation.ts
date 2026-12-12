import { DynamicDrawUsage, Group, Mesh, Vector3, type Vector4 } from "three";
import type { MeshAsset } from "./assets";

type Part = { asset: MeshAsset; mesh: Mesh };
type Animate = (seconds: number) => void;

// All offsets are measured from the pinned kit's frame-60 rest pose. Moving
// the actual objects keeps picking, shadows and water passes in agreement.
function pivot(parts: Part[], center: Vector3) {
  const node = new Group();
  node.position.copy(center);
  parts[0]?.mesh.parent?.add(node);
  for (const { mesh } of parts) {
    mesh.position.sub(center);
    node.add(mesh);
  }
  return node;
}

function weather(parts: Part[]): Animate {
  // The dark arms share one material batch with both fixed masts. Rotate the
  // separate rings of vertices around the spindle, leaving the uprights fixed.
  const updates: Animate[] = [];
  for (const { asset, mesh } of parts) {
    if (asset.part !== "weather-instruments") continue;
    const { attributes, geometry } = asset;
    const rest = attributes.array.slice();
    const cups: number[] = [], vane: number[] = [], sock: number[] = [];
    for (let i = 0; i < rest.length; i += attributes.stride) {
      const x = rest[i]!, y = rest[i + 1]!, z = rest[i + 2]!;
      if (x > 1.2) sock.push(i);
      else if (x < .3 && Math.hypot(x + .43, z + 3.69) > .065) (y > 5.8 ? cups : vane).push(i);
    }
    if (!cups.length && !vane.length && !sock.length) continue;
    attributes.setUsage(DynamicDrawUsage);
    mesh.frustumCulled = false;
    function turn(indices: number[], angle: number, cx: number, cz: number) {
      const c = Math.cos(angle), s = Math.sin(angle);
      for (const i of indices) {
        // Position, normal, tangent and bitangent. UVs stay on the same fabric.
        for (const offset of [0, 3, 8, 11]) {
          const j = i + offset;
          const x = rest[j]! - (offset ? 0 : cx), z = rest[j + 2]! - (offset ? 0 : cz);
          attributes.array[j] = rest[j]! + (c - 1) * x + s * z;
          attributes.array[j + 2] = rest[j + 2]! - s * x + (c - 1) * z;
        }
      }
    }
    updates.push(t => {
      const wind = .67 * Math.sin(1.37*t) + .17 * Math.sin(3.1*t);
      turn(cups, 4.5*t + .65 * Math.sin(1.37*t), -.43, -3.69);
      turn(vane, wind, -.43, -3.69);
      turn(sock, wind + .1 * Math.sin(5*t), 1.23, -3.35);
      attributes.needsUpdate = true;
      geometry.boundingBox = geometry.boundingSphere = null;
    });
  }
  return time => updates.forEach(update => update(time));
}

export function kitMotion(kit: string | undefined, parts: Part[], anchors: Vector4[], colors: Vector3[]): Animate | undefined {
  if (kit === "weather-station") return weather(parts);
  if (kit === "ferry-landing") {
    const center = new Vector3(1.68, 0, 1.72);
    const boat = pivot(parts.filter(({ mesh }) =>
      ["ferry-hull", "ferry-canopy", "bamboo-pole"].includes(mesh.name)), center);
    return t => {
      boat.position.y = .068 * Math.sin(2.2*t);
      boat.position.x = center.x + .115 * Math.sin(1.1*t);
      boat.rotation.set(.07 * Math.sin(1.8*t), .045 * Math.sin(1.1*t), .035 * Math.sin(2.2*t));
    };
  }
  if (kit === "night-market") {
    const lamp = pivot(parts.filter(({ mesh, asset }) => {
      if (mesh.name !== "shop-lights") return false;
      asset.geometry.computeBoundingBox();
      const box = asset.geometry.boundingBox!;
      return box.min.x > 0 && box.max.y < 2.74;
    }), new Vector3(1.97, 2.74, -.75));
    const light = anchors[1]!, origin = light.clone();
    const neon = colors[0]!, base = neon.clone();
    return t => {
      const angle = .38 * Math.sin(3.3*t) * (.76 + .24 * Math.cos(.83*t));
      lamp.rotation.z = angle;
      light.x = origin.x + .67 * Math.sin(angle);
      light.y = origin.y + .67 * (1 - Math.cos(angle));
      neon.copy(base).multiplyScalar(1 + .27 * Math.sin(1.8*t) + .08 * Math.sin(4.1*t));
    };
  }
}

// Each koi follows a separate circle tangent to its authored heading. Keep
// turns on the root so the whole chain and user-applied joint offsets travel.
export function swim(root: Group): Animate | undefined {
  const amber = root.name === "amber-koi-body";
  if (!amber && root.name !== "vermilion-koi-body") return;
  const start = root.position.clone();
  const heading = amber ? .19 : -.41;
  // Opposite turns keep both fish inside the overview. A shared period
  // prevents their two paths from drifting into the same crossing.
  const radius = amber ? .85 : -.8;
  const speed = Math.sign(radius) * .74;
  return t => {
    const angle = speed * t;
    root.position.x = start.x + radius * (Math.sin(angle + heading) - Math.sin(heading));
    root.position.z = start.z + radius * (Math.cos(heading) - Math.cos(angle + heading));
    root.position.y = start.y + .044 * Math.sin(2 * angle);
    root.rotateY(-angle);
  };
}
