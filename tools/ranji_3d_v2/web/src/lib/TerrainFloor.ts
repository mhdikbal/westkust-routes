import * as THREE from 'three';
import type { ThemeMode } from './types';

export const TERRAIN_CX = 12;
export const TERRAIN_CZ = -4;
export const TERRAIN_WIDTH = 156;
export const TERRAIN_DEPTH = 84;
export const TERRAIN_BASE_Y = -5.4;

function hash2d(ix: number, iz: number): number {
  let n = Math.imul(ix, 374761393) + Math.imul(iz, 668265263);
  n = (n ^ (n >>> 13)) >>> 0;
  n = Math.imul(n, 1274126177) >>> 0;
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}

function smoothNoise2d(x: number, z: number): number {
  const ix = Math.floor(x);
  const iz = Math.floor(z);
  const fx = x - ix;
  const fz = z - iz;
  const ux = fx * fx * (3 - 2 * fx);
  const uz = fz * fz * (3 - 2 * fz);
  const a = hash2d(ix, iz);
  const b = hash2d(ix + 1, iz);
  const c = hash2d(ix, iz + 1);
  const d = hash2d(ix + 1, iz + 1);
  return (a + (b - a) * ux) + ((c - a) + (a - b - c + d) * ux) * uz;
}

function fbm2d(x: number, z: number, octaves = 4): number {
  let val = 0;
  let amp = 0.5;
  let freq = 1;
  let norm = 0;
  for (let i = 0; i < octaves; i++) {
    val += amp * (smoothNoise2d(x * freq, z * freq) * 2 - 1);
    norm += amp;
    amp *= 0.5;
    freq *= 2.04;
  }
  return val / norm;
}

function ridgedNoise2d(x: number, z: number, octaves = 4): number {
  let sum = 0;
  let amp = 0.55;
  let freq = 1;
  let norm = 0;
  for (let i = 0; i < octaves; i++) {
    const n = smoothNoise2d(x * freq, z * freq) * 2 - 1;
    const ridge = 1 - Math.abs(n);
    sum += amp * (ridge * ridge);
    norm += amp;
    amp *= 0.5;
    freq *= 2.08;
  }
  return sum / norm;
}

function gaussian2d(x: number, z: number, cx: number, cz: number, sx: number, sz: number): number {
  const dx = (x - cx) / sx;
  const dz = (z - cz) / sz;
  return Math.exp(-0.5 * (dx * dx + dz * dz));
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

/**
 * Deterministic topographic elevation function aligned to `POLITY_TOPOLOGY`:
 * - X in [-66, +90] (North-West Barus/Singkil -> South-East Indrapura/Kerinci/Silebar)
 * - Z in [+12..+38]: Indian Ocean bathymetry & Mentawai island ridge
 * - Z in [+2..+12]: Pasisia Barat coastal plain
 * - Z in [-21..-4]: Bukit Barisan cordillera (Talamau, Maninjau caldera, Singgalang, Marapi, Sago, Talang, Kerinci)
 * - Z in [-46..-22]: Rantau Timur river valleys sloping toward the Strait of Malacca
 */
export function sampleTerrainHeight(x: number, z: number): number {
  const shoreWestZ = 12.2 + 1.45 * Math.sin(x * 0.062 + 0.4) + 0.75 * Math.cos(x * 0.135 - 0.3);
  const shoreEastZ = -37.2 + 1.15 * Math.sin(x * 0.055 - 0.5);

  // Land mask fades smoothly at the Indian Ocean shoreline (south) and Malacca Strait (north-east)
  const westCoastMask = 1 - smoothstep(shoreWestZ - 2.4, shoreWestZ + 1.8, z);
  const eastCoastMask = smoothstep(shoreEastZ - 2.2, shoreEastZ + 3.0, z);
  const landMask = westCoastMask * eastCoastMask;

  // Bathymetric shelf (Indian Ocean + Malacca Strait)
  const oceanDepth =
    -3.75 * smoothstep(shoreWestZ - 0.2, 32.0, z) -
    0.75 * smoothstep(shoreEastZ + 1.2, -45.5, z) +
    0.35 * fbm2d(x * 0.09 + 11.2, z * 0.09 - 3.7, 3);

  // Mentawai outer island arc ridge (Nias -> Siberut -> Sipora -> Pagai hint around Z=21..25)
  const mentawaiEnvelope = Math.exp(-0.5 * Math.pow((z - 22.6) / 2.2, 2)) * smoothstep(-32, -8, x) * (1 - smoothstep(42, 62, x));
  const mentawaiIslands = mentawaiEnvelope * Math.max(0, ridgedNoise2d(x * 0.14 + 4.1, z * 0.18, 3) - 0.36) * 5.2;

  // Bukit Barisan ridge backbone meandering slightly along Z around -13.8
  const spineZ = -13.8 + 1.85 * Math.sin(x * 0.044 + 0.65) + 0.85 * fbm2d(x * 0.035, 3.1, 2);
  const spineBand = Math.exp(-0.5 * Math.pow((z - spineZ) / 6.2, 2));
  const spineBroad = Math.exp(-0.5 * Math.pow((z - (spineZ + 1.2)) / 10.5, 2));

  // Mountain relief + foothills
  const ridge = ridgedNoise2d(x * 0.072 + 2.3, z * 0.088 - 1.4, 4);
  const detail = fbm2d(x * 0.16 - 5.1, z * 0.16 + 7.4, 4);

  // Named Minangkabau & West Sumatra highlands anchored to Darek coordinates
  const talamau = 2.65 * gaussian2d(x, z, -24.0, -12.0, 5.2, 4.4);
  const singgalang = 3.05 * gaussian2d(x, z, -3.5, -11.5, 4.8, 4.2);
  const marapi = 3.65 * gaussian2d(x, z, 15.5, -14.0, 5.6, 4.6);
  const sago = 2.55 * gaussian2d(x, z, 37.5, -16.2, 5.4, 4.3);
  const talang = 2.75 * gaussian2d(x, z, 55.5, -13.0, 5.2, 4.4);
  const kerinci = 4.15 * gaussian2d(x, z, 70.5, -14.8, 5.5, 4.8);

  // Danau Maninjau volcanic caldera (X=-18, Z=-14): raised rim with sunken crater floor
  const maninjauR = Math.hypot((x + 18.0) / 4.2, (z + 14.0) / 3.8);
  const maninjauRim = 2.15 * Math.exp(-0.5 * Math.pow((maninjauR - 0.95) / 0.42, 2));
  const maninjauPit = -2.25 * Math.exp(-0.5 * Math.pow(maninjauR / 0.52, 2));

  // Major river valleys (Batang Hari / Indragiri / Kampar on east; Batang Anai / Tarusan / Indrapura on west)
  const kamparValley = -0.62 * Math.exp(-0.5 * Math.pow((x - 12.0) / 4.2, 2)) * smoothstep(-16, -34, z);
  const indragiriValley = -0.58 * Math.exp(-0.5 * Math.pow((x - 28.0) / 4.5, 2)) * smoothstep(-16, -34, z);
  const batangHariValley = -0.68 * Math.exp(-0.5 * Math.pow((x - 44.0) / 5.0, 2)) * smoothstep(-16, -34, z);
  const pasisiaPlains = 0.52 + 0.34 * detail;

  const mountainElevation =
    spineBand * (1.35 + 2.35 * ridge) +
    spineBroad * 0.72 +
    talamau +
    singgalang +
    marapi +
    sago +
    talang +
    kerinci +
    maninjauRim +
    maninjauPit;

  const landHeight =
    Math.max(0.08, pasisiaPlains + 0.55 * spineBroad + mountainElevation + kamparValley + indragiriValley + batangHariValley);

  const combined = oceanDepth * (1 - landMask) + landHeight * landMask + mentawaiIslands;
  return Math.max(-4.2, Math.min(6.6, combined));
}

export class TerrainFloor {
  public readonly group = new THREE.Group();
  private uniforms = {
    uThemeMix: { value: 0.0 }, // 0 = dark slate cartographic, 1 = light archival parchment
    uContourEnabled: { value: 1.0 },
    uContourStep: { value: 0.42 },
    uMajorEvery: { value: 5.0 },
  };
  private waterMat: THREE.MeshStandardMaterial;
  private skirtMat: THREE.MeshStandardMaterial;

  constructor(initialTheme: ThemeMode = 'dark') {
    const terrainGeo = this.buildTerrainGeometry();
    const terrainMat = this.buildContourTerrainMaterial();
    const terrainMesh = new THREE.Mesh(terrainGeo, terrainMat);
    terrainMesh.receiveShadow = true;
    this.group.add(terrainMesh);

    // Translucent sea surface plane at y = 0 so submerged bathymetric contours remain legible
    this.waterMat = new THREE.MeshStandardMaterial({
      color: '#0b2540',
      roughness: 0.24,
      metalness: 0.16,
      transparent: true,
      opacity: 0.34,
      depthWrite: false,
    });
    const waterGeo = new THREE.PlaneGeometry(TERRAIN_WIDTH - 0.12, TERRAIN_DEPTH - 0.12, 1, 1);
    waterGeo.rotateX(-Math.PI / 2);
    waterGeo.translate(TERRAIN_CX, 0.0, TERRAIN_CZ);
    const waterMesh = new THREE.Mesh(waterGeo, this.waterMat);
    this.group.add(waterMesh);

    // Museum diorama plinth walls framing the relief slice cleanly
    this.skirtMat = new THREE.MeshStandardMaterial({
      color: '#111827',
      roughness: 0.88,
      metalness: 0.08,
      side: THREE.DoubleSide,
    });
    const skirtMesh = new THREE.Mesh(this.buildPlinthSkirtGeometry(terrainGeo), this.skirtMat);
    this.group.add(skirtMesh);

    this.setTheme(initialTheme);
  }

  public getHeight(x: number, z: number): number {
    return sampleTerrainHeight(x, z);
  }

  public setTheme(theme: ThemeMode): void {
    const isLight = theme === 'light';
    this.uniforms.uThemeMix.value = isLight ? 1.0 : 0.0;
    this.waterMat.color.set(isLight ? '#7fb4cf' : '#0b2540');
    this.waterMat.opacity = isLight ? 0.28 : 0.34;
    this.skirtMat.color.set(isLight ? '#cfc5b4' : '#111827');
  }

  public setContoursVisible(visible: boolean): void {
    this.uniforms.uContourEnabled.value = visible ? 1.0 : 0.0;
  }

  private buildTerrainGeometry(): THREE.PlaneGeometry {
    const segX = 224;
    const segZ = 128;
    const geo = new THREE.PlaneGeometry(TERRAIN_WIDTH, TERRAIN_DEPTH, segX, segZ);
    geo.rotateX(-Math.PI / 2);
    geo.translate(TERRAIN_CX, 0, TERRAIN_CZ);

    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const wx = pos.getX(i);
      const wz = pos.getZ(i);
      pos.setY(i, sampleTerrainHeight(wx, wz));
    }
    pos.needsUpdate = true;
    geo.computeVertexNormals();
    return geo;
  }

  private buildPlinthSkirtGeometry(terrainGeo: THREE.PlaneGeometry): THREE.BufferGeometry {
    const segX = 224;
    const segZ = 128;
    const cols = segX + 1;
    const rows = segZ + 1;
    const tPos = terrainGeo.attributes.position;
    const verts: number[] = [];

    const pushEdgeStrip = (indices: number[]) => {
      for (let i = 0; i < indices.length - 1; i++) {
        const i0 = indices[i];
        const i1 = indices[i + 1];
        const x0 = tPos.getX(i0);
        const y0 = tPos.getY(i0);
        const z0 = tPos.getZ(i0);
        const x1 = tPos.getX(i1);
        const y1 = tPos.getY(i1);
        const z1 = tPos.getZ(i1);
        verts.push(
          x0, y0, z0, x0, TERRAIN_BASE_Y, z0, x1, y1, z1,
          x1, y1, z1, x0, TERRAIN_BASE_Y, z0, x1, TERRAIN_BASE_Y, z1,
        );
      }
    };

    // North edge (row 0), South edge (row rows-1), West edge (col 0), East edge (col cols-1)
    const north: number[] = [];
    const south: number[] = [];
    for (let c = 0; c < cols; c++) {
      north.push(c);
      south.push((rows - 1) * cols + c);
    }
    const west: number[] = [];
    const east: number[] = [];
    for (let r = 0; r < rows; r++) {
      west.push(r * cols);
      east.push(r * cols + (cols - 1));
    }

    pushEdgeStrip(north);
    pushEdgeStrip(south);
    pushEdgeStrip(west);
    pushEdgeStrip(east);

    const skirtGeo = new THREE.BufferGeometry();
    skirtGeo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    skirtGeo.computeVertexNormals();
    return skirtGeo;
  }

  private buildContourTerrainMaterial(): THREE.MeshStandardMaterial {
    const mat = new THREE.MeshStandardMaterial({
      color: '#ffffff',
      roughness: 0.92,
      metalness: 0.04,
    });

    mat.onBeforeCompile = (shader: {
      uniforms: Record<string, { value: unknown }>;
      vertexShader: string;
      fragmentShader: string;
    }) => {
      shader.uniforms.uThemeMix = this.uniforms.uThemeMix;
      shader.uniforms.uContourEnabled = this.uniforms.uContourEnabled;
      shader.uniforms.uContourStep = this.uniforms.uContourStep;
      shader.uniforms.uMajorEvery = this.uniforms.uMajorEvery;

      shader.vertexShader =
        `varying float vTerrainY;\n` +
        shader.vertexShader.replace(
          '#include <begin_vertex>',
          `#include <begin_vertex>\nvTerrainY = position.y;`,
        );

      shader.fragmentShader =
        `varying float vTerrainY;\n` +
        `uniform float uThemeMix;\n` +
        `uniform float uContourEnabled;\n` +
        `uniform float uContourStep;\n` +
        `uniform float uMajorEvery;\n` +
        `vec3 sumatraHypsoDark(float h) {\n` +
        `  if (h < 0.0) {\n` +
        `    float t = clamp((h + 4.2) / 4.2, 0.0, 1.0);\n` +
        `    return mix(vec3(0.055, 0.115, 0.195), vec3(0.110, 0.225, 0.305), t);\n` +
        `  }\n` +
        `  if (h < 0.95) return mix(vec3(0.145, 0.235, 0.205), vec3(0.205, 0.295, 0.225), h / 0.95);\n` +
        `  if (h < 2.4) return mix(vec3(0.205, 0.295, 0.225), vec3(0.320, 0.315, 0.245), (h - 0.95) / 1.45);\n` +
        `  if (h < 4.4) return mix(vec3(0.320, 0.315, 0.245), vec3(0.455, 0.395, 0.325), (h - 2.4) / 2.0);\n` +
        `  return mix(vec3(0.455, 0.395, 0.325), vec3(0.625, 0.570, 0.515), clamp((h - 4.4) / 2.2, 0.0, 1.0));\n` +
        `}\n` +
        `vec3 sumatraHypsoLight(float h) {\n` +
        `  if (h < 0.0) {\n` +
        `    float t = clamp((h + 4.2) / 4.2, 0.0, 1.0);\n` +
        `    return mix(vec3(0.660, 0.775, 0.845), vec3(0.805, 0.875, 0.905), t);\n` +
        `  }\n` +
        `  if (h < 0.95) return mix(vec3(0.840, 0.865, 0.765), vec3(0.775, 0.825, 0.680), h / 0.95);\n` +
        `  if (h < 2.4) return mix(vec3(0.775, 0.825, 0.680), vec3(0.765, 0.720, 0.575), (h - 0.95) / 1.45);\n` +
        `  if (h < 4.4) return mix(vec3(0.765, 0.720, 0.575), vec3(0.685, 0.605, 0.495), (h - 2.4) / 2.0);\n` +
        `  return mix(vec3(0.685, 0.605, 0.495), vec3(0.865, 0.820, 0.760), clamp((h - 4.4) / 2.2, 0.0, 1.0));\n` +
        `}\n` +
        shader.fragmentShader
          .replace(
            '#include <color_fragment>',
            `#include <color_fragment>\n` +
              `vec3 hypsoCol = mix(sumatraHypsoDark(vTerrainY), sumatraHypsoLight(vTerrainY), uThemeMix);\n` +
              `diffuseColor.rgb *= hypsoCol;`,
          )
          .replace(
            '#include <dithering_fragment>',
            `#include <dithering_fragment>\n` +
              `if (uContourEnabled > 0.5) {\n` +
              `  float coord = vTerrainY / uContourStep;\n` +
              `  float deriv = max(fwidth(coord), 0.0001);\n` +
              `  float distMinor = abs(fract(coord - 0.5) - 0.5) / deriv;\n` +
              `  float minorLine = 1.0 - smoothstep(0.55, 1.35, distMinor);\n` +
              `\n` +
              `  float majorCoord = vTerrainY / (uContourStep * uMajorEvery);\n` +
              `  float majorDeriv = max(fwidth(majorCoord), 0.0001);\n` +
              `  float distMajor = abs(fract(majorCoord - 0.5) - 0.5) / majorDeriv;\n` +
              `  float majorLine = 1.0 - smoothstep(0.85, 1.85, distMajor);\n` +
              `\n` +
              `  float shoreDist = abs(vTerrainY) / max(fwidth(vTerrainY), 0.0001);\n` +
              `  float shoreLine = 1.0 - smoothstep(0.95, 2.0, shoreDist);\n` +
              `\n` +
              `  vec3 landMinorCol = mix(vec3(0.93, 0.87, 0.72), vec3(0.36, 0.28, 0.19), uThemeMix);\n` +
              `  vec3 landMajorCol = mix(vec3(0.97, 0.76, 0.36), vec3(0.24, 0.16, 0.09), uThemeMix);\n` +
              `  vec3 seaLineCol   = mix(vec3(0.45, 0.74, 0.90), vec3(0.24, 0.45, 0.62), uThemeMix);\n` +
              `  vec3 shoreCol     = mix(vec3(0.55, 0.84, 0.94), vec3(0.16, 0.38, 0.55), uThemeMix);\n` +
              `\n` +
              `  float isLand = step(0.02, vTerrainY);\n` +
              `  float isSea = 1.0 - step(-0.08, vTerrainY);\n` +
              `  gl_FragColor.rgb = mix(gl_FragColor.rgb, landMinorCol, minorLine * 0.22 * isLand);\n` +
              `  gl_FragColor.rgb = mix(gl_FragColor.rgb, landMajorCol, majorLine * 0.46 * isLand);\n` +
              `  gl_FragColor.rgb = mix(gl_FragColor.rgb, seaLineCol, minorLine * 0.18 * isSea);\n` +
              `  gl_FragColor.rgb = mix(gl_FragColor.rgb, shoreCol, shoreLine * 0.55);\n` +
              `}`,
          );
    };

    return mat;
  }
}
