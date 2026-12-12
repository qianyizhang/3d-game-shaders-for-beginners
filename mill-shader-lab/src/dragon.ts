import { Group, Mesh, Quaternion, SphereGeometry, Vector3, type RawShaderMaterial, type Scene } from "three";

// Two straight runs joined by semicircles. Measure along the pool in scene
// units so the links follow the bend without speeding up around the ends.
const straight = 3.1, radius = 1.29;
const half = straight + Math.PI * radius;
export const lapSeconds = 7.2;
const speed = 2 * half / lapSeconds;
const size = .72;
const flight = 1.64;
const up = new Vector3(0, 1, 0);
const across = new Vector3(0, 0, 1);
const wrap = (n: number, period: number) => ((n % period) + period) % period;

export function pondPoint(distance: number) {
  const s = wrap(distance, 2 * half);
  const sign = s < half ? 1 : -1;
  const run = s % half;
  const angle = Math.max(0, run - straight) / radius;
  const x = straight / 2 - Math.min(run, straight) - radius * Math.sin(angle);
  const z = radius * Math.cos(angle);
  return new Vector3(sign * x, 0, 2.07 + sign * z);
}

function leap(distance: number) {
  const s = wrap(distance + (half - straight) / 2, half) - half / 2;
  const height = wrap(distance + (half - straight) / 2, 2 * half) < half ? 1.78 : 1.28;
  // Ballistic rise and fall, followed by a short dip as the body hits water.
  const parabola = 1 - (s / flight) ** 2;
  // Ease the splice into the submerged part of the path.
  const air = (parabola + Math.hypot(parabola, .10)) / 2;
  const dip = Math.exp(-(((Math.abs(s) - flight - .12) / .26) ** 2));
  return .14 + height * air - .215 * dip;
}

function frame(direction: Vector3) {
  const yaw = -Math.atan2(direction.z, direction.x);
  const pitch = Math.atan2(direction.y, Math.hypot(direction.x, direction.z));
  return new Quaternion().setFromAxisAngle(up, yaw).multiply(new Quaternion().setFromAxisAngle(across, pitch));
}

// Each joint aims its original link at the next point on the route. Never
// move a child pivot: articulation has to preserve the length of every shell.
export function bindDragon(joints: Group[]) {
  const parts = new Map(joints.map(node => [node.name, node]));
  const root = parts.get("dragon-body"), head = parts.get("dragon-head");
  const chest = parts.get("dragon-chest"), jaw = parts.get("dragon-jaw");
  const tail = [1, 2, 3, 4].map(n => parts.get("dragon-tail-" + n));
  if (!root || !head || !chest || !jaw || tail.some(node => !node)) return;
  const rest = root.position.clone();
  const neckLength = head.position.length() * size;
  const neckRest = frame(head.position.clone().negate()).invert();
  let length = 0;
  const links = [root, ...tail].map((node, i) => {
    const bone = tail[i]?.position ?? new Vector3(.44, -.24, .09);
    length += size * bone.length();
    return { node: node!, delay: length, correction: frame(bone).invert() };
  });
  const origin = new Vector3();
  const parent = new Quaternion();
  const aim = (node: Group, target: Vector3, correction: Quaternion, forward: boolean) => {
    const direction = target.sub(node.getWorldPosition(origin));
    if (forward) direction.negate();
    node.parent!.getWorldQuaternion(parent);
    node.quaternion.copy(parent.invert()).multiply(frame(direction)).multiply(correction);
  };

  return (time: number, active: boolean, impact: Vector3) => {
    impact.z = -1;
    if (!active) {
      root.position.copy(rest);
      root.scale.setScalar(1);
      return;
    }
    const d = time * speed + straight / 2 - .42;
    const beat = 4 * Math.PI * time / lapSeconds;
    root.scale.setScalar(size);
    root.position.copy(pondPoint(d));
    root.position.y = leap(d);
    for (const { node, delay, correction } of links) {
      const target = pondPoint(d - delay);
      const tangent = pondPoint(d - delay + .1).sub(target).normalize();
      // A travelling lateral ripple leads into a delayed flick of the fan.
      const wave = Math.sin(2 * beat - delay * 2.1);
      target.addScaledVector(tangent, -.12);
      target.addScaledVector(tangent.cross(up), .08 * delay * wave);
      target.y = leap(d - .45 * delay) - delay * .118 + .055 * delay * wave;
      aim(node, target, correction, false);
    }
    const lead = pondPoint(d + neckLength);
    lead.y = leap(d + .40) + .25;
    aim(chest, lead, neckRest, true);
    const look = pondPoint(d + neckLength + .55).sub(lead);
    look.y = .16 * Math.cos(beat + .9);
    chest.getWorldQuaternion(parent);
    head.quaternion.copy(parent.invert()).multiply(frame(look.negate()));
    head.rotateY(.21 * Math.sin(2 * beat + 1.3));
    jaw.rotation.set(0, 0, .035 + .32 * Math.max(0, Math.cos(beat - .28)) ** 2);

    const since = wrap(d - straight / 2 - flight, half);
    const landing = pondPoint(d - since);
    impact.set(landing.x, landing.z, since / speed);
  };
}

// The impact clock is also sent to the water pass. The drops use fixed
// launch vectors so pausing, stepping or switching sides cannot resample them.
export function bindSpray(scene: Scene, material: RawShaderMaterial) {
  const geometry = new SphereGeometry(1, 6, 4);
  const spray = new Group();
  spray.name = "Landing spray";
  scene.add(spray);
  const drops = Array.from({ length: 26 }, (_, i) => {
    const mesh = new Mesh(geometry, material);
    mesh.name = "Splash";
    mesh.layers.set(1);
    spray.add(mesh);
    const angle = i * 2.39996;
    const outward = 1.1 + .9 * (i % 5) / 4;
    const velocity = new Vector3(outward * Math.cos(angle), 2.1 + 2.2 * (i % 7) / 6, outward * Math.sin(angle));
    return { mesh, velocity, delay: .033 * (i % 6) };
  });
  return ({ x, y, z: age }: Vector3) => {
    spray.visible = age >= 0 && age < 1.1;
    if (!spray.visible) return;
    spray.position.set(x, 0, y);
    for (const { mesh, velocity, delay } of drops) {
      const t = age - delay;
      mesh.position.copy(velocity).multiplyScalar(t);
      mesh.position.y -= 4.9 * t * t;
      mesh.visible = t > 0 && mesh.position.y > 0;
      const r = .046 * (1 - .72 * t);
      mesh.scale.set(r, r * (1.15 + .4 * Math.abs(velocity.y - 9.8*t)), r);
      mesh.rotation.z = -.38 * velocity.x * Math.sign(velocity.y - 9.8*t);
    }
  };
}
