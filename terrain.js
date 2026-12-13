import * as THREE from './vendor/three.module.js';
import { heightField, SIZE, STEP, EXTENT, noise2 } from './world-math.js';
import { getMap } from './maps.js';
import { getQualityPreset } from './quality.js';
import { makeMapScenery } from './map-scenery.js';
import { SUN_DIRECTION } from './atmosphere.js';

const clamp = THREE.MathUtils.clamp;
const smooth = (a, b, value) => { const t = clamp((value - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
// A deterministic, mipmapped data texture replaces per-pixel fractal noise.
// It doubles as a safe local fallback while the original photographed-style
// rock asset loads, and as the patch mask for interrupted coastal wash.
function makeDetailTexture(quality) {
  const size = 128, pixels = new Uint8Array(size * size * 4);
  const periodicNoise = (u, v, scale) => {
    // Blended opposite edges make the resulting texture repeat without seams.
    const a = noise2(u * scale + 7.3, v * scale + 11.7);
    const b = noise2((u - 1) * scale + 7.3, v * scale + 11.7);
    const c = noise2(u * scale + 7.3, (v - 1) * scale + 11.7);
    const d = noise2((u - 1) * scale + 7.3, (v - 1) * scale + 11.7);
    return THREE.MathUtils.lerp(THREE.MathUtils.lerp(a, b, smooth(0, 1, u)), THREE.MathUtils.lerp(c, d, smooth(0, 1, u)), smooth(0, 1, v));
  };
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const u = x / size, v = y / size, p = (y * size + x) * 4;
    const broad = periodicNoise(u, v, 9);
    const mid = periodicNoise(u, v, 23);
    const fine = periodicNoise(u, v, 57);
    pixels[p] = Math.round((broad * .55 + mid * .31 + fine * .14) * 255);
    pixels[p + 1] = Math.round((mid * .7 + fine * .3) * 255);
    pixels[p + 2] = Math.round((broad * .65 + fine * .35) * 255);
    pixels[p + 3] = 255;
  }
  const texture = new THREE.DataTexture(pixels, size, size, THREE.RGBAFormat);
  texture.name = 'Original seamless rock and coastal wash mask';
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.magFilter = THREE.LinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = getQualityPreset(quality).textureAnisotropy;
  texture.needsUpdate = true;
  return texture;
}

// Binary triangle subdivision. Shared edge midpoints inherit both children's
// error before the next coarser level. Adjacent triangles therefore agree on
// every split, including where a cliff meets a nearly level plain.
function makeRelief(heights, budget) {
  const errors = new Float32Array(heights.length);
  function edge(p, delta, left, right) {
    const a = heights[p-delta], b = heights[p+delta], h = heights[p];
    const x = p % SIZE * STEP - EXTENT, z = Math.floor(p / SIZE) * STEP - EXTENT;
    const weight = 1 / (1 + (x*x + z*z) / 26000000);
    const shore = Math.min(h, a, b) <= 0 && Math.max(h, a, b) > 0;
    const error = Math.abs((a + b) * .5 - h) * weight * (shore ? 18 : 1);
    errors[p] = Math.max(errors[p], error, errors[left], errors[right]);
  }
  for (let s = 1; s < SIZE - 1; s *= 2) {
    const stride = s * SIZE;
    for (let j = 0; j < SIZE; j += s) for (let i = j % (2*s) ? 0 : s; i < SIZE; i += 2*s) {
      const p = j * SIZE + i, d = j % (2*s) ? stride : s;
      if (s === 1) edge(p, d, p, p);
      else for (const dx of [-s/2, s/2]) {
        if (i + dx < 0 || i + dx >= SIZE) continue;
        for (const dz of [-s/2, s/2]) {
          if (j + dz < 0 || j + dz >= SIZE) continue;
          edge(p,d,p,p + dx + dz*SIZE);
        }
      }
    }
    for (let j = s; j < SIZE; j += 2*s) for (let i = s; i < SIZE; i += 2*s) {
      const p = j * SIZE + i;
      const diag = ((i + j) / (2*s)) % 2 ? stride + s : stride - s;
      edge(p, diag, p-s, p+s);
      edge(p, diag, p-stride, p+stride);
    }
  }
  // Keep spare triangles for the moving close-up region. Binary search is
  // only done at map/quality changes. Movement never rebuilds the error field.
  const reserve = 5100;
  function count(a, b, c, limit) {
    const m = (a+b)/2;
    if (canSplit(a,b) && errors[m] > limit)
      return count(c,a,m,limit) + count(b,c,m,limit);
    return Math.max(heights[a], heights[b], heights[c]) > -1 ? 1 : 0;
  }
  const last = heights.length - 1;
  let low = 0, high = 256;
  for (let i = 0; i < 15; i++) {
    const mid = (low + high) / 2;
    const visible = count(0,last,SIZE-1,mid) + count(last,0,last-SIZE+1,mid);
    if (visible > budget - reserve) low = mid; else high = mid;
  }
  return movingMesh(heights, errors, high, budget);
}

function canSplit(a, b) {
  return Math.abs(a-b) > SIZE+1 || Math.abs(a%SIZE-b%SIZE) > 1;
}

// The midpoint of a child edge is L/sqrt(8) from its parent midpoint, and
// that edge is L/sqrt(2) long. Expanding the radius by 1.25 L guarantees
// that the ancestor of every requested split is split on BOTH sides.
function movingMesh(heights, errors, limit, budget) {
  const index = new THREE.BufferAttribute(new Uint32Array(budget*3), 1);
  index.setUsage(THREE.DynamicDrawUsage);
  const ids = new Uint32Array(heights.length);
  const positions = [];
  const base = new Uint32Array(budget*3);
  const centers = new Float32Array(budget*3);
  let baseCount = 0;
  function vertex(p) {
    if (!ids[p]) {
      positions.push(p%SIZE*STEP-EXTENT, heights[p], Math.floor(p/SIZE)*STEP-EXTENT);
      ids[p] = positions.length/3;
    }
    return ids[p]-1;
  }
  function build(a,b,c,length) {
    const m = (a+b)/2;
    if (canSplit(a,b) && errors[m] > limit) {
      build(c,a,m,length*Math.SQRT1_2);
      build(b,c,m,length*Math.SQRT1_2);
    } else if (Math.max(heights[a],heights[b],heights[c]) > -1) {
      centers[baseCount] = m%SIZE*STEP-EXTENT;
      centers[baseCount+1] = Math.floor(m/SIZE)*STEP-EXTENT;
      centers[baseCount+2] = length;
      base[baseCount++] = vertex(a);
      base[baseCount++] = vertex(b);
      base[baseCount++] = vertex(c);
    }
  }
  const last = heights.length-1;
  build(0,last,SIZE-1,2*EXTENT*Math.SQRT2);
  build(last,0,last-SIZE+1,2*EXTENT*Math.SQRT2);

  // The fixed mesh never moves. Refine only nearby faces and append their
  // new vertices to a reusable tail. Copy whole runs of distant indices.
  const position = new THREE.BufferAttribute(new Float32Array(positions.length+3*(budget-baseCount/3)), 3);
  position.array.set(positions);
  position.setUsage(THREE.DynamicDrawUsage);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', position);
  geometry.setIndex(index);
  const baseVertices = positions.length/3;
  let cx = Infinity, cz = Infinity, used, vertices, radius;
  function refine(a,b,c,length) {
    const x = (position.getX(a)+position.getX(b))*.5;
    const z = (position.getZ(a)+position.getZ(b))*.5;
    const reach = radius + 1.25*length;
    if (length > STEP*1.5 && (x-cx)**2+(z-cz)**2 < reach*reach) {
      const m = vertices++;
      const p = ((z+EXTENT)/STEP)*SIZE + (x+EXTENT)/STEP;
      position.setXYZ(m,x,heights[p],z);
      refine(c,a,m,length*Math.SQRT1_2);
      refine(b,c,m,length*Math.SQRT1_2);
    } else {
      index.array[used++] = a;
      index.array[used++] = b;
      index.array[used++] = c;
    }
  }
  function update(x, z) {
    if ((x-cx)**2+(z-cz)**2 < 200**2) return;
    cx = x; cz = z;
    for (radius=600; radius>=0; radius-=120) {
      used = 0; vertices = baseVertices;
      let start = 0;
      for (let i=0; i<baseCount && radius>0; i+=3) {
        const length = centers[i+2];
        if (length < STEP*1.5) continue;
        const reach = radius + 1.25*length;
        if ((centers[i]-x)**2 + (centers[i+1]-z)**2 >= reach*reach) continue;
        if (i>start) index.array.set(base.subarray(start,i),used);
        used += i-start;
        refine(base[i],base[i+1],base[i+2],length);
        start = i+3;
        if (used + baseCount-start > index.array.length) break;
      }
      if (used + baseCount-start > index.array.length) continue;
      index.array.set(base.subarray(start,baseCount),used);
      used += baseCount-start;
      break;
    }
    geometry.setDrawRange(0,used);
    index.needsUpdate = true;
    if (vertices > baseVertices) {
      position.clearUpdateRanges();
      position.addUpdateRange(baseVertices*3, (vertices-baseVertices)*3);
      position.needsUpdate = true;
    }
  }
  return { geometry, update };
}

// Sweep from the sun-facing edge. RG stores the surface normal, B the
// visibility of the sun, A the shallow-water mask. Lighting stays detailed
// across all mesh tiers and the same shadow extends over the water.
function reliefTexture(h) {
  const pixels = new Uint8Array(h.length * 4);
  const horizon = new Float32Array(h.length);
  const fall = STEP * SUN_DIRECTION.y / SUN_DIRECTION.x;
  const drift = -SUN_DIRECTION.z / SUN_DIRECTION.x;
  for (let i = SIZE-2; i > 0; i--) for (let j = 1; j < SIZE-1; j++) {
    const p = j * SIZE + i;
    const obstruction = (1-drift) * horizon[p+1] + drift * horizon[p+1-SIZE] - fall;
    horizon[p] = Math.max(obstruction, h[p], 0);
    const nx = h[p-1] - h[p+1], nz = h[p-SIZE] - h[p+SIZE];
    const scale = 127 / Math.sqrt(nx*nx + nz*nz + 4*STEP*STEP);
    pixels[4*p] = Math.round(128 + nx * scale);
    pixels[4*p+1] = Math.round(128 + nz * scale);
    pixels[4*p+2] = Math.round(255 * smooth(-22, 26, Math.max(0,h[p]) - obstruction));
    pixels[4*p+3] = Math.round(255 * smooth(-32, 6, h[p]));
  }
  const texture = new THREE.DataTexture(pixels, SIZE, SIZE);
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

function landMaterial(map, detail, relief, shared, shadow) {
  return new THREE.ShaderMaterial({
    uniforms: {
      ...shared, shadow: { value: shadow ?? null }, detail: { value: detail }, relief: { value: relief },
      sun: { value: SUN_DIRECTION }, light: { value: new THREE.Color(map.theme.sunColor) },
      haze: { value: new THREE.Color(map.theme.fogColor) }, density: { value: map.theme.fogDensity },
    },
    defines: { SNOW: Number(map.id === 'snowfield'), SAND: Number(map.id === 'desert') },
    vertexShader: `
      varying vec3 p;
      void main() {
        p = position;
        gl_Position = projectionMatrix * (viewMatrix * vec4(p,1.));
      }`,
    fragmentShader: `
      varying vec3 p;
      uniform sampler2D detail, relief, rockAlbedo, shadow;
      uniform vec3 sun, light, haze;
      uniform float density, rockAssetReady;
      void main() {
        if (p.y < -.6) discard;
        vec4 survey = texture2D(relief, (p.xz / ${STEP}. + ${SIZE}. * .5) / ${SIZE}.);
        vec2 slope = (survey.rg * 255. - 128.) / 127.;
        vec3 n = normalize(vec3(slope.x, sqrt(max(.001, 1.-dot(slope,slope))), slope.y));
        vec3 w = n*n; w *= w; w /= dot(w,vec3(1.));
        vec2 uv = p.xz + p.y * vec2(.38, .55);
        vec3 grain = texture2D(detail,uv/650.).rgb;
        float broad = texture2D(detail,uv/5800.).r;
        float patches = texture2D(detail,uv/1700.).g;
        float stone = texture2D(rockAlbedo,p.zy/310.).g*w.x
          + texture2D(rockAlbedo,p.xz/370.).g*w.y
          + texture2D(rockAlbedo,p.xy/310.).g*w.z;
        float flake = texture2D(rockAlbedo,uv/69.).g;
        float grit = mix(grain.r, clamp(stone*1.85 + flake*.8, .08, 1.), rockAssetReady);
        float weather = .38 * grain.g + .24 * patches + .38 * grit;
        vec3 broken = texture2D(detail,uv / 230.).rgb - .5;
        float rough = clamp(.4 + .7*(1.-n.y),0.,1.);
        n = normalize(n + rough * (broken*.41 + (grain-.5)*.69));
        vec3 albedo;
        #if SNOW
          float frost = n.y + .78*(weather-.5) + .36*(broad-.5) + .000115*p.y + broken.r*.37;
          float snow = smoothstep(.58,.84,frost);
          vec3 slate = mix(vec3(.012,.017,.026),vec3(.192,.193,.19),grit*grit+.24*weather);
          albedo = mix(slate,vec3(.72,.84,.98)*(.71+.49*weather), snow);
          float woods = (1.-smoothstep(235.,610.,p.y)) * smoothstep(.42,.59,broad+.55*(patches-.5))
            * smoothstep(.53,.74,n.y);
          albedo = mix(albedo,vec3(.028,.066,.077)*(grain.g+.56),woods*.93);
        #elif SAND
          float y = p.y + broad*42. + grain.r*9.;
          float sediment = texture2D(detail, vec2(y / 1520., .19+uv.y/43000.)).g;
          sediment += .055*sin(y*.31) + .09*sin(y*.076+grain.g*4.) + broken.r*.31;
          vec3 rock = mix(vec3(.092,.029,.017),vec3(.515,.19,.072), .38*grit+.62*sediment);
          vec3 sand = mix(vec3(.445,.185,.063),vec3(.92,.58,.24), broad*.65+grain.r*.35);
          albedo = mix(rock,sand,smoothstep(.63,.87,n.y+.19*(weather-.5)-.00037*p.y));
          float wind = texture2D(detail,vec2(uv.x+.49*uv.y,uv.y)*vec2(.009,.0013)).r;
          albedo *= .68 + .23*patches + .35*wind + .11*grit;
        #else
          vec3 scrub = mix(vec3(.025,.076,.037),vec3(.19,.235,.081),smoothstep(.24,.84,broad+.5*weather-.25));
          albedo = mix(vec3(.16,.165,.15)*(.48+grit),scrub,smoothstep(.5,.82,n.y));
          albedo *= .61+.75*grain.g;
          albedo = mix(vec3(.63,.51,.34),albedo,smoothstep(5.,19.,p.y));
          vec2 block = abs(mod(p.xz-vec2(${map.city?.x ?? 0}.,${map.city?.z ?? 0}.)+60.,120.)-60.);
          vec2 district = abs(p.xz-vec2(-4180.,-1960.));
          if (district.x < 1590. && district.y < 3930.) {
            float edge = max(block.x,block.y);
            float street = smoothstep(48.,51.,edge);
            float line = smoothstep(58.7,59.7,edge) * (1.-smoothstep(2.,9.,fwidth(p.x)+fwidth(p.z)));
            vec3 lot = vec3(.19,.19,.174)*(.6+grain.g);
            float garden = smoothstep(.42,.59,patches) * smoothstep(21.,35.,edge) * (1.-smoothstep(42.,48.,edge));
            vec3 pavement = mix(mix(lot,scrub,garden),vec3(.049,.052,.057),street);
            float obstruction = texture2D(shadow,(p.xz+6144.)/vec2(4096.,8192.)).r*510.;
            survey.b *= 1.-smoothstep(10.,21.,obstruction);
            float park = step(abs(p.x+4120.),540.) * step(abs(p.z+2320.),300.);
            albedo = mix(pavement + .31*line,scrub,park);
          } else if (p.x > -2590. && p.x < -2330. && p.z > -5820. && p.z < -180.) {
            // A landscaped promenade separates the last avenue from the sand.
            float across = abs(mod(p.z+5860.,360.)-240.);
            float path = min(across,abs(p.x+2542.+12.*sin(p.z/97.)));
            vec3 verge = mix(vec3(.47,.395,.31),scrub*(.65+grain.g),smoothstep(4.,7.,path));
            float belt = smoothstep(4.,11.,p.y) * (1.-smoothstep(-2520.,-2465.,p.x+22.*sin(p.z/97.)));
            albedo = mix(albedo,verge,belt);
          }
        #endif
        albedo *= mix(.49,1.,smoothstep(0.,5.,p.y));
        float cloud = texture2D(detail,p.xz/24300.).r;
        float direct = max(0., dot(n,sun)) * survey.b * (.54+.46*smoothstep(.24,.56,cloud));
        vec3 ambient = vec3(.142,.206,.319)*(.53+.47*n.y);
        vec3 color = albedo * (ambient + direct*light*1.53);
        float dist = distance(cameraPosition,p);
        float optical = density*dist;
        float fog = 1.-exp(-optical*(.29+optical));
        gl_FragColor = vec4(mix(color,haze,fog),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}

export function makeTerrain(quality = 'high', mapId) {
  const preset = getQualityPreset(quality); quality = preset.id;
  const map = getMap(mapId), heights = heightField(map);
  const group = new THREE.Group(); group.name = 'FrostLine ' + map.englishName;
  group.userData.mapId = map.id;
  let disposed = false;
  const detail = makeDetailTexture(quality);
  const shared = { rockAlbedo: { value: detail }, rockAssetReady: { value: 0 } };
  const relief = reliefTexture(heights);
  group.userData.relief = relief;
  const scenery = makeMapScenery(map, preset);
  const stats = { quality, mapId: map.id, triangles: 0, drawCalls: 0, sceneryInstances: 0,
    structureCount: map.structures.length, terrainBudget: preset.terrainBudget };
  scenery.traverse(mesh => {
    if (!mesh.isMesh) return;
    const count = mesh.isInstancedMesh ? mesh.count : 1;
    stats.triangles += count * (mesh.geometry.index?.count ?? mesh.geometry.attributes.position.count) / 3;
    stats.drawCalls++;
    if (mesh.isInstancedMesh) stats.sceneryInstances += count;
  });
  const sceneryTriangles = stats.triangles;
  const { geometry, update } = makeRelief(heights, preset.terrainBudget - sceneryTriangles);
  const mesh = new THREE.Mesh(geometry, landMaterial(map, detail, relief, shared, scenery.userData.shadow));
  mesh.name = map.englishName + ' relief';
  mesh.userData.ground = true;
  group.add(mesh, scenery);
  stats.drawCalls++;
  group.userData.stats = stats;
  group.userData.update = (_time, camera) => {
    if (!camera) return;
    update(camera.x, camera.z);
    stats.terrainTriangles = geometry.drawRange.count / 3;
    stats.triangles = sceneryTriangles + stats.terrainTriangles;
  };
  group.userData.update(0, { x: map.airSpawn[0], z: map.airSpawn[2] });
  group.userData.ready = typeof document === 'undefined' ? Promise.resolve(false) : new Promise(resolve => {
    new THREE.TextureLoader().load('./assets/rock-albedo.jpg', texture => {
      if (disposed) { texture.dispose(); resolve(false); return; }
      texture.name = 'Original northern slate albedo';
      texture.colorSpace = THREE.SRGBColorSpace;
      texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
      texture.minFilter = THREE.LinearMipmapLinearFilter;
      texture.magFilter = THREE.LinearFilter;
      texture.anisotropy = preset.textureAnisotropy;
      shared.rockAlbedo.value = texture; shared.rockAssetReady.value = 1;
      resolve(true);
    }, undefined, () => resolve(false));
  });
  group.userData.dispose = () => {
    if (disposed) return; disposed = true;
    const geometries = new Set(), materials = new Set(), instances = [];
    group.traverse(object => {
      if (object.geometry) geometries.add(object.geometry);
      if (object.material) for (const owned of Array.isArray(object.material) ? object.material : [object.material]) materials.add(owned);
      if (object.isInstancedMesh) instances.push(object);
    });
    geometries.forEach(geometry => geometry.dispose());
    // InstancedMesh owns GPU instance-matrix/colour buffers independently of
    // its geometry. Its dispose event releases those on quality changes.
    instances.forEach(mesh => mesh.dispose());
    materials.forEach(owned => owned.dispose());
    detail.dispose(); relief.dispose(); scenery.userData.shadow?.dispose();
    if (shared.rockAlbedo.value !== detail) shared.rockAlbedo.value.dispose();
  };
  return group;
}
