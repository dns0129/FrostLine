import assert from 'node:assert/strict';
import { readFile, mkdir } from 'node:fs/promises';
import { chromium } from 'playwright';

const out = new URL('../verification/flight-models/', import.meta.url);
await mkdir(out, { recursive: true });
const source = await readFile(new URL('../app.js',import.meta.url),'utf8');
const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || '/usr/bin/chromium',
  headless:true, args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
  const page = await browser.newPage({viewport:{width:1360,height:800},serviceWorkers:'block'});
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  page.on('console', msg => { if (msg.type()==='error') errors.push(msg.text()); });
  page.on('response', r => { if(r.status()>=400)errors.push(r.url()); });
  await page.addInitScript(() => {
    window.requestAnimationFrame = () => 0;
    window.tick = 0;
    Object.defineProperty(performance,'now',{value:()=>window.tick});
    localStorage.setItem('frostline-settings', JSON.stringify({quality:'high',sound:false,map:'city-coast'}));
  });
  await page.route('**/app.js',route=>route.fulfill({contentType:'text/javascript',
    body:source+'\nwindow.checkModels={world,baseScene,sim,frame,start,base};'}));
  await page.goto(process.env.BASE_URL || 'http://127.0.0.1:8778/');
  await page.waitForFunction(()=>!!window.checkModels,null,{polling:100, timeout:90000});
  const report = await page.evaluate(() => {
    const {world} = window.checkModels;
    const maps = new Set();
    for (const jet of [world.jetAssets.formation,...Object.values(world.playerJets)]) {
      jet.traverse(o => {
        if (o.isMesh && o.material.map) maps.add(o.material.map);
        if (o.isMesh && o.material.normalMap) maps.add(o.material.normalMap);
      });
    }
    const props = Object.values(world.missileModels.templates);
    return { loaded: [...maps].every(m=>m.image?.width>0), maps:maps.size,
      painted:props.filter(t=>t.children.some(o=>o.material.map?.image?.width===2048)).length };
  });
  assert.equal(report.loaded,true);
  assert.ok(report.maps>=6);
  assert.equal(report.painted,11);
  console.log('PASS embedded surface textures on aircraft and all 11 props');
  for(const vehicle of ['aircraft','j16']) {
    await page.click('[data-vehicle="'+vehicle+'"]');
    for(const parked of [true,false]){
      const result = await page.evaluate(async parked=>{
        const {world,baseScene,frame,start,sim} = window.checkModels;
        if (!parked) start('campaign');
        await Promise.all([world.sky.userData.ready,world.terrain.userData.ready]);
        for(let i=0;i<3;i++)frame(window.tick+=1000/60);
        const jet=parked?baseScene.jet:world.playerJet;
        const crew=[];
        jet.traverse(o=>{if(o.userData.role==='crew')crew.push(o.visible);});
        const wingmen = sim.allies.filter(a=>{
          let imported = false;
          world.enemies.get(a.id)?.traverse(o=>{if (o.userData.modelId==='k7') imported=true;});
          return imported;
        });
        return {id:jet.userData.modelId, crew, gear:jet.userData.gear.map(o=>o.visible),
          wingmen:wingmen.length,
          error:world.renderer.getContext().getError()};
      },parked);
      assert.equal(result.error,0);
      assert.equal(result.id,vehicle==='aircraft'?'fa18c':'j16');
      assert.ok(result.gear.length && result.gear.every(on=>on===parked));
      assert.ok(result.crew.length && result.crew.every(on=>on!==parked));
      if (!parked) assert.equal(result.wingmen,3);
      const label = result.id+'-'+(parked?'hangar':'flight');
      await page.screenshot({path:new URL(label+'.png',out).pathname});
      console.log('PASS '+label+' crew, gear and scene');
    }
    await page.evaluate(()=>window.checkModels.base());
  }
  assert.deepEqual(errors,[]);
} finally {
  await browser.close();
}
