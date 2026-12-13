// Metres, Y up. The ten campaign chapters share these three landscapes.
export const DEFAULT_MAP_ID = 'snowfield';

// Blocks follow a 120 m street grid. Open squares, industrial lots, and a
// lower residential belt frame two clusters of tall waterfront offices.
export const CITY = { x: -2680, z: -5800, pitch: 120, rows: 65, columns: 26, ground: 12 };
function waterfront() {
  const buildings = [];
  function add(kind, x, y, z, width, height, depth, color) {
    buildings.push({ id: kind + '-' + buildings.length, kind, x, y, z, width, height, depth, color, rotation: 0 });
  }
  let state = 90377;
  function random() {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  }
  const glass = ['#7599b4', '#54718b', '#8faab4', '#627f92', '#bac4c6'];
  const concrete = ['#bcafa0', '#ccc3ae', '#cad1cf', '#988479', '#9d9fa1', '#d3c9b8'];
  for (let r = 0; r < CITY.rows; r++) for (let c = 0; c < CITY.columns; c++) {
    const x = CITY.x - c * CITY.pitch, z = CITY.z + r * CITY.pitch;
    if ((r > 26 && r < 32 && c > 7 && c < 17) || random() < .09 || (r < 8 && c > 15 + r)) continue;
    const industrial = c < 6 && r > 46;
    const core = Math.max(Math.exp(-((c-5)**2 / 39 + (r-27)**2 / 62)),
      .77 * Math.exp(-((c-4)**2 / 19 + (r-9)**2 / 31)));
    const tower = core > .21 && random() < .86;
    const palette = tower ? glass : concrete;
    const w = tower ? 35 : 40;
    const height = industrial ? 14 : 10 + Math.floor(6 * random() + (tower ? core * (13 + random() * 88) : random() ** 2 * 11)) * 3.5;
    const color = palette[Math.floor(random() * palette.length)];
    const dx = (random() - .5) * 22, dz = (random() - .5) * 22;
    if (industrial) {
      add('warehouse', x, CITY.ground, z, 74 + random()*20, height, 52 + random()*37, color);
    } else if (r === 28 && c === 3) {
      add('building', x, CITY.ground, z, 50, 468, 54, '#49758c');
    } else if (r && !tower && random() < .32) {
      for (const side of [-1,1]) add('building', x + side*24, CITY.ground, z+dz, 32, height, 49+random()*23, color);
    } else {
      add('building', x+dx, CITY.ground, z+dz, w+random()*31, height, w+random()*26, color);
    }
  }
  for (let i = 0; i < 5; i++) {
    const length = [570,440,540,560,450][i];
    add('quay', -2640+length/2, -32, -10 + i * 370, length, 39, 180, '#998d7b');
  }
  return buildings;
}

const daylight = {
  skyZenith: '#235486', skyHorizon: '#c3d4e3', skyBelowHorizon: '#8299a2', sunTint: '#fff1dc',
  waterDeep: '#082c43', waterShallow: '#184957', cloudTint: '#eff6ff', cloudCoverage: .60,
  haze: .85, panoramaMix: .64, fogColor: '#92b1d4', fogDensity: .000052,
  sunColor: '#ffecd6', sunIntensity: 3.1, exposure: .94,
};
function freeze(value) {
  if (value && typeof value === 'object' && !Object.isFrozen(value)) {
    Object.values(value).forEach(freeze); Object.freeze(value);
  }
  return value;
}

export const MAPS = freeze([
  {
    id: DEFAULT_MAP_ID, airSpawn: [-2150, 1100, 4000], name: '雪域', englishName: 'WHITE DIVIDE', subtitle: '雪峰 · 冰湖 · 峡湾',
    description: '沿峡湾北上，西侧山脊背后藏着一条狭长的支湾。越过林线后，留意积雪下的陡崖。',
    structures: [], theme: daylight,
    seaIce: { extent: 20000, background: .28, noise: .27,
      leads: [{ from: [0, 10000], to: [0, -12000], halfWidth: 1300, feather: 1100, floor: .01 }],
      patches: [{ x: -8000, z: -3200, radius: 4600, value: 1, small: .24 },
        { x: 4000, z: -8000, radius: 2700, value: .9, small: .45 }] },
  },
  {
    id: 'desert', airSpawn: [3890, 1100, 4000], name: '沙漠', englishName: 'AMBER WASH', subtitle: '风积沙丘 · 红岩台地 · 曲流',
    description: '顺着河谷飞入赤色岩台，东岸是连绵的风积沙丘，西岸峡谷在高原深处汇合。',
    structures: [],
    theme: { ...daylight, skyZenith: '#336fa0', skyHorizon: '#fed7a9', skyBelowHorizon: '#c59b7a',
      sunTint: '#ffdcac', waterDeep: '#10494f', waterShallow: '#398076', cloudCoverage: .17,
      haze: 1.1, panoramaMix: .29, fogColor: '#c5a38b', fogDensity: .000052, sunColor: '#ffdfb0', sunIntensity: 3.45 },
  },
  {
    id: 'city-coast', airSpawn: [-2870, 1100, 3240], name: '城市海岸线', englishName: 'PACIFIC HEIGHTS', subtitle: '滨海城区 · 集装箱港 · 青山',
    description: '从集装箱港沿海岸飞向双核心城区。沿岸大道以西是山麓街区，东侧海面通向外海。',
    city: CITY, structures: waterfront(),
    theme: { ...daylight, skyZenith: '#1766a1', skyHorizon: '#bde2ef', skyBelowHorizon: '#7ca9bf',
      waterDeep: '#083760', waterShallow: '#137184', cloudCoverage: .43, panoramaMix: .46,
      fogColor: '#a8c8d9', fogDensity: .000066, sunColor: '#fff1d8', sunIntensity: 3.4 },
  },
]);

export function getMap(id = DEFAULT_MAP_ID) {
  return MAPS.find(map => map.id === id) || MAPS[0];
}
