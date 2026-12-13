import test from 'node:test';
import assert from 'node:assert/strict';
import { MAPS, DEFAULT_MAP_ID, getMap } from '../maps.js';
import { getActiveMap, setActiveMap, groundAt, terrainGroundHeight, terrainHeight, structureHeight } from '../world-math.js';
import { createDefaultFleet, updateDefaultFleet } from '../ambient-fleet.js';
import { NAVAL_MODELS } from '../naval-models.js';

test.afterEach(() => setActiveMap(DEFAULT_MAP_ID));

test('only the three immutable landscapes remain and invalid preferences fall back to snow', () => {
  assert.deepEqual(MAPS.map(m => m.id), ['snowfield','desert','city-coast']);
  assert.deepEqual(MAPS.map(m => m.name), ['雪域','沙漠','城市海岸线']);
  for (const map of MAPS) {
    assert.ok(Object.isFrozen(map) && Object.isFrozen(map.structures) && Object.isFrozen(map.airSpawn));
    assert.ok(map.name && map.englishName && map.description);
    assert.equal(setActiveMap(map.id), map);
    assert.equal(getActiveMap(), map);
    const [x,y,z] = map.airSpawn;
    for (let ahead=0; ahead<=4000; ahead+=40) assert.ok(y > terrainHeight(x,z-ahead)+300);
  }
  assert.equal(getMap('missing-map'), MAPS[0]);
  assert.equal(setActiveMap('missing-map'), MAPS[0]);
});

test('each map has distinct real terrain and collision uses the same ground field as rendering', () => {
  const signatures = new Set();
  for (const map of MAPS) {
    setActiveMap(map.id);
    const signature = [];
    for (let index = 0; index < 600; index++) {
      const x = Math.sin(index * 27.31) * 18000, z = Math.cos(index * 91.17) * 28000;
      const ground = groundAt(map, x, z);
      const collision = Math.max(ground, ...map.structures.map(structure => structureHeight(structure, x, z)));
      assert.equal(terrainGroundHeight(x, z), ground);
      assert.equal(terrainHeight(x, z), collision);
      assert.ok(Number.isFinite(collision));
      assert.equal(terrainHeight(x, z), terrainHeight(x, z));
      signature.push(ground.toFixed(2));
    }
    signatures.add(signature.join(','));
  }
  assert.equal(signatures.size, MAPS.length, 'map selection changes geography as well as lighting');
});

test('every map keeps the mission approach and complete fleet hull footprints in deep water', () => {
  const fleet = createDefaultFleet();
  for (const map of MAPS) {
    setActiveMap(map.id);
    for (let z = 4000; z >= -1700; z -= 100) for (let x = -2050; x <= 2050; x += 100) {
      assert.ok(terrainHeight(x, z) <= -10, `${map.id} approach at ${x}, ${z}`);
    }
    for (let time = 0; time <= 1100; time += 5) {
      updateDefaultFleet(fleet, time);
      for (const ship of fleet) {
        const definition = NAVAL_MODELS[ship.type], c = Math.cos(ship.heading), s = Math.sin(ship.heading);
        for (const x of [-definition.beam / 2, 0, definition.beam / 2]) {
          for (const z of [-definition.length / 2, 0, definition.length / 2]) {
            assert.ok(terrainHeight(ship.pos.x + x * c + z * s, ship.pos.z - x * s + z * c) <= -10,
              `${map.id} ${ship.id} full hull at ${time}`);
          }
        }
      }
    }
  }
});

test('desert has a continuous winding waterway, high mesas and lower dune fields', () => {
  setActiveMap('desert');
  for (let z=-11000;z<=11000;z+=100) {
    let open = 0;
    for (let x=-1800;x<=1800;x+=50) if (terrainHeight(x,z) < -10) open++;
    assert.ok(open >= 13, 'navigable cross section at '+z);
  }
  let high=0, dune=0;
  for (let z=-9000; z<9000; z+=100) {
    high = Math.max(high, terrainHeight(-5400,z));
    dune = Math.max(dune, terrainHeight(4000,z));
  }
  assert.ok(high>850 && dune>115 && dune<280);
});

test('city buildings have grounded metre scale footprints and collide at their visible rooftops', () => {
  const map = setActiveMap('city-coast');
  assert.ok(map.structures.filter(structure => structure.kind === 'building').length >= 1500);
  for (const structure of map.structures) {
    const roof = structure.y + structure.height;
    assert.equal(terrainHeight(structure.x, structure.z), Math.max(roof, terrainGroundHeight(structure.x, structure.z)));
    assert.equal(structureHeight(structure, structure.x, structure.z), roof);
    if (structure.kind === 'quay') continue;
    for (const dx of [-structure.width / 2, structure.width / 2]) for (const dz of [-structure.depth / 2, structure.depth / 2]) {
      assert.equal(terrainGroundHeight(structure.x + dx, structure.z + dz), structure.y);
    }
    assert.ok(structure.height <= 480 && structure.width <= 100 && structure.depth <= 100);
  }
  const rotated = { x: 10, z: 20, y: 5, width: 20, depth: 80, height: 40, rotation: Math.PI / 2 };
  assert.equal(structureHeight(rotated, 45, 20), 45);
  assert.equal(structureHeight(rotated, 10, 35), -32);
  setActiveMap('snowfield');
  const building = map.structures[0];
  assert.notEqual(terrainHeight(building.x, building.z), building.y + building.height, 'switching maps clears the city collision index');
});
