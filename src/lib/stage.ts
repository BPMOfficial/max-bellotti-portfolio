import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

export type View = {
  position: [number, number, number];
  target: [number, number, number];
  fov: number;
};

export type StageOptions = {
  url: string;
  clip: string;
  wide: View;
  tall: View;
  /** Radius of the shadow-casting light's coverage, in scene units. */
  span: number;
  /** How far the visitor may turn the model either way, in radians. */
  swing?: number;
  exposure?: number;
  /** Bare metal needs dark surroundings and strip lights, not an even room. */
  metal?: boolean;
};

/** A dark studio: two tall softboxes, a top light and a faint floor bounce. */
function strips() {
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x07090c);
  const panel = (w: number, h: number, at: [number, number, number], hex: number, gain: number) => {
    const mat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
    mat.color.set(hex).multiplyScalar(gain);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
    m.position.set(...at);
    m.lookAt(0, 0, 0);
    room.add(m);
  };
  panel(2.2, 9, [-5, 1, 3], 0xfff0dc, 4);
  panel(1.4, 9, [5.5, 1, 0.5], 0xd6e6ff, 9);
  panel(0.7, 8, [1.6, 1, 6], 0xffffff, 3);
  panel(6, 6, [0, 7, 0], 0xffffff, 2.5);
  panel(12, 12, [0, -5, 0], 0x39424c, 0.7);
  return room;
}

/**
 * One GLB on a dark ground with one animation clip that is either scrubbed
 * (`seek`) or played (`play`). Renders only when something changed, and only
 * while `active`.
 */
export class Stage {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera();
  private controls: OrbitControls;
  private mixer?: THREE.AnimationMixer;
  private action?: THREE.AnimationAction;
  private observer: ResizeObserver;
  private raf = 0;
  private last = 0;
  private dirty = true;
  private playing = false;
  private active = false;
  private disposed = false;
  private tall = false;
  private onTick?: (seconds: number) => void;
  private onEnd?: () => void;
  duration = 0;

  constructor(
    private host: HTMLElement,
    private opts: StageOptions,
  ) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = opts.exposure ?? 1;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    const el = this.renderer.domElement;
    el.style.cssText = "position:absolute;inset:0;width:100%;height:100%";
    host.appendChild(el);

    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const room = opts.metal ? strips() : new RoomEnvironment();
    this.scene.environment = pmrem.fromScene(room, opts.metal ? 0.02 : 0.04).texture;
    this.scene.environmentIntensity = opts.metal ? 1 : 0.5;
    room.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh) m.geometry.dispose();
    });
    pmrem.dispose();

    const s = opts.span;
    const key = new THREE.DirectionalLight(0xfff1de, opts.metal ? 0.6 : 2.6);
    key.position.set(-1.1 * s, 2.2 * s, 1.5 * s);
    key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048);
    key.shadow.camera.left = key.shadow.camera.bottom = -s;
    key.shadow.camera.right = key.shadow.camera.top = s;
    key.shadow.camera.near = 0.01;
    key.shadow.camera.far = 6 * s;
    key.shadow.normalBias = 0.01 * s;
    key.shadow.radius = 4;
    const rim = new THREE.DirectionalLight(0x9fc4ff, 1.8);
    rim.position.set(1.6 * s, 1.2 * s, -1.8 * s);
    const side = new THREE.DirectionalLight(0xffffff, 3);
    side.position.set(2.4 * s, 0.6 * s, 0.1 * s);
    this.scene.add(key, rim, side);

    this.controls = new OrbitControls(this.camera, el);
    this.controls.enableZoom = false;
    this.controls.enablePan = false;
    this.controls.enableDamping = true;
    // one finger still scrolls the page vertically; sideways turns the model
    el.style.touchAction = "pan-y";
    this.controls.addEventListener("change", () => (this.dirty = true));

    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(host);
  }

  async load() {
    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(MeshoptDecoder);
    const gltf = await loader.loadAsync(this.opts.url);
    if (this.disposed) return;
    gltf.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const mat = m.material as THREE.MeshPhysicalMaterial;
      const clear = mat.transparent || mat.transmission > 0;
      m.castShadow = !clear;
      m.receiveShadow = !clear;
      // animated parts leave their rest-pose bounds
      m.frustumCulled = false;
    });
    this.scene.add(gltf.scene);
    const clip =
      gltf.animations.find((c) => c.name === this.opts.clip) ?? gltf.animations[0];
    if (clip) {
      this.duration = clip.duration;
      this.mixer = new THREE.AnimationMixer(gltf.scene);
      this.action = this.mixer.clipAction(clip);
      this.action.setLoop(THREE.LoopOnce, 1);
      this.action.clampWhenFinished = true;
      this.action.play();
      this.mixer.setTime(0);
    }
    this.resize(true);
    this.renderer.compile(this.scene, this.camera);
    this.renderer.render(this.scene, this.camera);
  }

  /** Show the clip at 0..1. */
  seek(p: number) {
    if (!this.mixer || !this.action) return;
    this.playing = false;
    this.setTime(p * this.duration);
  }

  play(onTick: (seconds: number) => void, onEnd: () => void) {
    if (!this.action) return;
    this.onTick = onTick;
    this.onEnd = onEnd;
    this.setTime(0);
    this.playing = true;
  }

  setActive(on: boolean) {
    if (on === this.active || this.disposed) return;
    this.active = on;
    if (on) {
      this.last = performance.now();
      this.dirty = true;
      this.raf = requestAnimationFrame(this.frame);
    } else cancelAnimationFrame(this.raf);
  }

  dispose() {
    this.disposed = true;
    cancelAnimationFrame(this.raf);
    this.observer.disconnect();
    this.controls.dispose();
    this.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      m.geometry.dispose();
      for (const mat of [m.material].flat()) mat.dispose();
    });
    this.scene.environment?.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }

  private setTime(t: number) {
    // stop a hair short: at exactly the end the mixer may drop the last pose
    this.action!.reset().play();
    this.mixer!.setTime(Math.min(t, this.duration - 1e-3));
    this.dirty = true;
  }

  private frame = (now: number) => {
    if (!this.active) return;
    this.raf = requestAnimationFrame(this.frame);
    const dt = Math.min((now - this.last) / 1000, 0.1);
    this.last = now;
    if (this.playing && this.action && this.mixer) {
      const next = this.action.time + dt;
      if (next >= this.duration - 1e-3) {
        this.playing = false;
        this.setTime(0);
        this.onEnd?.();
      } else {
        this.mixer.update(dt);
        this.onTick?.(this.action.time);
      }
      this.dirty = true;
    }
    this.controls.update();
    if (this.dirty) {
      this.dirty = false;
      this.renderer.render(this.scene, this.camera);
    }
  };

  private resize(reframe = false) {
    const w = this.host.clientWidth;
    const h = this.host.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    const tall = w / h < 1;
    if (reframe || tall !== this.tall) {
      this.tall = tall;
      const v = tall ? this.opts.tall : this.opts.wide;
      this.camera.fov = v.fov;
      this.camera.near = this.opts.span / 100;
      this.camera.far = this.opts.span * 40;
      this.camera.position.set(...v.position);
      this.controls.minAzimuthAngle = -Infinity;
      this.controls.maxAzimuthAngle = Infinity;
      this.controls.minPolarAngle = 0;
      this.controls.maxPolarAngle = Math.PI;
      this.controls.target.set(...v.target);
      this.controls.update();
      const az = this.controls.getAzimuthalAngle();
      const swing = this.opts.swing ?? Math.PI;
      if (swing < Math.PI) {
        this.controls.minAzimuthAngle = az - swing;
        this.controls.maxAzimuthAngle = az + swing;
      }
      const po = this.controls.getPolarAngle();
      this.controls.minPolarAngle = Math.max(0.2, po - 0.5);
      this.controls.maxPolarAngle = Math.min(1.55, po + 0.35);
    }
    this.camera.updateProjectionMatrix();
    this.dirty = true;
  }
}
