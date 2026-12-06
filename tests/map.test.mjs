import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {frame,fit,views} from '../web/map.mjs';
const shapes=JSON.parse(readFileSync(new URL('../web/data/map.json',import.meta.url)));

test('all presets, panning and zoom stay inside the drawing',()=>{
  for(const b of [...Object.values(views).map(v=>frame(...v)),frame(-40,800,100),frame(1900,-1,.01)]){
    assert(b.x>=0&&b.y>=0&&b.x+b.w<=1080.00001&&b.y+b.h<=540.00001);
    assert.equal(b.w,2*b.h);
  }
});
test('the frame includes separated stops and keeps island locators visible',()=>{
  assert.deepEqual(fit([]),frame(...views.World));
  for(const codes of [['PT-20'],['JP','MX'],['FJ','WS'],['AQ'],['GI','IC'],['IL','CY']]){
    const stops=codes.map(c=>shapes[c]),b=fit(stops);
    for(const {pin:[x,y]} of stops)assert(x>=b.x&&x<=b.x+b.w&&y>=b.y&&y<=b.y+b.h);
  }
  assert(fit([shapes.GI]).z>10);
});
test('map paths are finite, locators are bounded and split destinations are distinct',()=>{
  for(const {d,pin:[x,y],span} of Object.values(shapes)){
    assert.match(d,/^M[MLZ0-9., -]+Z$/);assert(x>=0&&x<=1080&&y>=0&&y<=540&&span>=0);
  }
  assert(shapes.IC.pin[1]>shapes.ES.pin[1]);
  assert(shapes['PT-20'].pin[0]<shapes.PT.pin[0]);
  assert(shapes.BQ.pin[1]>230);
});
