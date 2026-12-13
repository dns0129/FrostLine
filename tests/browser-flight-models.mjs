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
    if (!localStorage.getItem('frostline-settings')) localStorage.setItem('frostline-settings', JSON.stringify({quality:'high',sound:false,map:'city-coast'}));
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
  assert.ok(report.maps>=10);
  assert.equal(report.painted,11);
  console.log('PASS embedded surface textures on aircraft and all 11 props');
  for(const vehicle of ['aircraft','j16','j20','j35','f35','f22']) {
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
        let bottom=1;
        if (!parked) {
          const v=jet.position.clone();
          jet.traverseVisible(mesh=>{
            if(!mesh.isMesh || mesh===jet.userData.exhaust || mesh===jet.userData.exhaustCore) return;
            const points=mesh.geometry.attributes.position;
            for(let i=0;i<points.count;i++) {
              v.fromBufferAttribute(points,i).applyMatrix4(mesh.matrixWorld).project(world.camera);
              bottom=Math.min(bottom,v.y);
            }
          });
        }
        const active = Object.values(parked?baseScene.jets:world.playerJets).filter(jet=>jet.visible).length;
        return {id:jet.userData.modelId, active, bottom, saved:JSON.parse(localStorage.getItem('frostline-settings')).vehicle,
          player:sim.player.aircraftId, crew, gear:jet.userData.gear.map(o=>o.visible),
          wingmen:wingmen.length,
          error:world.renderer.getContext().getError()};
      },parked);
      assert.equal(result.error,0);
      assert.equal(result.id,vehicle==='aircraft'?'fa18c':vehicle);
      assert.equal(result.saved,vehicle);
      assert.equal(result.active,1);
      assert.ok(result.bottom>-.975,vehicle+' default camera cuts off aircraft at '+result.bottom);
      if (!parked) assert.equal(result.player,result.id);
      assert.ok(result.gear.length && result.gear.every(on=>on===parked));
      assert.ok(result.crew.length && result.crew.every(on=>on!==parked));
      if (!parked) assert.equal(result.wingmen,3);
      const label = result.id+'-'+(parked?'hangar':'flight');
      await page.screenshot({animations:"disabled",path:new URL(label+'.png',out).pathname});
      console.log('PASS '+label+' crew, gear and scene');
    }
    await page.evaluate(()=>window.checkModels.base());
  }
  assert.equal(await page.locator('.flight-card img').evaluateAll(images=>images.filter(image=>image.naturalWidth>0).length),6);
  await page.click('#fleetNext');
  await page.waitForFunction(()=>document.querySelector('#fleetCards').scrollLeft>50,null,{polling:100});
  await page.click('[data-vehicle="burke"]');
  await page.reload();
  await page.waitForFunction(()=>!!window.checkModels,null,{polling:100,timeout:90000});
  await page.click('[data-base="aircraft"]');
  assert.equal(await page.evaluate(()=>window.checkModels.baseScene.jet.userData.modelId),'f22');
  console.log('PASS hangar selection persists through ship selection and reload');
  for (const [width,height,id] of [[390,844,'j35'],[844,390,'f35']]){
    await page.setViewportSize({width,height});
    await page.click('[data-vehicle="'+id+'"]');
    const result=await page.evaluate(()=>{
      const {baseScene,frame}=window.checkModels;
      frame(window.tick+=40);
      const menu=document.getElementById('menu');
      return {id:baseScene.jet.userData.modelId,overflow:menu.scrollWidth-menu.clientWidth};
    });
    assert.equal(result.id,id);
    assert.ok(result.overflow<=1);
    console.log('PASS '+width+'x'+height+' aircraft cards and selection');
  }
  assert.deepEqual(errors,[]);
} finally {
  await browser.close();
}
