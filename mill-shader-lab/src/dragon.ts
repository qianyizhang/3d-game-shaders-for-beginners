import { Group, Mesh, Quaternion, SphereGeometry, Vector3, type RawShaderMaterial, type Scene } from "three";

// Two straight runs joined by semicircles. Measure along the pool in scene
// units so the links follow the bend without speeding up around the ends.
const straight = 3.1, radius = 1.29;
const half = straight + Math.PI * radius;
export const lapSeconds = 7.2;
const speed = 2 * half / lapSeconds;
const size = .72;
const flight = 1.88;
const spine = new Vector3(1, 0, 0);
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
  const height = wrap(distance + (half - straight) / 2, 2 * half) < half ? 4.1 : 2.65;
  // Ballistic rise and fall, followed by a short dip as the body hits water.
  const parabola = 1 - (s / flight) ** 2;
  // Ease the splice into the submerged part of the path.
  const air = (parabola + Math.hypot(parabola, .15)) / 2;
  const dip = Math.exp(-(((Math.abs(s) - flight - .12) / .26) ** 2));
  return .14 + height * air - .25 * dip;
}

// Twist around the aimed link, before correcting for its rest axis. The
// head starts first, with the tail completing the roll just before reentry.
function twist(distance: number) {
  const s = wrap(distance + half - straight / 2, 2 * half) - half;
  const fraction = Math.max(0, Math.min(1, (s + 1.18) / 2.34));
  return new Quaternion().setFromAxisAngle(spine, Math.PI * (1 - Math.cos(Math.PI * fraction)));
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
  const direction = new Vector3();
  const aim = (node: Group, target: Vector3, correction: Quaternion, roll: Quaternion, forward: boolean) => {
    // Keep the lead in world space for the head's look-ahead tangent.
    direction.subVectors(target, node.getWorldPosition(origin));
    if (forward) direction.negate();
    node.parent!.getWorldQuaternion(parent);
    node.quaternion.copy(parent.invert()).multiply(frame(direction)).multiply(roll).multiply(correction);
  };

  return (time: number, active: boolean, impact: Vector3) => {
    impact.z = -1;
    if (!active) {
      root.position.copy(rest);
      root.scale.setScalar(1);
      return;
    }
    const d = time * speed + straight / 2 - 1.36;
    const beat = Math.PI * (d - straight / 2) / half;
    root.scale.setScalar(size);
    root.position.copy(pondPoint(d));
    root.position.y = leap(d);
    for (const { node, delay, correction } of links) {
      const target = pondPoint(d - delay);
      const tangent = pondPoint(d - delay + .1).sub(target).normalize();
      // A travelling lateral ripple leads into a delayed flick of the tip.
      const wave = Math.sin(2 * beat - delay * 2.1);
      target.addScaledVector(tangent, -.12);
      target.addScaledVector(tangent.cross(up), .08 * delay * wave);
      target.y = leap(d - .45 * delay) - delay * .118 + .055 * delay * wave;
      aim(node, target, correction, twist(d - .135 * delay), false);
    }
    const lead = pondPoint(d + neckLength);
    lead.y = leap(d + .40) + .25;
    aim(chest, lead, neckRest, twist(d + .08), true);
    const look = pondPoint(d + neckLength + .55).sub(lead);
    look.y = -.35 * Math.sin(2 * beat) + .08;
    chest.getWorldQuaternion(parent);
    head.quaternion.copy(parent.invert()).multiply(frame(look.negate())).multiply(twist(d + .18));
    head.rotateY(.32 * Math.sin(4 * beat + 1.3));
    jaw.rotation.set(0, 0, .03 + .44 * Math.cos(beat + .32) ** 6);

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
  const direction = new Vector3();
  const drops = Array.from({ length: 52 }, (_, i) => {
    const mesh = new Mesh(geometry, material);
    mesh.name = "Splash";
    mesh.layers.set(1);
    spray.add(mesh);
    const angle = i * 2.39996;
    // A tall crown at the entry point and a low, fast outer fan.
    const crown = i % 2 === 0;
    const outward = (crown ? .78 : 1.8) + .88 * (i % 5) / 4;
    const velocity = new Vector3(outward * Math.cos(angle), (crown ? 4.6 : 2.3) + 2 * (i % 7) / 6, outward * Math.sin(angle));
    return { mesh, velocity, delay: .033 * (i % 6) };
  });
  return ({ x, y, z: age }: Vector3) => {
    spray.visible = age >= 0 && age < 1.55;
    if (!spray.visible) return;
    spray.position.set(x, 0, y);
    for (const { mesh, velocity, delay } of drops) {
      const t = age - delay;
      mesh.position.copy(velocity).multiplyScalar(t);
      mesh.position.y -= 4.9 * t * t;
      mesh.visible = t > 0 && mesh.position.y > 0;
      const r = .067 * (1 - .56 * t);
      mesh.scale.set(r, r * (1.15 + .4 * Math.abs(velocity.y - 9.8*t)), r);
      mesh.quaternion.setFromUnitVectors(up, direction.copy(velocity).addScaledVector(up, -9.8*t).normalize());
    }
  };
}
