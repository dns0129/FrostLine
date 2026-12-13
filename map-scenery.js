import * as THREE from './vendor/three.module.js';
import { groundAt, noise2 } from './world-math.js';
import { SUN_DIRECTION } from './atmosphere.js';

// One instance buffer per material, with all distances in metres.
function instances(name, geometry, material, sites) {
  const mesh = new THREE.InstancedMesh(geometry, material, sites.length);
  const matrix = new THREE.Matrix4(), color = new THREE.Color();
  mesh.name = name;
  sites.forEach(({ x,y,z,width,height,depth,color: tint,rotation = 0 }, i) => {
    matrix.makeRotationY(rotation).scale(new THREE.Vector3(width,height,depth));
    matrix.setPosition(x, y + height * .5, z);
    mesh.setMatrixAt(i, matrix);
    mesh.setColorAt(i, color.set(tint));
  });
  return mesh;
}

// Project building silhouettes onto the streets and neighbouring facades.
// One byte stores the highest shadow at each 4 m sample, in 2 m increments.
function skyline(structures) {
  const w = 1024, h = 2048, values = new Uint8Array(w*h);
  for (const b of structures) {
    const x = b.x + 6144, z = b.z + 6144;
    const row = Math.floor((x - b.width/2) / 4), end = Math.ceil((x + b.width/2) / 4);
    for (let j = Math.floor((z - b.depth/2) / 4); j < Math.ceil((z + b.depth/2) / 4); j++)
      values.fill(Math.ceil((b.y + b.height) / 2), j*w + row, j*w + end);
  }
  const fall = 2 * SUN_DIRECTION.y / SUN_DIRECTION.x;
  for (let j = 1; j < h; j++) for (let i = w-2; i >= 0; i--) {
    const p = j*w+i;
    values[p] = Math.max(values[p], Math.round((values[p+1] + values[p+1-w]) * .5 - fall));
  }
  const texture = new THREE.DataTexture(values,w,h,THREE.RedFormat);
  texture.magFilter = texture.minFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

function architecture(map, shadow) {
  const material = new THREE.ShaderMaterial({
    uniforms: {
      shadow: { value: shadow }, sun: { value: SUN_DIRECTION },
      haze: { value: new THREE.Color(map.theme.fogColor) }, density: { value: map.theme.fogDensity },
    },
    vertexShader: `
      varying vec3 p, tint, n, size, local;
      void main() {
        size = vec3(instanceMatrix[0].x,instanceMatrix[1].y,instanceMatrix[2].z);
        local = (position+.5)*size;
        p = (instanceMatrix * vec4(position,1.)).xyz;
        tint = instanceColor;
        n = normal;
        gl_Position = projectionMatrix * (viewMatrix * vec4(p,1.));
      }`,
    fragmentShader: `
      varying vec3 p, tint, n, size, local;
      uniform sampler2D shadow;
      uniform vec3 sun, haze;
      uniform float density;
      float randomCell(vec2 id) {
        vec3 h = fract(vec3(id.xyx)*.1031);
        h += dot(h,h.yzx+33.33);
        return fract((h.x+h.y)*h.z);
      }
      void main() {
        if(p.y < -.6) discard;
        vec3 view = normalize(cameraPosition-p);
        float tower = smoothstep(67.,105.,size.y);
        vec3 wall = tint;
        float face = dot(local.xz,abs(n.zx));
        float span = dot(size.xz,abs(n.zx));
        vec2 facade = vec2(face/3.2,local.y/3.5);
        vec2 cell = abs(fract(facade)-.5);
        float pixels = max(fwidth(facade.x),fwidth(facade.y));
        float shade = randomCell(floor(facade)+size.xy);
        if(n.y>.5) {
          vec2 edge = min(local.xz,size.xz-local.xz);
          float trim = smoothstep(.48,1.52,min(edge.x,edge.y));
          float lot = randomCell(floor((p.xz-local.xz)/9.));
          float seam = smoothstep(.39,.47,abs(fract(local.x/6.)-.5)) * (1.-smoothstep(2.,6.,fwidth(p.x)));
          vec3 roof = mix(vec3(.084,.102,.117),vec3(.37,.342,.304),lot);
          if (size.y<56. && lot<.23) roof = vec3(.28,.116,.065);
          if (size.y<16.) roof = mix(vec3(.12,.175,.21),vec3(.46,.46,.42),lot);
          if (size.x>120.) roof = vec3(.21,.204,.18);
          wall = mix(tint,roof*(.86+.22*seam),trim);
        } else if(size.y > 16. && size.x < 120.) {
          float glass = (1.-smoothstep(.29+tower*.14,.37+tower*.13,cell.x))
            * (1.-smoothstep(.23+tower*.13,.31+tower*.13,cell.y));
          float band = smoothstep(.37,.46,cell.y);
          vec3 pane = mix(vec3(.023,.042,.057),vec3(.085,.168,.222),tower)*(.6+.78*shade);
          pane += vec3(.19,.26,.3)*pow(1.-abs(dot(view,n)),3.)*tower;
          vec3 detail = mix(tint*(1.-.32*band),pane,glass);
          vec3 average = mix(tint,pane,mix(.46,.74,tower));
          // Keep broad facade divisions readable after individual windows
          // shrink below a pixel. Fade the mullions with distance.
          float bay = abs(fract(face/13.)-.5);
          average *= 1.-.28*smoothstep(.36,.49,bay)*(1.-smoothstep(.9,3.5,pixels));
          wall = mix(detail,average,smoothstep(.25,.92,pixels));
          wall = mix(tint,wall,smoothstep(.7,2.1,min(face,span-face)));
          wall *= .62+.38*smoothstep(0.,42.,local.y);
        }
        vec2 uv = (p.xz+n.xz*6.+6144.) / vec2(4096.,8192.);
        float light = smoothstep(-6.,6.,p.y+6.-texture2D(shadow,uv).r*510.);
        vec3 col = wall*(vec3(.22,.31,.43) + 1.35*max(0.,dot(n,sun))*light);
        float optical = density*distance(p,cameraPosition);
        gl_FragColor = vec4(mix(col,haze,1.-exp(-optical*(.29+optical))),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const blocks = instances('Harbour blocks and piers',new THREE.BoxGeometry(),material,map.structures);
  blocks.userData.structureIds = map.structures.map(b => b.id);
  return blocks;
}

function harbor(group, map, quality) {
  const trees = [];
  const { x, z, pitch, rows, columns } = map.city;
  for (let r=0; r<rows; r++) for (let c=0; c<columns; c++) {
    const park = r>26 && r<32 && c>7 && c<17;
    const count = park ? 11 : (quality === 'low' ? 1 : 3);
    for (let k=0;k<count;k++) {
      const t = noise2(47*r+k,c*39);
      if (!park && t<.26) continue;
      const scale = 9+t*12;
      trees.push({x:x-pitch*c+(park?80*t-40:43),z:z+pitch*r+noise2(k*29+c,r)*84-42,
        y:map.city.ground-1, width:scale*.83,height:scale,depth:scale*.83,color:t>.56?'#455b32':'#61723e'});
    }
  }
  // Break the tree line at cross streets along the beach promenade.
  for (let tz = -5710; tz < -300; tz += quality === 'low' ? 23 : 12) {
    const t = noise2(tz / 21, 7);
    if (Math.abs((tz + 5860) % 360 - 240) < 14 || t < .16) continue;
    const tx = -2583 + t * 23;
    const size = 12 + 11 * t;
    trees.push({ x: tx, z: tz, y: groundAt(map, tx, tz) - 2, width: size, height: size, depth: size,
      color: t > .63 ? '#4e693c' : '#728246' });
  }
  group.add(instances('Tree-lined avenues',new THREE.OctahedronGeometry(.5),
    new THREE.MeshStandardMaterial({ roughness:1 }),trees));
  const shadow = skyline(map.structures);
  group.userData.shadow = shadow;
  group.add(architecture(map, shadow));
  const ornaments = [];
  function box(x,y,z,width,height,depth,color) { ornaments.push({x,y,z,width,height,depth,color}); }
  const cargo = ['#ad4f35','#1a5875','#476861','#c5c0ad','#966f40'];
  for (const [i,b] of map.structures.entries()) {
    const roof = b.y + b.height;
    if (b.kind === 'building' && (i%2 === 0 || b.height > 85)) {
      box(b.x,roof,b.z,b.width*.47,b.height>85 ? 7 : 3,b.depth*.52,'#899498');
      if (b.height>140) box(b.x,roof+7,b.z,3,b.height>400 ? 65 : 18,3,'#8a9299');
    }
    if (b.kind !== 'quay') continue;
    for (let k=0;k<3;k++) {
      const x = b.x + b.width*.45 - 100*k;
      for (const dx of [-11,11]) for (const dz of [-10,10])
        box(x+dx,roof,b.z+dz+60,3,42,3,'#cc5427');
      box(x,roof+42,b.z+87,10,5,116,'#e47234');
      box(x,roof+47,b.z+55,5,22,5,'#c44621');
      box(x,roof+45,b.z+39,14,7,16,'#e6dac2');
    }
    for (let k=0;k<72;k++) box(b.x+b.width*.46-260+k%12*23,roof,b.z-73+Math.floor(k/12)*16,
      19,5+4*((k*7+i)%3),12,cargo[(k*17+i)%5]);
  }
  group.add(instances('Roof plant, cargo stacks and gantry cranes',new THREE.BoxGeometry(),
    new THREE.MeshStandardMaterial({ roughness: .85 }),ornaments));
}

// Grouped tree lines and sandstone debris are decorative. The rigid ground
// and the permanent buildings are identical across graphics budgets.
function scatter(map, preset) {
  const pine = map.id === 'snowfield';
  const sites = [], count = pine ? preset.firCount : preset.rockCount;
  let seed = 1713;
  const random = () => ((seed = (Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
  for (let i=0; i<4200 && sites.length<count; i++) {
    const cx = (random()-.5)*14700, cz = (random()-.5)*16600;
    const center = groundAt(map,cx,cz);
    if (center<22 || center>(pine?470:310)) continue;
    for (let j=0; j<94 && sites.length<count; j++) {
      const x = cx+(random()-.5)*440, z = cz+(random()-.5)*420;
      const y = groundAt(map,x,z);
      if (y<18 || y>(pine?530:330) || Math.abs(groundAt(map,x-11,z)-groundAt(map,x+11,z))>16) continue;
      const size = (pine?17:9)*(1+random());
      sites.push({x,z,y:y-(pine ? 6 : size*.55),width:size*(pine ? .39 : 1.3),height:size,depth:size*(pine ? .39 : .93),
        rotation:random()*6.28, color:pine ? (noise2(x/20,z/20)>.53 ? '#263b40':'#48615f') : '#9d6440'});
    }
  }
  const geometry = pine ? new THREE.ConeGeometry(.5,1,4,1,true) : new THREE.DodecahedronGeometry(.5);
  return instances(pine ? 'Subalpine firs' : 'Sandstone scree',geometry,new THREE.MeshStandardMaterial({ roughness: 1 }),sites);
}
export function makeMapScenery(map, preset) {
  const group = new THREE.Group();
  if (map.city) harbor(group,map,preset.id);
  else group.add(scatter(map,preset));
  return group;
}
