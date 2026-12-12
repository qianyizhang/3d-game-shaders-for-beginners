import {
  DoubleSide, DynamicDrawUsage, Group, MathUtils, Matrix4, Mesh, OrthographicCamera, PerspectiveCamera, SphereGeometry, Raycaster, Scene,
  Vector2, Vector3, Vector4, type Texture, type RawShaderMaterial,
} from "three";
import { bindDragon, bindSpray } from "./dragon";
import { kitMotion, swim } from "./animation";
import changes from "./shaders/changes.frag?raw";
import { Post } from "./post";
import { BufferInspection, type BufferName, type ResolvedView } from "./inspection";
import type { MeshAsset, SceneAssets } from "./assets";
import { GPU, material, u, type Uniforms } from "./gpu";
import { LabState, legacy } from "./state";
import vertex from "./shaders/geometry.vert?raw";
import opaque from "./shaders/opaque.frag?raw";
import water from "./shaders/water-geometry.frag?raw";
import refraction from "./shaders/refraction.frag?raw";
import composite from "./shaders/water-composite.frag?raw";
import display from "./shaders/display.frag?raw";
import shadow from "./shaders/shadow.frag?raw";
import deferred from "./shaders/deferred.frag?raw";
import reflection from "./shaders/reflection.frag?raw";
import ssao from "./shaders/ssao.frag?raw";
import aoFilter from "./shaders/ao-filter.frag?raw";

export const defaultEdit = "1.0";

type Part = { asset: MeshAsset; mesh: Mesh; shader: RawShaderMaterial; shadow: RawShaderMaterial; previousFrame: Float32Array | undefined };
type RevoluteJoint = { travel?: (seconds: number) => void; node: Group; axis: Vector3; amplitude: number; phase: number; speed: number; rest: number };

export class MillLab {
  readonly state: LabState;
  readonly camera = new PerspectiveCamera();
  readonly gpu: GPU;
  readonly name: string;
  private readonly scene = new Scene();
  private readonly waterScene = new Scene();
  private readonly parts: Part[];
  private readonly joints: RevoluteJoint[];
  private readonly animateKit;
  private readonly dragon;
  private readonly spray;
  private readonly impact = u(new Vector3(0, 0, -1));
  private readonly referenceFrame;
  private readonly experimentFrame;
  private readonly changesPass;
  private readonly swatch?: Mesh;
  private readonly lightCamera = new OrthographicCamera(-13, 13, 13, -13, 1, 58);
  private readonly shadowTarget;
  private readonly deferredTarget;
  private readonly reflectionTarget;
  private readonly aoRaw;
  private readonly aoSmooth;
  private readonly deferredPass;
  private readonly reflectionPass;
  private readonly aoPass;
  private readonly aoFilterPass;
  private readonly lightMatrix = new Matrix4();
  private readonly lightingUniforms: Uniforms;
  private readonly aoRadius = u(0.6);
  private readonly surfaceControls = { deferred: u(false), textureMode: u(1), normalMode: u(1), ripples: u(true) };
  private readonly raycaster = new Raycaster();
  private readonly opaqueTarget;
  private readonly waterTarget;
  private readonly hitTarget;
  private readonly compositeTarget;
  private readonly daylight = u(1);
  private readonly lightDir = u(new Vector3());
  private readonly waterTime = u(1);
  private readonly depthUniforms = { projection: u(this.camera.projectionMatrix), inverseProjection: u(this.camera.projectionMatrixInverse) };
  private readonly relativeIndex = u(legacy.rior);
  private readonly refractionOn = u(true);
  private readonly refractionA;
  private refractionB;
  private readonly refractionUniforms;
  private readonly displayPass;
  private readonly compositePass;
  private readonly eye = new Vector3();
  private readonly priorCamera = new PerspectiveCamera();
  private readonly previousViewProjection = new Matrix4();
  private readonly post: Post;
  private readonly focusUV = new Vector2();
  private readonly audio: HTMLAudioElement[];
  private buffer: BufferName = "Final color";
  private readonly inspection: BufferInspection;
  private audioRequest = 0;

  constructor(canvas: HTMLCanvasElement, assets: SceneAssets, gpu: GPU) {
    this.name = assets.name;
    this.state = new LabState(assets.waterline, assets.practice, {
      hdr: gpu.hdr, jointLimits: assets.rigs.flatMap(rig => rig.joints.map(joint => joint.poseLimit)),
    });
    this.gpu = gpu;
    this.audio = assets.audio.map(src => {
      const player = new Audio(src);
      player.loop = true;
      player.volume = 0.28;
      return player;
    });
    this.shadowTarget = gpu.target("Light-space depth", { depth: true });
    this.opaqueTarget = gpu.target("Opaque", { count: 4, depth: true, floating: true });
    this.deferredTarget = gpu.target("Deferred", { count: 2, floating: true });
    this.aoRaw = gpu.target("AO raw", { scale: 0.5 });
    this.aoSmooth = gpu.target("AO filtered", { scale: 0.5 });
    this.reflectionTarget = gpu.target("Reflection hit UV", { floating: true });
    this.waterTarget = gpu.target("Water geometry", { count: 3, depth: true });
    this.hitTarget = gpu.target("Refraction hit UV", { floating: true });
    this.compositeTarget = gpu.target("Water composite", { count: 4, floating: true });
    const nightLights = assets.nightLights ?? ([[1.5, 7.9, -2.49], [3.5, 7.9, -2.49], [3.5, 4.5, -1.49]] as const)
      .map(center => ({ center, falloff: 5.5, color: [3.5, 1.55, 0.43] as const }));
    const anchors = [0, 1, 2].map(i => nightLights[i]);
    this.lightingUniforms = {
      inverseView: u(this.camera.matrixWorld), lightMatrix: u(this.lightMatrix),
      shadowMap: u(this.shadowTarget.depthTexture), lightDir: this.lightDir, daylight: this.daylight,
      shadows: u(false), lightingMode: u(2), shininess: u(35), roughness: u(0.34), metalness: u(0),
      useCel: u(false), useRim: u(false), nightLight: u(0),
      nightAnchor: u(anchors.map(light => light ? new Vector4(...light.center, light.falloff) : new Vector4(0, 0, 0, 0))),
      nightColor: u(anchors.map(light => light ? new Vector3(...light.color) : new Vector3())),
    };
    this.parts = assets.meshes.map(asset => {
      const maps = asset.maps;
      const isWater = asset.role === "water";
      const shader = material(vertex, isWater ? water : opaque, {
        colorMap: u(maps.color), normalMap: u(maps.normal), specularMap: u(maps.specular),
        reflectionMap: u(maps.reflection), refractionMap: u(maps.refraction), cutout: u(asset.cutout),
        ...this.lightingUniforms, ...this.surfaceControls, impact: this.impact,
        swatch: u(false), swatchColor: u(new Vector3(.66, .27, .075)), checkerScale: u(assets.practice ? 4 : 12),
        flowMap: u(assets.textures.flow), foamMap: u(assets.textures.foam), waterTime: this.waterTime,
      }, { side: isWater || asset.cutout ? DoubleSide : undefined });
      const mesh = new Mesh(asset.geometry, shader);
      mesh.name = asset.part ?? asset.role;
      mesh.position.fromArray(asset.origin);
      if (Object.keys(asset.clips).length) {
        asset.attributes.setUsage(DynamicDrawUsage);
        mesh.frustumCulled = false;
      }
      (isWater ? this.waterScene : this.scene).add(mesh);
      const caster = material(vertex, shadow, { colorMap: u(maps.color), cutout: u(asset.cutout) }, { side: shader.side });
      return { asset, mesh, shader, shadow: caster, previousFrame: undefined };
    });
    this.joints = this.attachRigs(assets.rigs, assets.practice?.kit);
    this.animateKit = kitMotion(assets.practice?.kit, this.parts,
      this.lightingUniforms.nightAnchor!.value, this.lightingUniforms.nightColor!.value);
    if (assets.practice?.kit === "puppet-yard") this.dragon = bindDragon(this.joints.map(j => j.node));
    const swatchAnchor = assets.practice?.swatch;
    const base = this.parts.find(part => part.asset.role === (swatchAnchor ? "opaque" : "mill"));
    if (base) {
      const swatch = base.shader.clone();
      // Clone shader source but share the current frame uniforms.
      swatch.uniforms = { ...base.shader.uniforms, swatch: u(true), cutout: u(false) };
      this.swatch = new Mesh(new SphereGeometry(swatchAnchor?.radius ?? 0.66, 48, 32), swatch);
      this.swatch.name = "material swatch";
      this.swatch.position.fromArray(swatchAnchor?.center ?? [0.18, 5.9, -0.15]);
      this.swatch.visible = false;
      this.scene.add(this.swatch);
      if (this.dragon) {
        const waterDrop = swatch.clone();
        waterDrop.uniforms = { ...swatch.uniforms, swatchColor: u(new Vector3(.56, .87, .96)) };
        this.camera.layers.enable(1);
        this.spray = bindSpray(this.scene, waterDrop);
      }
    }

    const geometryInputs = {
      ...this.depthUniforms, depthTexture: u(this.opaqueTarget.depthTexture),
      normalTexture: u(this.opaqueTarget.textures[1]), albedoTexture: u(this.opaqueTarget.textures[0]),
    };
    this.deferredPass = gpu.pass(deferred, { ...geometryInputs, ...this.lightingUniforms });
    this.aoPass = gpu.pass(ssao, { ...geometryInputs, radius: this.aoRadius });
    this.aoFilterPass = gpu.pass(aoFilter, { ...geometryInputs, rawAO: u(this.aoRaw.texture) });
    this.refractionUniforms = {
      ...this.depthUniforms, opaqueDepth: u(this.opaqueTarget.depthTexture),
      waterDepth: u(this.waterTarget.depthTexture), waterNormal: u(this.waterTarget.textures[0]),
      waterMasks: u(this.waterTarget.textures[1]), relativeIndex: this.relativeIndex, enabled: this.refractionOn,
    };
    this.refractionA = gpu.pass(this.refractionSource(defaultEdit), this.refractionUniforms);
    this.refractionB = this.refractionA;
    this.reflectionPass = gpu.pass(reflection, { ...this.refractionUniforms, enabled: u(false) });
    this.compositePass = gpu.pass(composite, {
      ...this.depthUniforms, opaqueColor: u(this.opaqueTarget.textures[2]),
      opaqueDepth: u(this.opaqueTarget.depthTexture), waterDepth: u(this.waterTarget.depthTexture),
      refractionHit: u(this.hitTarget.texture), reflectionHit: u(this.reflectionTarget.texture),
      impact: this.impact, inverseView: u(this.camera.matrixWorld),
      daylight: this.daylight, waterNormal: u(this.waterTarget.textures[0]), waterMasks: u(this.waterTarget.textures[1]),
      aoTexture: u(this.aoSmooth.texture), applyAO: u(false), reflectOn: u(false), fresnel: u(false), foamDepth: u(0),
    });
    this.referenceFrame = gpu.target("A display");
    this.experimentFrame = gpu.target("B display");
    this.changesPass = gpu.pass(changes, {
      referenceFrame: u(this.referenceFrame.texture), experimentFrame: u(this.experimentFrame.texture),
    });
    this.displayPass = gpu.pass(display, {
      ...this.depthUniforms, source: u(this.compositeTarget.texture), style: u(0), targetDistance: u(1), encoding: u(0), aberration: u(0), fringe: u(0), focusUV: u(this.focusUV),
    });
    this.post = new Post(gpu, this.camera, assets, this.opaqueTarget.depthTexture!,
      this.waterTarget.depthTexture!, this.opaqueTarget.textures[1]!, this.waterTarget.textures[0]!, this.previousViewProjection);
    this.inspection = new BufferInspection({
      scene: { opaque: this.opaqueTarget, water: this.waterTarget, hit: this.hitTarget,
        composite: this.compositeTarget, shadow: this.shadowTarget, deferred: this.deferredTarget,
        reflection: this.reflectionTarget, aoRaw: this.aoRaw, aoSmooth: this.aoSmooth },
      post: this.post.inspectionResources, hdr: gpu.hdr,
    });
    canvas.addEventListener("webglcontextlost", event => event.preventDefault());
  }

  private refractionSource(expression: string) {
    return refraction.replace("EDIT_BEND", () => `(${expression})`);
  }

  edit(expression: string) {
    // Restrict this to one expression so the lesson cannot install a runaway loop.
    if (!expression.trim() || expression.length > 140 || /[;{}#\n]/.test(expression) || /\/\*|\/\//.test(expression)) {
      throw new Error("Enter one GLSL float expression (up to 140 characters).");
    }
    const fragment = this.refractionSource(expression);
    this.gpu.validate(fragment);
    const prior = this.refractionB;
    this.refractionB = this.gpu.pass(fragment, this.refractionUniforms);
    if (prior !== this.refractionA) prior.dispose();
  }

  resetEdit() {
    if (this.refractionB !== this.refractionA) this.refractionB.dispose();
    this.refractionB = this.refractionA;
  }

  get hasCircuit() { return !!this.dragon; }

  sameInputs() {
    const a = this.state.activeEffects("A"), b = this.state.effects;
    return this.refractionA === this.refractionB &&
      (Object.keys(a) as (keyof typeof a)[]).every(key => a[key] === b[key]) &&
      this.joints.every((_, i) => this.state.jointOffset(i, "A") === this.state.jointOffset(i, "B"));
  }

  selectBuffer(value: BufferName) { this.buffer = value; }

  private resolveInspection(side = this.state.side, effects = this.state.activeEffects(side)) {
    return this.inspection.resolve(this.buffer, {
      effects, refractionProgram: side === "A" ? this.refractionA : this.refractionB,
    });
  }

  // UI reads expose no GPU resources and perform no rendering.
  inspected() {
    const { info, shader } = this.resolveInspection();
    return { info, shader };
  }

  private attachRigs(rigs: SceneAssets["rigs"], kit?: string): RevoluteJoint[] {
    if (!rigs?.length) return [];
    const meshes = new Map<string, Mesh[]>();
    for (const { asset, mesh } of this.parts) {
      if (asset.role !== "opaque" || !asset.part) continue;
      const group = meshes.get(asset.part);
      if (group) group.push(mesh);
      else meshes.set(asset.part, [mesh]);
    }
    return rigs.flatMap(rig => {
      const joints = new Map<string, { node: Group; pivot: Vector3 }>();
      return rig.joints.map(({ id, parent, pivot, axis, amplitude, phase, speed, parts }) => {
        const node = new Group();
        node.name = id;
        const worldPivot = new Vector3().fromArray(pivot);
        const ancestor = parent === undefined ? undefined : joints.get(parent);
        node.position.copy(worldPivot);
        if (ancestor) {
          node.position.sub(ancestor.pivot);
          ancestor.node.add(node);
        } else {
          this.scene.add(node);
        }
        // Exported pivots and mesh origins are in rest-world space. Move only
        // the local origin so the authored pose survives reparenting.
        for (const part of parts) {
          for (const mesh of meshes.get(part) ?? []) {
            mesh.position.sub(worldPivot);
            node.add(mesh);
          }
        }
        joints.set(id, { node, pivot: worldPivot });
        const travel = !ancestor && kit === "glasshouse" ? swim(node) : undefined;
        return { node, travel, axis: new Vector3().fromArray(axis).normalize(), amplitude, phase, speed, rest: Math.sin(phase) };
      });
    });
  }

  private updateParts(side: LabState["side"]) {
    const time = this.state.propsTime;
    for (const part of this.parts) {
      const { mesh, asset } = part;
      if (asset.role === "wheel") mesh.rotation.x = -Math.PI / 2 * this.state.wheelTime;
      const clip = asset.clips[asset.role === "shutters" ? "open-shutters" : asset.role === "vane" ? "weather-vane-shake" : "banner-swing"];
      if (!clip) continue;
      const last = clip.frames.length - 1;
      const index = asset.role === "shutters"
        ? Math.round(last * Math.max(0, Math.sin(MathUtils.degToRad(this.state.shutterSun))))
        : Math.floor(time * clip.fps) % clip.frames.length;
      const frame = clip.frames[index];
      if (!frame || frame === part.previousFrame) continue;
      asset.attributes.array.set(frame);
      asset.attributes.needsUpdate = true;
      asset.geometry.boundingSphere = null;
      asset.geometry.boundingBox = null;
      part.previousFrame = frame;
    }
    for (const [index, { node, axis, amplitude, phase, speed, rest, travel }] of this.joints.entries()) {
      const animated = (Math.sin((time - 1) * speed + phase) - rest) * amplitude;
      node.quaternion.setFromAxisAngle(axis, animated + MathUtils.degToRad(this.state.jointOffset(index, side)));
      travel?.(time - 1);
    }
    this.dragon?.(time - 1, this.state.bookmark === "Overview" && this.state.lessonId !== "pose", this.impact.value);
    this.spray?.(this.impact.value);
  }

  render(width: number, height: number, split?: number | "changes") {
    this.animateKit?.(this.state.propsTime - 1);
    // Both passes read a single clock and camera. Only the final display draw
    // is clipped so screen-space filters can still sample the entire image.
    if (split === undefined) return this.renderSide(width, height, this.state.side);
    if (split === "changes") {
      this.renderSide(width, height, "A", "changes");
      this.renderSide(width, height, "B", "changes");
      this.gpu.draw(this.changesPass, null);
      return;
    }
    this.renderSide(width, height, "A");
    this.renderSide(width, height, "B", split);
  }

  private renderSide(width: number, height: number, side: LabState["side"], split?: number | "changes") {
    const { state, camera, gpu } = this;
    const fx = state.activeEffects(side);
    const view = this.resolveInspection(side, fx);
    const work = view.work.scene;
    const size = Math.min(1, 1200 / width);
    gpu.resize(Math.max(2, Math.round(width * size)), Math.max(2, Math.round(height * size)));
    const pose = state.pose();
    camera.fov = pose.fov;
    camera.near = pose.near;
    camera.far = pose.far;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const orbit = state.orbit.clone();
    orbit.theta += state.sweepFrame !== null ? state.sweepFrame * 0.008 : state.sweepOffset;
    this.eye.setFromSpherical(orbit).add(state.target);
    camera.position.copy(this.eye);
    camera.lookAt(state.target);
    camera.updateMatrixWorld();
    this.priorCamera.projectionMatrix.copy(camera.projectionMatrix);
    if (state.sweepFrame !== null && state.sweepFrame > 0) orbit.theta -= 0.008;
    this.priorCamera.position.setFromSpherical(orbit).add(state.target);
    this.priorCamera.lookAt(state.target);
    this.priorCamera.updateMatrixWorld();
    this.previousViewProjection.multiplyMatrices(this.priorCamera.projectionMatrix, this.priorCamera.matrixWorldInverse);
    this.displayPass.uniforms.targetDistance!.value = state.orbit.radius;

    const angle = MathUtils.degToRad(state.sun);
    const daylight = Math.max(0, -Math.sin(angle));
    this.daylight.value = daylight;
    this.lightingUniforms.nightLight!.value = Math.pow(Math.max(0, Math.sin(angle)), 0.4);
    const horizontal = Math.cos(angle) * (Math.sin(angle) > 0 ? -0.70710678 : 0.70710678);
    const towardLight = this.lightDir.value.set(horizontal, Math.max(0.12, Math.abs(Math.sin(angle))), -horizontal).normalize();
    this.lightCamera.position.copy(towardLight).multiplyScalar(27).add(new Vector3(0, 3, 0));
    this.lightCamera.lookAt(0, 3, 0);
    this.lightCamera.updateMatrixWorld();
    this.lightMatrix.multiplyMatrices(this.lightCamera.projectionMatrix, this.lightCamera.matrixWorldInverse);
    towardLight.transformDirection(camera.matrixWorldInverse);
    const applyDeferred = fx.deferred !== 0;
    this.lightingUniforms.shadows!.value = !!fx.shadows;
    this.lightingUniforms.lightingMode!.value = fx.lighting;
    this.lightingUniforms.shininess!.value = fx.shininess;
    this.lightingUniforms.roughness!.value = fx.roughness;
    this.lightingUniforms.metalness!.value = fx.metalness;
    this.lightingUniforms.useRim!.value = !!fx.rim;
    this.lightingUniforms.useCel!.value = !!fx.cel;
    this.surfaceControls.deferred.value = applyDeferred && !work.forward;
    this.surfaceControls.textureMode.value = fx.texture;
    this.surfaceControls.normalMode.value = fx.normals;
    this.surfaceControls.ripples.value = !!fx.ripples;
    if (this.swatch) this.swatch.visible = !!fx.swatch;
    this.aoRadius.value = fx.aoRadius;
    this.waterTime.value = state.waterTime;
    this.updateParts(side);

    if (fx.shadows || work.shadow) {
      if (this.swatch) this.swatch.visible = false;
      for (const part of this.parts) part.mesh.material = part.shadow;
      gpu.renderer.setRenderTarget(this.shadowTarget);
      gpu.renderer.render(this.scene, this.lightCamera);
      for (const part of this.parts) part.mesh.material = part.shader;
      if (this.swatch) this.swatch.visible = !!fx.swatch;
    }
    gpu.renderer.setRenderTarget(this.opaqueTarget);
    gpu.renderer.render(this.scene, camera);
    if (applyDeferred || work.deferred) gpu.draw(this.deferredPass, this.deferredTarget);
    if (fx.ao || work.ao) {
      gpu.draw(this.aoPass, this.aoRaw);
      gpu.draw(this.aoFilterPass, this.aoSmooth);
    }
    gpu.renderer.setRenderTarget(this.waterTarget);
    gpu.renderer.render(this.waterScene, camera);

    this.relativeIndex.value = fx.rior;
    this.refractionOn.value = !!fx.refraction;
    gpu.draw(side === "A" ? this.refractionA : this.refractionB, this.hitTarget);
    this.reflectionPass.uniforms.enabled!.value = !!fx.reflection;
    gpu.draw(this.reflectionPass, this.reflectionTarget);
    this.compositePass.uniforms.opaqueColor!.value = this.surfaceControls.deferred.value ? this.deferredTarget.textures[0] : this.opaqueTarget.textures[2];
    this.compositePass.uniforms.applyAO!.value = !!fx.ao;
    this.compositePass.uniforms.reflectOn!.value = !!fx.reflection;
    this.compositePass.uniforms.fresnel!.value = !!fx.fresnel;
    this.compositePass.uniforms.foamDepth!.value = fx.foam ? fx.foamDepth : 0;
    gpu.draw(this.compositePass, this.compositeTarget);
    const output = this.post.render(this.compositeTarget.texture, fx, state, daylight, view.work.post);
    this.focusUV.fromArray(state.focus);
    this.displayPass.uniforms.encoding!.value = fx.encoding;
    this.displayPass.uniforms.aberration!.value = fx.chromatic;
    this.displayPass.uniforms.fringe!.value = fx.fringe;
    this.show(view, output, side, split);
  }

  private show(view: ResolvedView, output: Texture, side: LabState["side"], split?: number | "changes") {
    const image = view.image(output);
    this.displayPass.uniforms.source!.value = image.texture;
    this.displayPass.uniforms.style!.value = image.style;
    if (split === "changes") return this.gpu.draw(this.displayPass, side === "A" ? this.referenceFrame : this.experimentFrame);
    if (split === undefined) return this.gpu.draw(this.displayPass, null);
    const { renderer, width, height } = this.gpu;
    const start = Math.round(split * width);
    renderer.setRenderTarget(null);
    renderer.setScissor(start, 0, width - start, height);
    renderer.setScissorTest(true);
    try { this.gpu.draw(this.displayPass, null); }
    finally { renderer.setScissorTest(false); }
  }

  async sound(enabled: boolean) {
    const request = ++this.audioRequest;
    if (!enabled) { this.audio.forEach(player => player.pause()); return; }
    try { await Promise.all(this.audio.map(player => player.play())); }
    catch (error) {
      if (request !== this.audioRequest) return;
      this.audio.forEach(player => player.pause());
      throw error;
    }
  }

  project(world: [number, number, number]): [number, number] | null {
    const screen = new Vector3().fromArray(world).project(this.camera);
    return Math.abs(screen.x) <= 1 && Math.abs(screen.y) <= 1 && Math.abs(screen.z) <= 1
      ? [(screen.x + 1) * 0.5, (screen.y + 1) * 0.5] : null;
  }

  pick(x: number, y: number) {
    this.raycaster.setFromCamera(new Vector2(x * 2 - 1, y * 2 - 1), this.camera);
    const hit = this.raycaster.intersectObject(this.scene, true).find(candidate => candidate.object.visible);
    if (!hit) return null;
    this.state.setFocus(x, y);
    const local = hit.object.worldToLocal(hit.point.clone());
    const view = hit.point.clone().applyMatrix4(this.camera.matrixWorldInverse);
    return { object: hit.object.name, local, world: hit.point, view, screen: view.clone().applyMatrix4(this.camera.projectionMatrix) };
  }
}
