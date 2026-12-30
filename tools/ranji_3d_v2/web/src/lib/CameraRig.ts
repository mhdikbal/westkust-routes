import * as THREE from 'three';

interface FlyState {
  active: boolean;
  t: number;
  dur: number;
  fromPos: THREE.Vector3;
  toPos: THREE.Vector3;
  fromTgt: THREE.Vector3;
  toTgt: THREE.Vector3;
}

export class CameraRig {
  private fly: FlyState | null = null;

  constructor(
    private camera: THREE.PerspectiveCamera,
    private controls: { target: THREE.Vector3; update: () => boolean },
  ) {}

  flyTo(pos: [number, number, number], target: [number, number, number], durationMs = 750) {
    this.fly = {
      active: true,
      t: 0,
      dur: durationMs,
      fromPos: this.camera.position.clone(),
      toPos: new THREE.Vector3(...pos),
      fromTgt: this.controls.target.clone(),
      toTgt: new THREE.Vector3(...target),
    };
  }

  tick(dtMs: number): boolean {
    if (!this.fly || !this.fly.active) return false;
    this.fly.t += dtMs;
    const raw = Math.min(1, this.fly.t / this.fly.dur);
    const ease = raw < 0.5 ? 4 * raw * raw * raw : 1 - Math.pow(-2 * raw + 2, 3) / 2;
    this.camera.position.lerpVectors(this.fly.fromPos, this.fly.toPos, ease);
    this.controls.target.lerpVectors(this.fly.fromTgt, this.fly.toTgt, ease);
    this.controls.update();
    if (raw >= 1) this.fly.active = false;
    return true;
  }
}
