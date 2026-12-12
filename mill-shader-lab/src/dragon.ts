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

// Sample a moving spine from the ribs outwards. A signed offset along
// the skeleton gives each segment a different phase of the same stroke.
export function bindDragon(joints: Group[]) {
  const parts = new Map(joints.map(node => [node.name, node]));
  const get = (id: string) => parts.get("dragon-" + id)!;
  const root = get("body"), jaw = get("jaw"), head = get("head");
  const neck = get("neck"), chest = get("chest");
  const trail = [root, get("hips"), ...[1, 2, 3, 4].map(i => get("tail-" + i)), get("streamers")];
  const legs = ["front", "hind"].flatMap((pair, i) => ["left", "right"].map((side, j) => ({
    upper: get(pair + "-" + side), lower: get(pair + "-" + side + "-claw"),
    rear: i === 1, side: j ? 1 : -1,
  })));
  if (!jaw || !head || !neck || !chest || trail.some(n => !n) || legs.some(l => !l.upper || !l.lower)) return;
  const rest = root.position.clone();

  // Correct for the sculpted rest curve once. The pivots themselves never
  // translate relative to their parent, even during the inverted pose.
  const links: { node: Group; offset: number; correction: Quaternion }[] = [];
  let back = 0, front = 0;
  for (const [i, node] of trail.entries()) {
    const bone = trail[i + 1]?.position ?? new Vector3(1.13, .35, .28);
    const length = bone.length() * size;
    links.push({ node, offset: back + length / 2, correction: frame(bone).invert() });
    back += length;
  }
  for (const [node, next] of [[chest, neck], [neck, head]] as const) {
    const bone = next.position.clone().negate();
    const length = bone.length() * size;
    links.push({ node, offset: front - length / 2, correction: frame(bone).invert() });
    front -= length;
  }
  const world = new Quaternion();
  const local = new Quaternion();
  const orient = (node: Group, yaw: number, pitch: number, roll: Quaternion, correction?: Quaternion) => {
    world.setFromAxisAngle(up, yaw).multiply(local.setFromAxisAngle(across, pitch)).multiply(roll);
    if (correction) world.multiply(correction);
    node.parent!.getWorldQuaternion(local);
    node.quaternion.copy(local.invert()).multiply(world);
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
    // Spread takeoff and reentry over the spine instead of releasing the
    // whole tail when the ribs reach the water.
    const lift = .5 + .5 * Math.cos(2 * beat);
    const stroke = 5 * beat + 1.25;
    for (const { node, offset, correction } of links) {
      const s = d - offset;
      const tangent = pondPoint(s - .25).sub(pondPoint(s + .25));
      const phase = stroke - offset * 2.15;
      const yaw = -Math.atan2(tangent.z, tangent.x) + (.34 + .085 * offset) * Math.sin(phase);
      const path = d - offset * .35;
      const slope = Math.atan2(leap(path - .48) - leap(path + .48), 1.85);
      const flex = .5 + .5 * Math.cos(2 * beat - .56 * offset);
      const bend = (.22 + .18 * flex) * Math.cos(phase);
      const pitch = slope * flex + bend - .075;
      orient(node, yaw, pitch, twist(d - .14 * offset), correction);
    }
    const look = pondPoint(d - front).sub(pondPoint(d - front + .55));
    orient(head, -Math.atan2(look.z, look.x) + .25 * Math.sin(stroke + 3),
      .46 * Math.sin(2 * beat) - .16 + .18 * Math.cos(stroke + 3.4), twist(d + .2));
    jaw.rotation.set(0, 0, .03 + .44 * Math.cos(beat + .32) ** 6);

    // Diagonal pairs paddle out of phase. The forefeet reach on ascent,
    // then the elbows fold and the hind feet trail as the chest rolls.
    for (const { upper, lower, rear, side } of legs) {
      const phase = stroke + (rear ? -1.2 : 1.2);
      const swing = side * Math.sin(phase);
      const reach = -Math.sin(2 * beat);
      upper.rotation.set(side * (.24 * lift + .15 * swing), 0, .48 * swing + (rear ? .38 : -.43 * reach));
      lower.rotation.set(0, 0, .56 * side * Math.sin(phase - .95) + (rear ? -.42 : .32) * lift);
    }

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
