import { getMap, CITY } from './maps.js';

let activeMap = getMap();
export function getActiveMap() { return activeMap; }
export function setActiveMap(id) {
  activeMap = getMap(id);
  indexStructures(activeMap.structures);
  return activeMap;
}

// A fixed 40 m survey shared by collision, relief shading and the briefing.
// Graphics tiers only simplify the drawn triangles. World axes are metres.
export const SIZE = 1025, STEP = 40, EXTENT = (SIZE - 1) * STEP / 2;
const SEABED = -32;
function hash(x, z) {
  let h = Math.imul(x, 374761393) + Math.imul(z, 668265263) | 0;
  h = Math.imul(h ^ h >>> 13, 1274126177);
  return ((h ^ h >>> 16) >>> 0) / 4294967296;
}
function smooth(t) { return t * t * (3 - 2 * t); }
function ramp(a, b, v) { return smooth(Math.min(1, Math.max(0, (v - a) / (b - a)))); }
export function noise2(x, z) {
  const ix = Math.floor(x), iz = Math.floor(z), fx = smooth(x - ix), fz = smooth(z - iz);
  const a = hash(ix, iz), b = hash(ix + 1, iz), c = hash(ix, iz + 1), d = hash(ix + 1, iz + 1);
  return (a + (b - a) * fx) * (1 - fz) + (c + (d - c) * fx) * fz;
}

// Fold successive rotated octaves along their watersheds. Suppress the
// smaller spurs down in the valleys and warp the main fault before folding.
function range(x, z) {
  let u = x / 3570 + .32 * noise2(x / 1470, z / 1900);
  let v = z / 4300 + .29 * noise2(x / 1960 + 80, z / 1100);
  let height = 0, amp = .49, weight = 1;
  for (let i = 0; i < 6; i++) {
    const ridge = 1 - Math.abs(noise2(u, v) * 2 - 1);
    const signal = weight * ridge * ridge;
    height += signal * amp;
    weight = Math.min(1, signal * 2.2 + .18);
    const next = 1.64 * u - 1.28 * v + 13.7;
    v = 1.28 * u + 1.64 * v - 7.2; u = next; amp *= .54;
  }
  return height;
}
function snowfield(x, z) {
  const coastNoise = noise2(x / 880, z / 1240);
  const branch = Math.abs(x + 8200 + 580 * Math.sin(z / 1150)) - 1070
    + Math.max(0, Math.abs(z + 3000) - 4600) * .72 + (coastNoise - .5) * 470;
  const inlet = Math.min(11900 + z, 12900 - z);
  const width = 2360 + 1080 * noise2(x / 3320, z / 2420 + 32) + 400 * coastNoise;
  const headland = 2466 + .0005 * (z + 3700) ** 2;
  const eastBay = 3080 * ramp(2390, 680, Math.abs(z - 4100));
  const main = Math.max(Math.abs(x) - (x < 0 ? Math.min(width, headland) : width + eastBay),
    -inlet + 1350 * (coastNoise - .5));
  const inland = Math.min(branch, main);
  if (inland < -80) return SEABED;
  const fault = noise2(x / 460 + 3, z / 720) * 302 + noise2(x / 165, z / 215) * 87;
  const ridge = range(x + 1200 + fault, z + 810 - fault * .64);
  const valley = 1 - .73 * ramp(940, 100, Math.abs(z - 900 * Math.sin(x / 1370) + 560));
  const gullies = noise2(x / 450 + z / 210, z / 285 + fault * .002);
  const spurs = 230 * (gullies - .5) + (noise2(x / 105, z / 127) - .5) * 108;
  const relief = Math.max(0, ridge * 2610 + spurs * (.28 + ridge) + 410 * noise2(x/1950, z/2450));
  const shelf = 112 * ramp(-62, 125, inland);
  return SEABED + shelf + ramp(0, 2660, inland + (fault - 218)*ramp(50,720,inland)) * (80 + relief * valley)
    + 175 * ramp(0, 460, inland) * noise2(x / 340, z / 330);
}
function desert(x, z) {
  const bend = ramp(-1100, -5400, z) + ramp(3400, 7600, z);
  const centre = bend * (560 * Math.sin(z / 1160) + 360 * Math.sin(z / 710));
  const width = 2250 - bend * 1870 + noise2(x / 1410 + 9, z / 1100) * 450
    + 130 * noise2(x / 380, z / 340) + 54 * noise2(x / 151, z / 132);
  const inland = Math.abs(x - centre) - width;
  if (inland < -120) return SEABED;
  const wind = noise2(x / 850, z / 1180);
  const phase = (x + .48 * z) / 670 + wind * .96 + noise2(x / 280, z / 410) * .15;
  const dune = 1 - Math.abs(Math.sin(Math.PI * phase + .46 * Math.cos(Math.PI * 2 * phase)));
  const sand = (12 + 121 * dune) * (.24 + .76 * wind) + 103 * noise2(x / 2500, z / 2400);
  const fissure = .027 * noise2(x/176,z/221) + .013 * noise2(x/93,z/104);
  const strata = noise2(x / 3600 + wind * .16, z / 3100 + 51) * .7 + .3 * wind
    + .055 * noise2(x / 300, z / 230) + fissure - .025;
  const mesa = 202 * ramp(.41, .54, strata) + 358 * ramp(.538, .565, strata) + 142 * ramp(.55, .65, strata) + 280 * ramp(.65, .67, strata);
  const canyon = Math.abs(z + 4400 + 690 * Math.sin(x / 1090) + 300 * wind);
  const rock = ramp(270, 1030, canyon) * ramp(290, 1220, inland)
    * (x < 0 ? 1 : ramp(4800, 7500, x));
  return SEABED + 42 * ramp(-110, 95, inland) + ramp(0, 920, inland) * sand
    + rock * (mesa + 255 * range(x, z));
}
function coast(x, z) {
  const noise = noise2(x / 1730, z / 2160);
  const variation = ramp(3970, 7800, Math.abs(z + 1960));
  const beach = ramp(0, 1350, -z-150) * (179 + 131*Math.sin(z/540) + 79*noise);
  const shore = -2500 - x + beach + variation * Math.min(180, 3100 * (noise - .56) + 1250 * Math.sin(z / 2000));
  const cape = x - 11300 + 3600 * noise + 1800 * Math.sin(z / 2100) + Math.max(0, -z - 4700) * .64;
  const inland = Math.max(shore, cape);
  if (inland < -180) return SEABED;
  const hills = Math.max(-x - 5840, Math.abs(z + 1960) - 4020, cape);
  return SEABED + (CITY.ground - SEABED) * ramp(-146, 62, inland)
    + ramp(0, 2900, hills) * ramp(0, 1770, inland) * (90 + 1280 * range(x + 700, z + 1750));
}

const fields = new WeakMap();
export function heightField(map) {
  if (fields.has(map)) return fields.get(map);
  const sample = { snowfield, desert, 'city-coast': coast }[map.id];
  const heights = new Float32Array(SIZE * SIZE);
  for (let j = 0; j < SIZE; j++) for (let i = 0; i < SIZE; i++) {
    const x = i * STEP - EXTENT, z = j * STEP - EXTENT;
    const fade = ramp(EXTENT, EXTENT - 2850, Math.max(Math.abs(x), Math.abs(z)));
    heights[j * SIZE + i] = SEABED + (sample(x, z) - SEABED) * fade;
  }
  fields.set(map, heights);
  return heights;
}

export function groundAt(map, x, z) {
  if (Math.abs(x) >= EXTENT || Math.abs(z) >= EXTENT) return SEABED;
  const u = (x + EXTENT) / STEP, v = (z + EXTENT) / STEP;
  const i = Math.floor(u), j = Math.floor(v), p = j * SIZE + i;
  const h = heightField(map), a = u - i, b = v - j;
  if (h[p] === h[p+1] && h[p] === h[p+SIZE] && h[p] === h[p+SIZE+1]) return h[p];
  // Alternating diagonals match the finest binary triangle subdivision.
  if ((i + j) % 2 === 0) return a > b
    ? h[p] * (1-a) + h[p+1] * (a-b) + h[p+SIZE+1] * b
    : h[p] * (1-b) + h[p+SIZE] * (b-a) + h[p+SIZE+1] * a;
  return a+b < 1
    ? h[p] * (1-a-b) + h[p+1] * a + h[p+SIZE] * b
    : h[p+SIZE+1] * (a+b-1) + h[p+1] * (1-b) + h[p+SIZE] * (1-a);
}
export function terrainGroundHeight(x, z) { return groundAt(activeMap, x, z); }

// A small spatial index avoids scanning every city block for every projectile
// and AI clearance sample. This index depends on map geometry, never quality.
const structureCells = new Map();
const structureBounds = new WeakMap();
const CELL_SIZE = 500;
function boundsFor(structure) {
  if (!structureBounds.has(structure)) {
    const cos = Math.cos(structure.rotation || 0), sin = Math.sin(structure.rotation || 0);
    structureBounds.set(structure, { cos, sin,
      x: Math.abs(cos) * structure.width / 2 + Math.abs(sin) * structure.depth / 2,
      z: Math.abs(sin) * structure.width / 2 + Math.abs(cos) * structure.depth / 2 });
  }
  return structureBounds.get(structure);
}
function indexStructures(structures = []) {
  structureCells.clear();
  for (const structure of structures) {
    const bounds = boundsFor(structure);
    for (let ix = Math.floor((structure.x - bounds.x) / CELL_SIZE); ix <= Math.floor((structure.x + bounds.x) / CELL_SIZE); ix++) {
      for (let iz = Math.floor((structure.z - bounds.z) / CELL_SIZE); iz <= Math.floor((structure.z + bounds.z) / CELL_SIZE); iz++) {
        const key = `${ix},${iz}`;
        if (!structureCells.has(key)) structureCells.set(key, []);
        structureCells.get(key).push(structure);
      }
    }
  }
}
indexStructures(activeMap.structures);

export function structureHeight(structure, x, z) {
  const bounds = boundsFor(structure), dx = x - structure.x, dz = z - structure.z;
  if (Math.abs(dx) > bounds.x || Math.abs(dz) > bounds.z) return SEABED;
  const localX = dx * bounds.cos - dz * bounds.sin;
  const localZ = dx * bounds.sin + dz * bounds.cos;
  return Math.abs(localX) <= structure.width / 2 && Math.abs(localZ) <= structure.depth / 2
    ? (structure.y || 0) + structure.height : SEABED;
}

export function terrainHeight(x, z) {
  let height = terrainGroundHeight(x, z);
  if (structureCells.size === 0) return height;
  const structures = structureCells.get(`${Math.floor(x / CELL_SIZE)},${Math.floor(z / CELL_SIZE)}`);
  if (structures) for (const structure of structures) height = Math.max(height, structureHeight(structure, x, z));
  return height;
}
