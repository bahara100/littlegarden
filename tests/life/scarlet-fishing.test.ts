import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { LifeSimulation, activityLabel, walkable } from '../../apps/client/src/simulation';
import { footprint, type PlacedItem } from '../../apps/client/src/layout';
import { SCARLET_FISHING, SCARLET_FISHING_V2, fishingFloat, fishingMarks, fishingBindingMarks, isScarletFishing } from '../../apps/client/src/scarletFishing';
import { SCARLET2 } from '../../apps/client/src/scarlet2';
import { project } from '../../apps/client/src/isometric';

const pond:PlacedItem={id:'lake',kind:'pond',x:.5,z:-2,turn:0};
test('Hong walks to dry ground before fishing, and cancelling clears the pose',()=>{
 const sim=new LifeSimulation(()=>.5);sim.applyLayout([pond]);
 for(const a of sim.avatars.values())a.until=1e9;
 const a=sim.avatars.get('character')!;
 assert.equal(sim.watchPond(a.id,pond.id),null);
 assert.equal(activityLabel(a),'낚시하러 가는 중');assert.equal(isScarletFishing(a),false);
 for(let i=0;i<2000&&a.phase==='walking';i++){sim.update(.05);assert(walkable(a,sim.world));}
 assert.equal(a.phase,'watching');assert.equal(activityLabel(a),'낚시하는 중');assert(isScarletFishing(a));
 const f=footprint(pond);assert(Math.abs(a.x-f.x)>=f.w/2+1.5||Math.abs(a.z-f.z)>=f.d/2+1.5);
 assert(!isScarletFishing({...a,id:'lilac'}));assert(!isScarletFishing({...a,watchKind:'fountain'}));
 sim.resume(a.id);assert.equal(a.lookAt,null);assert(!isScarletFishing(a));
 assert.deepEqual(fishingMarks(a,pond,p=>project(p,18),18,sim.time),[]);
});
test('fishing float stays inside every rotated or legacy lake and line starts at the sheath tip',()=>{
 const sim=new LifeSimulation(()=>.5),a=sim.avatars.get('character')!;
 for(const turn of [0,1,2,3] as const)for(const legacy of [false,true]){
  const lake={...pond,turn,...legacy?{w:4,d:5}:{}};const f=footprint(lake);
  for(const [x,z] of [[-6,0],[0,-6],[0,6],[6,0],[-6,-6],[6,6],[0,0]]){
   const float=fishingFloat({x,z},lake);assert(Number.isFinite(float.x)&&Number.isFinite(float.z));
   assert(Math.abs(float.x-f.x)<=f.w/2-.79&&Math.abs(float.z-f.z)<=f.d/2-.79);
  }
 }
 for(const [x,z,source,mirror] of [[-4,0,'se',false],[0,-4.5,'se',true],[0,4.5,'ne',false],[4,0,'ne',true]] as const){
  Object.assign(a,{x,z,yaw:Math.atan2(-x,-z),phase:'watching',watchKind:'pond',lookAt:{x:0,z:0},since:10});
  const screen=(p:{x:number;z:number})=>project(p,18),marks=fishingMarks(a,pond,screen,18,10),p=screen(a),tip=SCARLET_FISHING.tips[source];
  const start=marks.find(m=>m.color==='#e3d9bf')!;
  assert.equal(start.x,Math.round(p.x+(tip.x/128-.5)*SCARLET2.worldSize*18*(mirror?-1:1)));
  assert.equal(start.y,Math.round(p.y+(tip.y/128-SCARLET2.originY)*SCARLET2.worldSize*18));
  assert(marks.every(m=>Number.isInteger(m.x)&&Number.isInteger(m.y)&&m.w>0&&m.h>0));
  assert.deepEqual(fishingMarks(a,pond,screen,18,10,true),fishingMarks(a,pond,screen,18,30,true));
  assert.notDeepEqual(marks,fishingMarks(a,pond,screen,18,10.4));
 }
});
test('runtime uses the native fishing exports at approved standing size',()=>{
 for(const d of ['se','ne'] as const){
  const bytes=readFileSync(`apps/client/public/${SCARLET_FISHING.sources[d].split('?')[0]}`);
  assert(bytes.equals(readFileSync(`docs/art/pixel/scarlet2-fishing-v2/fishing-${d}.png`)));
  assert.equal(bytes.readUInt32BE(16),128);assert.equal(bytes.readUInt32BE(20),128);
 }
});

test('approved compact pose is the game default and its wrapped end joins the line in all directions',()=>{
 const sim=new LifeSimulation(()=>.5),a=sim.avatars.get('character')!;
 assert.equal(SCARLET_FISHING,SCARLET_FISHING_V2);
 for(const [x,z] of [[-4,0],[0,-4.5],[0,4.5],[4,0]]){
  Object.assign(a,{x,z,yaw:Math.atan2(-x,-z),phase:'watching',watchKind:'pond',lookAt:{x:0,z:0},since:0});
  const screen=(p:{x:number;z:number})=>project(p,36);
  const line=fishingMarks(a,pond,screen,36,0,true,SCARLET_FISHING_V2).find(m=>m.color==='#e3d9bf')!;
  const binding=fishingBindingMarks(a,screen,36,SCARLET_FISHING_V2);
  assert(binding.length>2);assert.equal(binding.at(-1)!.x,line.x);assert.equal(binding.at(-1)!.y,line.y);
  assert.deepEqual(fishingBindingMarks(a,screen,36),binding);
 }
 sim.resume(a.id);assert.deepEqual(fishingBindingMarks(a,p=>project(p,18),18,SCARLET_FISHING_V2),[]);
});
