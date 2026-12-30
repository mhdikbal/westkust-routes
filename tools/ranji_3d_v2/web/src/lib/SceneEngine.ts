import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js';
import { CameraRig } from './CameraRig';
import type { GraphEdge, HolderNode, LensMode, PolityNode, RoleClass, SceneCore, ThemeMode } from './types';

const ROLE_COLORS: Record<RoleClass, string> = {
  PANGLIMA: '#f59e0b',
  REGENT: '#3b82f6',
  PENGHULU: '#22c55e',
  DAREK: '#a855f7',
  RANTAU_TIMUR: '#14b8a6',
  OTHER: '#94a3b8',
};

const ROLE_ORDER: RoleClass[] = ['PANGLIMA', 'REGENT', 'PENGHULU', 'DAREK', 'RANTAU_TIMUR', 'OTHER'];

export function yearToY(year: number): number {
  const y = Math.max(1600, Math.min(1799, year));
  if (y <= 1664) return ((y - 1600) / 64) * 18;
  if (y <= 1704) return 18 + ((y - 1664) / 40) * 44;
  if (y <= 1764) return 62 + ((y - 1704) / 60) * 56;
  return 118 + ((y - 1764) / 35) * 30;
}

export interface EngineCallbacks {
  onHoverHolder: (h: HolderNode | null, x: number, y: number) => void;
  onSelectHolder: (h: HolderNode) => void;
  onSelectPolity: (p: PolityNode) => void;
}

export class SceneEngine {
  private renderer: THREE.WebGLRenderer;
  private labelRenderer: CSS2DRenderer;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private controls: OrbitControls;
  private rig: CameraRig;
  private raycaster = new THREE.Raycaster();
  private pointer = new THREE.Vector2(-9, -9);

  private roleMeshes = new Map<RoleClass, { mesh: THREE.InstancedMesh; items: HolderNode[] }>();
  private polityDiscs: THREE.Mesh[] = [];
  private polityById = new Map<string, PolityNode>();
  private holderById = new Map<string, HolderNode>();

  private kinLines: THREE.Line[] = [];
  private titleLines: THREE.Line[] = [];
  private exileLines: THREE.Line[] = [];
  private smugLines: THREE.Line[] = [];
  private eraGroup = new THREE.Group();
  private yearPlane: THREE.Mesh;

  private activeYear = 1705;
  private activeLens: LensMode = 'role';
  private activeLod = 2;
  private focusPolity: string | null = null;
  private focusHolder: string | null = null;
  private theme: ThemeMode = 'dark';
  private needsRender = true;
  private lastTs = performance.now();

  constructor(
    private host: HTMLElement,
    private data: SceneCore,
    private cb: EngineCallbacks,
  ) {
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color('#0d1117');

    const w = Math.max(320, host.clientWidth);
    const h = Math.max(240, host.clientHeight);
    this.camera = new THREE.PerspectiveCamera(44, w / h, 0.5, 900);
    this.camera.position.set(16, 98, 128);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(w, h);
    host.appendChild(this.renderer.domElement);

    this.labelRenderer = new CSS2DRenderer();
    this.labelRenderer.setSize(w, h);
    this.labelRenderer.domElement.style.position = 'absolute';
    this.labelRenderer.domElement.style.inset = '0';
    this.labelRenderer.domElement.style.pointerEvents = 'none';
    host.appendChild(this.labelRenderer.domElement);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.target.set(14, 58, 2);
    this.controls.maxDistance = 320;
    this.controls.minDistance = 12;
    this.rig = new CameraRig(this.camera, this.controls);

    this.scene.add(new THREE.AmbientLight(0xffffff, 0.88));
    const dir = new THREE.DirectionalLight(0xffffff, 0.72);
    dir.position.set(60, 180, 90);
    this.scene.add(dir);

    this.yearPlane = new THREE.Mesh(
      new THREE.PlaneGeometry(142, 74),
      new THREE.MeshBasicMaterial({ color: '#f59e0b', transparent: true, opacity: 0.07, side: THREE.DoubleSide, depthWrite: false }),
    );
    this.yearPlane.rotation.x = -Math.PI / 2;
    this.scene.add(this.yearPlane);

    this.buildIndexes();
    this.buildFloorAndPolities();
    this.buildEraStrata();
    this.buildRoleMeshes();
    this.buildArcs();

    this.applyState();
    this.bindEvents();
    this.startLoop();
  }

  private buildIndexes() {
    for (const p of this.data.polities) this.polityById.set(p.polity_id, p);
    for (const h of this.data.holders) this.holderById.set(h.id, h);
  }

  private makeFloorLabel(text: string, cls: string, pos: THREE.Vector3) {
    const el = document.createElement('div');
    el.className = `r3d-label ${cls}`;
    el.textContent = text;
    const obj = new CSS2DObject(el);
    obj.position.copy(pos);
    return obj;
  }

  private buildFloorAndPolities() {
    const bands: { label: string; z: number; depth: number; color: string }[] = [
      { label: 'LAUT HINDIA & PORTAL PEMBUANGAN', z: 28, depth: 12, color: '#ef4444' },
      { label: 'PASISIA BARAT (UTARA → SELATAN)', z: 8, depth: 18, color: '#3b82f6' },
      { label: 'DAREK · BUKIT BARISAN', z: -14, depth: 16, color: '#a855f7' },
      { label: 'RANTAU TIMUR · PATAPAHAN–SIAK', z: -34, depth: 14, color: '#14b8a6' },
    ];
    for (const b of bands) {
      const plane = new THREE.Mesh(
        new THREE.PlaneGeometry(144, b.depth),
        new THREE.MeshBasicMaterial({ color: b.color, transparent: true, opacity: 0.08, side: THREE.DoubleSide, depthWrite: false }),
      );
      plane.rotation.x = -Math.PI / 2;
      plane.position.set(12, -0.4, b.z);
      this.scene.add(plane);
      this.scene.add(this.makeFloorLabel(b.label, 'zone', new THREE.Vector3(-58, 0.2, b.z)));
    }

    const discGeo = new THREE.CylinderGeometry(2.1, 2.3, 0.24, 24);
    for (const p of this.data.polities) {
      const col = p.macro_zone === 'LAUT_EXILE' ? '#ef4444' : p.macro_zone === 'DAREK' ? '#a855f7' : p.macro_zone === 'RANTAU_TIMUR' ? '#14b8a6' : '#3b82f6';
      const disc = new THREE.Mesh(discGeo, new THREE.MeshStandardMaterial({ color: col, transparent: true, opacity: 0.42 }));
      disc.position.set(p.x, -0.25, p.z);
      disc.userData = { polity: p };
      this.scene.add(disc);
      this.polityDiscs.push(disc);

      const mast = new THREE.Line(
        new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(p.x, 0, p.z), new THREE.Vector3(p.x, 150, p.z)]),
        new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.14 }),
      );
      this.scene.add(mast);

      if (p.major_label) {
        this.scene.add(this.makeFloorLabel(p.label, 'polity', new THREE.Vector3(p.x, -1.6, p.z + 2.2)));
      }
    }
  }

  private buildEraStrata() {
    for (const s of this.data.era_strata) {
      const pts = [
        new THREE.Vector3(-60, s.y3d, 36),
        new THREE.Vector3(84, s.y3d, 36),
        new THREE.Vector3(84, s.y3d, -42),
        new THREE.Vector3(-60, s.y3d, -42),
        new THREE.Vector3(-60, s.y3d, 36),
      ];
      const line = new THREE.Line(
        new THREE.BufferGeometry().setFromPoints(pts),
        new THREE.LineBasicMaterial({ color: s.color, transparent: true, opacity: 0.28 }),
      );
      this.eraGroup.add(line);
      const lb = this.makeFloorLabel(s.label, 'era', new THREE.Vector3(-61, s.y3d + 1.2, 16));
      (lb.element as HTMLElement).style.borderLeftColor = s.color;
      this.eraGroup.add(lb);
    }
    this.scene.add(this.eraGroup);
  }

  private geoForRole(r: RoleClass): THREE.BufferGeometry {
    if (r === 'PANGLIMA') return new THREE.OctahedronGeometry(0.68, 0);
    if (r === 'REGENT') return new THREE.CylinderGeometry(0.42, 0.52, 1.15, 8);
    if (r === 'PENGHULU') return new THREE.TorusGeometry(0.55, 0.19, 8, 18);
    if (r === 'DAREK') return new THREE.ConeGeometry(0.58, 1.25, 4);
    if (r === 'RANTAU_TIMUR') return new THREE.DodecahedronGeometry(0.58, 0);
    return new THREE.SphereGeometry(0.45, 12, 10);
  }

  private buildRoleMeshes() {
    const byRole = new Map<RoleClass, HolderNode[]>();
    for (const r of ROLE_ORDER) byRole.set(r, []);
    for (const h of this.data.holders) {
      const list = byRole.get(h.r) || byRole.get('OTHER')!;
      list.push(h);
    }
    for (const r of ROLE_ORDER) {
      const items = byRole.get(r) || [];
      if (!items.length) continue;
      const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.35, metalness: 0.15 });
      const mesh = new THREE.InstancedMesh(this.geoForRole(r), mat, items.length);
      mesh.userData = { role: r, items };
      this.scene.add(mesh);
      this.roleMeshes.set(r, { mesh, items });
    }
  }

  private makeArc(a: THREE.Vector3, b: THREE.Vector3, liftY: number, liftZ: number, color: string, opacity: number, dashed = false) {
    const mid = a.clone().add(b).multiplyScalar(0.5);
    mid.y += liftY;
    mid.z += liftZ;
    const pts = new THREE.QuadraticBezierCurve3(a, mid, b).getPoints(24);
    const geo = new THREE.BufferGeometry().setFromPoints(pts);
    const mat = dashed
      ? new THREE.LineDashedMaterial({ color, dashSize: 1.5, gapSize: 1.0, transparent: true, opacity })
      : new THREE.LineBasicMaterial({ color, transparent: true, opacity });
    const ln = new THREE.Line(geo, mat);
    if (dashed) ln.computeLineDistances();
    this.scene.add(ln);
    return ln;
  }

  private buildArcs() {
    for (const e of this.data.edges) {
      if (e.edge_kind === 'KIN' || e.edge_kind === 'TITLE_CHAIN') {
        const ha = this.holderById.get(e.from_id);
        const hb = this.holderById.get(e.to_id);
        if (!ha || !hb) continue;
        const a = new THREE.Vector3(ha.x, ha.y, ha.z);
        const b = new THREE.Vector3(hb.x, hb.y, hb.z);
        if (e.edge_kind === 'KIN') {
          this.kinLines.push(this.makeArc(a, b, 2.5, 4.0, '#f472b6', 0.65));
        } else {
          this.titleLines.push(this.makeArc(a, b, 0.5, 1.5, '#64748b', 0.25));
        }
      } else if (e.edge_kind === 'EXILE_ARC' || e.edge_kind === 'RANTAU_ARC' || e.edge_kind === 'SMUGGLING_ARC') {
        const pa = this.polityById.get(e.from_id);
        const pb = this.polityById.get(e.to_id);
        if (!pa || !pb) continue;
        const yy = yearToY(e.year || 1714);
        const a = new THREE.Vector3(pa.x, yy, pa.z);
        const b = new THREE.Vector3(pb.x, yy + 3.0, pb.z);
        if (e.edge_kind === 'SMUGGLING_ARC') {
          this.smugLines.push(this.makeArc(a, b, 8.0, -4.0, '#14b8a6', 0.85, true));
        } else {
          const isExile = e.edge_kind === 'EXILE_ARC';
          this.exileLines.push(this.makeArc(a, b, isExile ? 16.0 : 10.0, isExile ? 10.0 : 4.0, isExile ? '#fb7185' : '#38bdf8', isExile ? 0.82 : 0.45, !isExile));
        }
      }
    }
  }

  setState(opts: { year?: number; lens?: LensMode; lod?: number; focusPolity?: string | null; focusHolder?: string | null; theme?: ThemeMode }) {
    if (opts.year !== undefined) this.activeYear = opts.year;
    if (opts.lens !== undefined) this.activeLens = opts.lens;
    if (opts.lod !== undefined) this.activeLod = opts.lod;
    if (opts.focusPolity !== undefined) this.focusPolity = opts.focusPolity;
    if (opts.focusHolder !== undefined) this.focusHolder = opts.focusHolder;
    if (opts.theme !== undefined) {
      this.theme = opts.theme;
      this.scene.background = new THREE.Color(this.theme === 'dark' ? '#0d1117' : '#f6f1e7');
    }
    this.applyState();
  }

  flyTo(camera: [number, number, number], target: [number, number, number]) {
    this.rig.flyTo(camera, target, 750);
    this.needsRender = true;
  }

  flyToPolity(polityId: string) {
    const p = this.polityById.get(polityId);
    if (!p) return;
    const cy = yearToY(this.activeYear);
    this.rig.flyTo([p.x + 12, Math.max(24, cy + 20), p.z + 36], [p.x, cy, p.z], 700);
    this.needsRender = true;
  }

  private applyState() {
    this.yearPlane.position.set(12, yearToY(this.activeYear), -4);

    const showKin = this.activeLens === 'centrality' || this.activeLens === 'archive';
    const showTitle = this.activeLens === 'archive';
    const showExile = this.activeLens === 'exile' || this.activeLens === 'role';
    for (const l of this.kinLines) l.visible = showKin;
    for (const l of this.titleLines) l.visible = showTitle;
    for (const l of this.exileLines) l.visible = showExile;
    for (const l of this.smugLines) l.visible = this.activeLens === 'exile' || this.activeLens === 'role';

    const dimCol = new THREE.Color(this.theme === 'dark' ? '#1e293b' : '#cbd5e1');
    const m = new THREE.Matrix4();
    const pos = new THREE.Vector3();
    const quat = new THREE.Quaternion();
    const scl = new THREE.Vector3();

    for (const [role, { mesh, items }] of this.roleMeshes) {
      const baseHex = ROLE_COLORS[role];
      items.forEach((h, i) => {
        const lodOk = h.lod <= this.activeLod || this.activeLens === 'archive' || h.id === this.focusHolder || h.p === this.focusPolity;
        if (!lodOk) {
          scl.setScalar(0);
          pos.set(h.x, h.y, h.z);
          m.compose(pos, quat, scl);
          mesh.setMatrixAt(i, m);
          return;
        }
        const inWin = h.y0 - 12 <= this.activeYear && this.activeYear <= h.y1 + 12;
        const inPol = this.focusPolity ? h.p === this.focusPolity : true;
        const isFoc = h.id === this.focusHolder;

        let scale = isFoc ? 2.4 : (inWin && inPol) ? 1.35 : 0.65;
        let col = new THREE.Color(baseHex);

        if (this.activeLens === 'centrality') {
          scale = (0.65 + h.s * 0.75) * (isFoc ? 1.7 : 1.0);
          col = h.b > 0.001 ? new THREE.Color('#f43f5e') : h.s > 1.0 ? new THREE.Color('#f59e0b') : new THREE.Color('#64748b');
        } else if (this.activeLens === 'archive') {
          col = new THREE.Color(h.e === 'L1_VOC_EXONYM' ? '#f59e0b' : '#2dd4bf');
        }

        if (!inPol || (!inWin && this.activeLens === 'role' && !isFoc)) {
          col.lerp(dimCol, 0.72);
        }
        pos.set(h.x, h.y, h.z);
        scl.setScalar(scale);
        m.compose(pos, quat, scl);
        mesh.setMatrixAt(i, m);
        mesh.setColorAt(i, col);
      });
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }
    this.needsRender = true;
  }

  private pickAt(ev: PointerEvent) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.pointer.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
    this.pointer.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
    this.raycaster.setFromCamera(this.pointer, this.camera);

    const roleMeshes = [...this.roleMeshes.values()].map((v) => v.mesh);
    const hits = this.raycaster.intersectObjects(roleMeshes, false);
    for (const hit of hits) {
      if (hit.instanceId === undefined) continue;
      const items = hit.object.userData.items as HolderNode[];
      const h = items[hit.instanceId];
      if (!h) continue;
      if (h.lod <= this.activeLod || this.activeLens === 'archive' || h.p === this.focusPolity) {
        return { kind: 'holder' as const, holder: h };
      }
    }
    const discHits = this.raycaster.intersectObjects(this.polityDiscs, false);
    if (discHits.length) {
      return { kind: 'polity' as const, polity: discHits[0].object.userData.polity as PolityNode };
    }
    return null;
  }

  private bindEvents() {
    this.renderer.domElement.addEventListener('pointermove', (ev) => {
      const hit = this.pickAt(ev);
      if (hit?.kind === 'holder') {
        this.renderer.domElement.style.cursor = 'pointer';
        this.cb.onHoverHolder(hit.holder, ev.clientX, ev.clientY);
      } else {
        this.renderer.domElement.style.cursor = hit?.kind === 'polity' ? 'pointer' : 'grab';
        this.cb.onHoverHolder(null, ev.clientX, ev.clientY);
      }
    });
    this.renderer.domElement.addEventListener('click', (ev) => {
      const hit = this.pickAt(ev);
      if (hit?.kind === 'holder') this.cb.onSelectHolder(hit.holder);
      else if (hit?.kind === 'polity') this.cb.onSelectPolity(hit.polity);
    });
    window.addEventListener('resize', () => this.onResize());
  }

  onResize() {
    const w = Math.max(320, this.host.clientWidth);
    const h = Math.max(240, this.host.clientHeight);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
    this.labelRenderer.setSize(w, h);
    this.needsRender = true;
  }

  private startLoop() {
    const tick = (ts: number) => {
      const dt = Math.min(64, ts - this.lastTs);
      this.lastTs = ts;
      const flying = this.rig.tick(dt);
      const orbited = this.controls.update();
      if (this.needsRender || flying || orbited) {
        this.needsRender = false;
        this.renderer.render(this.scene, this.camera);
        this.labelRenderer.render(this.scene, this.camera);
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
}
