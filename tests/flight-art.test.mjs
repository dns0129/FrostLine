import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import * as THREE from '../vendor/three.module.js';
import { GLTFLoader } from '../vendor/GLTFLoader.js';
import { makeJet, makeJetAssets } from '../aircraft.js';
import { disposeAirframeObjects } from '../imported-airframe.js';

const read = name => readFile(new URL('../assets/models/'+name,import.meta.url));
async function manifest(name) {
  const bytes = await read(name+'.glb');
  return JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)));
}

test('source hashes match the editable Blender masters', async()=>{
  for (const name of ['fa18c','j16','missiles/missiles']) {
    const info = JSON.parse(await read(name+'.metadata.json'));
    const master = await readFile(new URL('../'+info.blend,import.meta.url));
    assert.equal(createHash('sha256').update(master).digest('hex'),info.blend_sha256);
  }
});

test('J-16 exports distinct embedded paint and normal images', async()=>{
  const glb = await manifest('j16');
  const skin = glb.materials.find(m=>m.name.startsWith('J-16 skin'));
  const rgb = glb.textures[skin.pbrMetallicRoughness.baseColorTexture.index].source;
  const normal = glb.textures[skin.normalTexture.index].source;
  assert.notEqual(rgb,normal);
  for (const i of [rgb,normal]) assert.ok(Number.isInteger(glb.images[i].bufferView));
});

test('each flight model has editable detail groups and the crew is independent of the gear', async()=>{
  for (const id of ['fa18c','j16']) {
    const glb = await manifest(id);
    assert.ok(glb.nodes.some(n=>n.extras?.role==='crew'));
    assert.ok(glb.nodes.some(n=>n.extras?.role==='gear' || n.name.startsWith('UC_')));
    const colour = glb.meshes.flatMap(m=>m.primitives).filter(p=>p.attributes.COLOR_0!==undefined);
    assert.ok(colour.length>=6);
    for(const p of colour) assert.equal(glb.accessors[p.attributes.COLOR_0].count,glb.accessors[p.attributes.POSITION].count);
  }
});

test('K-7s use a shared Blender shell with independent formation markings and exhausts',async()=>{
  const bytes = await read('k7.glb');
  const loader = new GLTFLoader();
  loader.register(()=>({ name:'QA_SKIP_RASTER_DECODE', loadTexture:()=>Promise.resolve(new THREE.Texture()) }));
  const {scene} = await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
  let tris=0;
  scene.traverse(o=>{
    if(!o.isMesh) return;
    for(const a of Object.values(o.geometry.attributes))assert.ok(a.array.every(Number.isFinite));
    tris += o.geometry.index.count/3;
  });
  assert.ok(tris>0 && tris<10000);
  const prev=globalThis.document;
  const context = new Proxy({}, { get:(_,key)=>/create.*Gradient/.test(key)?()=>({addColorStop(){}}):()=>{} });
  globalThis.document = { createElement:()=>({getContext:()=>context}) };
  try {
    const shared=makeJetAssets();
    shared.formation=scene;
    const ally=makeJet(shared), rival=makeJet(shared,true);
    function insignia(model){
      let part;
      model.traverse(o=>{if(o.userData.role==='insignia')part=o;});
      return part;
    }
    assert.ok(insignia(ally).visible);
    assert.equal(insignia(rival).visible,false);
    assert.equal(insignia(ally).geometry,insignia(rival).geometry);
    assert.notEqual(ally.userData.exhaust.material,rival.userData.exhaust.material);
    let released=0;
    insignia(ally).geometry.addEventListener('dispose',()=>released++);
    ally.userData.dispose(); rival.userData.dispose();
    assert.equal(released,0);
    disposeAirframeObjects(scene);
    assert.equal(released,1);
  } finally {
    if(prev===undefined)delete globalThis.document;else globalThis.document=prev;
  }
});
