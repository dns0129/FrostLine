import test from 'node:test';
import assert from 'node:assert/strict';
import { MAPS } from '../maps.js';
import { EXTENT, SIZE, STEP, groundAt, heightField, noise2 } from '../world-math.js';
import { seaIceField } from '../sea-ice.js';
import { tacticalChart } from '../sortie-flow.js';
import { missionBriefing } from '../mission-briefing.js';

for (const map of MAPS) {
  test(map.id + ' has bounded continuous relief and a continuous return to the seabed', () => {
    const h = heightField(map);
    assert.equal(h.length, SIZE*SIZE);
    for (let i = 0; i < SIZE; i++) {
      assert.equal(h[i], -32);
      assert.equal(h[i*SIZE], -32);
      assert.equal(h[h.length-1-i], -32);
      assert.equal(h[h.length-1-i*SIZE], -32);
    }
    let land=0, sea=0, high=0;
    for (let i=0;i<5400;i++) {
      const x=Math.sin(i*27.31)*EXTENT, z=Math.cos(i*91.17)*EXTENT;
      const value=groundAt(map,x,z);
      assert.ok(value>=-32.001 && value<4000);
      assert.equal(groundAt(map,x,z), value);
      const n=noise2(x*.01,z*.01);
      assert.ok(n>=0 && n<=1);
      for (const [dx,dz] of [[.01,0],[0,.01]]) assert.ok(Math.abs(value-groundAt(map,x+dx,z+dz))<.25);
      if (value>0) land++;
      if (value<0) sea++;
      high=Math.max(value,high);
    }
    assert.ok(land>1600 && sea>90);
    assert.ok(high > (map.seaIce ? 2000 : 850));
  });

  test(map.id + ' crosses zero continuously at the waterline', () => {
    const h = heightField(map);
    let crossings=0;
    for (let j=20;j<SIZE-20;j+=10) for (let i=1;i<SIZE-1;i++) {
      const a=h[j*SIZE+i], b=h[j*SIZE+i+1];
      if ((a<0)===(b<0)) continue;
      crossings++;
      const x = (i+a/(a-b))*STEP-EXTENT, z=j*STEP-EXTENT;
      assert.ok(Math.abs(groundAt(map,x,z)) < .001);
    }
    assert.ok(crossings > 120);
  });

  test(map.id + ' chart uses the correct air start and metre-based contours', () => {
    const briefing = missionBriefing({ mode:'intercept', map:map.id });
    assert.deepEqual(briefing.spawn,map.airSpawn);
    const chart=tacticalChart(briefing);
    assert.ok(chart.includes('data-altitude="0"') && chart.includes('data-altitude="500"'));
    assert.ok(chart.includes('translate('+(500+map.airSpawn[0]*.042)+','+(320+map.airSpawn[2]*.033)+')'));
    assert.doesNotMatch(chart,/NaN|Infinity/);
  });
}

test('only snow has drifting ice, concentrated around the western arm', () => {
  const [snow, ...clear]=MAPS;
  assert.ok(seaIceField(snow.seaIce,-8000,-3200)[0]>.85);
  assert.ok(seaIceField(snow.seaIce,0,0)[0]<.1);
  for (const other of clear) assert.deepEqual(seaIceField(other.seaIce,0,0),[0,0,0]);
});
