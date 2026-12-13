import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import * as THREE from '../vendor/three.module.js';
import { GLTFLoader } from '../vendor/GLTFLoader.js';
import { AIRCRAFT, effectiveAircraft, FIGHTER_IDS, normalizeWorkshop } from '../aircraft-systems.js';
import { makeJetAssets } from '../aircraft.js';
import { makeFighter, prepareFighterAssets } from '../imported-airframe.js';

async function loadScene(id) {
  const data = await readFile(new URL('../assets/models/'+id+'.glb',import.meta.url));
  const loader = new GLTFLoader();
  loader.register(()=>({name:'QA_SKIP_RASTER_DECODE',loadTexture:()=>Promise.resolve(new THREE.Texture())}));
  return (await loader.parseAsync(data.buffer.slice(data.byteOffset, data.byteOffset+data.byteLength),'')).scene;
}

function sharedAssets() {
  const previous=globalThis.document;
  const ctx=new Proxy({},{get:(_,name)=>/create.*Gradient/.test(name)?()=>({addColorStop(){}}):()=>{}});
  globalThis.document={createElement:()=>({getContext:()=>ctx})};
  try { return makeJetAssets(); }
  finally {
    if(previous===undefined) delete globalThis.document;
    else globalThis.document=previous;
  }
}

const shared=sharedAssets();
test('all four new airframes inherit saved upgrades once and retain independent defaults',()=>{
  assert.deepEqual(FIGHTER_IDS,['j20','j35','f35','f22']);
  const saved=normalizeWorkshop({version:3,levels:{maneuver:2,engine:1}});
  for(const id of FIGHTER_IDS) {
    const stats=effectiveAircraft(id,normalizeWorkshop(saved)), base=AIRCRAFT[id].base;
    assert.equal(stats.thrust,base.thrust*1.06);
    assert.equal(stats.rollRate,base.rollRate*1.11);
    assert.equal(stats.payloadKg,0);
    assert.deepEqual(saved.loadouts[id],[]);
  }
});

for (const id of FIGHTER_IDS) test(id+': dimensions, independent crew, shared geometry and rendered plume count', async()=>{
  const assets=prepareFighterAssets(await loadScene(id),id);
  const {real}=AIRCRAFT[id];
  assert.equal(assets.metadata.nozzles.length,real.engines);
  const parked=makeFighter(assets,shared,true), flying=makeFighter(assets,shared);
  const box=new THREE.Box3().setFromObject(assets.scene,true);
  const size=box.getSize(new THREE.Vector3());
  assert.ok(Math.abs(size.x-real.spanM)<.08, String(size.x));
  assert.ok(Math.abs(size.z-real.lengthM)<.25, String(size.z));
  assert.ok(Math.abs(box.min.y+assets.metadata.parkedGroundOffset)<.005);
  let triangles=0, crew=0;
  assets.scene.traverse(o=>{
    if(!o.isMesh) return;
    for(const attr of Object.values(o.geometry.attributes)) assert.ok(attr.array.every(Number.isFinite));
    triangles+=o.geometry.index.count/3;
    if(o.userData.role==='crew'){
      crew++;
      const a=parked.getObjectByName(o.name),b=flying.getObjectByName(o.name);
      assert.equal(a.geometry,b.geometry);
      assert.ok(!a.visible && b.visible);
    }
  });
  assert.ok(crew && triangles<24000);
  assert.ok(parked.userData.gear.length && parked.userData.gear.every(o=>o.visible));
  assert.ok(flying.userData.gear.every(o=>!o.visible));
  for (const plume of [flying.userData.exhaust,flying.userData.exhaustCore]){
    const g=plume.geometry;
    assert.equal(Math.min(g.attributes.position.count,g.drawRange.count),g.attributes.position.count*real.engines/2);
    assert.ok(Math.abs(plume.position.z-assets.metadata.nozzles[0][2])<.02);
  }
  const skin=assets.scene.getObjectByProperty('isMesh',true);
  let released=0;
  skin.geometry.addEventListener('dispose',()=>released++);
  parked.userData.dispose(); flying.userData.dispose();
  assert.equal(released,0);
  assets.dispose(); assets.dispose(); assert.equal(released,1);
});

for (const id of ['j16','j20','j35']) test(id+': 八一 markings on both upper wings and outer fins',async()=>{
  const scene=await loadScene(id);
  scene.updateMatrixWorld(true);
  let paint;
  scene.traverse(o=>{ if(o.userData.design==='八一') paint=o; });
  assert.equal(paint.userData.role,'national-markings');
  const {position,color}=paint.geometry.attributes;
  const groups=Array.from({length:4},()=>new Set());
  const point=new THREE.Vector3();
  for (let i=0;i<position.count;i++) {
    point.fromBufferAttribute(position,i).applyMatrix4(paint.matrixWorld);
    if(color.getX(i)<.46) continue;
    groups[Number(point.x>0)+(Math.abs(point.x)>3.45?2:0)].add(color.getY(i)>.3?'gold':'red');
  }
  for(const group of groups) assert.deepEqual(group,new Set(['gold','red']));
});
