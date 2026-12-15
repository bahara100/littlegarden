import {chromium} from '@playwright/test';
import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';
const out='C:/nikke-playground/docs/design/scarlet-fishing-v2-runtime/';
const browser=await chromium.launch({headless:true}),report=[];
try{
 for(const renderer of ['phaser','canvas']){
  const page=await browser.newPage({viewport:{width:1440,height:1050}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto('http://127.0.0.1:4185/?renderer='+renderer);
  await page.waitForFunction(()=>window.garden?.scarletModel==='ready');
  const water=await page.evaluate(async()=>{
   const {fishingFloat}=await import('/src/scarletFishing.ts'),{footprint}=await import('/src/layout.ts');
   const im=new Image();im.src='/sprites/garden/pond-v2/pond.png';await im.decode();const c=document.createElement('canvas');c.width=256;c.height=160;const cx=c.getContext('2d');cx.drawImage(im,0,0);
   const points=[];for(const turn of [0,1,2,3])for(const legacy of [false,true]){
    const pond={id:'test',kind:'pond',x:.5,z:-2,turn,...legacy?{w:4,d:5}:{}},f=footprint(pond),scale=(f.w+f.d)/240;
    const spots=[];for(let x=f.x-f.w/2+.5;x<f.x+f.w/2;x++)spots.push({x,z:f.z-f.d/2-1.5},{x,z:f.z+f.d/2+1.5});for(let z=f.z-f.d/2+.5;z<f.z+f.d/2;z++)spots.push({x:f.x-f.w/2-1.5,z},{x:f.x+f.w/2+1.5,z});
    for(const a of spots){const p=fishingFloat(a,pond),dx=p.x-f.x,dz=p.z-f.z,sx=Math.round(128+(dx-dz)/scale*(turn%2?-1:1)),sy=Math.round(90+(dx+dz)/2/scale),[r,g,b,alpha]=cx.getImageData(sx,sy,1,1).data;points.push({turn,legacy,sx,sy,water:alpha>0&&g>r+12&&b>r+12});}
   }return {count:points.length,nonWater:points.filter(p=>!p.water)};
  });
  report.push({renderer,water});assert.deepEqual(water.nonWater,[],'floats must land on actual blue water pixels, not rocks or lily pads');
  await page.evaluate(()=>{const g=window.garden;g.life.update=()=>{};g.focus=null;g.zoom=3.5;
   const error=g.restoreLayout({items:[{id:'qa-pond',kind:'pond',x:.5,z:-2,turn:0}],stored:[]});if(error)throw Error(error);
   for(const a of g.life.avatars.values())Object.assign(a,{x:-10,z:-10,phase:'idle',until:1e9,seatId:null});
   if(!g.game){const draw=g.ctx.drawImage.bind(g.ctx);g.ctx.drawImage=(image,...args)=>{
    if(image instanceof HTMLImageElement&&image.src.includes('/scarlet2/'))g.qaArt=image.src;
    return draw(image,...args)};}
  });
  for(const [dir,x,z] of [['se',-4,0],['sw',0,-4.5],['ne',0,4.5],['nw',4,0]]){
   await page.evaluate(({x,z})=>{const g=window.garden,a=g.life.avatars.get('character');Object.assign(a,{x:x+.5,z:z-2,phase:'watching',watchKind:'pond',lookAt:{x:.5,z:-2},watchSpot:{x:x+.5,z:z-2},yaw:Math.atan2(-x,-z),since:g.life.time,until:1e9});},{x,z});
   await page.waitForFunction(()=>document.querySelector('#status-character').textContent==='낚시하는 중');
   await page.waitForTimeout(100);
   const data=await page.evaluate(async()=>{const g=window.garden,sc=g.game?.scene.scenes[0],a=g.life.avatars.get('character');let nativeExact=true;if(sc){const sprite=sc.avatars.get('character').sprite,im=sprite.texture.getSourceImage(),expected=new Image();expected.src='/sprites/scarlet2/fishing-v2/'+sprite.texture.key+'.png?v=sheath-2x-r1';await expected.decode();const c=document.createElement('canvas');c.width=c.height=128;const ctx=c.getContext('2d');ctx.drawImage(im,0,0);const actual=ctx.getImageData(0,0,128,128).data;ctx.clearRect(0,0,128,128);ctx.drawImage(expected,0,0);const want=ctx.getImageData(0,0,128,128).data;nativeExact=actual.every((v,i)=>v===want[i]);}return {source:sc?sc.avatars.get('character').sprite.texture.key:g.qaArt,flip:sc?sc.avatars.get('character').sprite.flipX:null,nativeExact,binding:sc?.fishingBinding.commandBuffer.length,bindingAbove:sc?sc.fishingBinding.depth>sc.avatars.get('character').sprite.depth:null,line:sc?.fishingLine.commandBuffer.length,status:document.querySelector('#status-character').textContent,x:a.x,z:a.z}});
   assert.equal(data.status,'낚시하는 중');assert(data.source.includes('fishing-'+(dir==='sw'?'se':dir==='nw'?'ne':dir)));if(renderer==='phaser'){assert.equal(data.flip,dir==='sw'||dir==='nw');assert(data.line>0&&data.binding>0&&data.bindingAbove);assert(data.nativeExact);}else assert(data.source.includes('/fishing-v2/'));
   await page.locator('#game').screenshot({path:out+`${renderer}-${dir}.png`});report.push({renderer,dir,...data});
  }
  // Real button walks to a safe shoreline; no fishing fixture is used here.
  await page.evaluate(()=>{const g=window.garden;g.life.resume('character');g.life.avatars.get('character').until=1e9});
  await page.locator('#request-fishing').click();
  assert.equal(await page.evaluate(()=>window.garden.life.avatars.get('character').phase),'walking');
  const arrived=await page.evaluate(()=>{const g=window.garden,a=g.life.avatars.get('character');for(let i=0;i<1000&&a.phase==='walking';i++)Object.getPrototypeOf(g.life).update.call(g.life,.05);return {phase:a.phase,x:a.x,z:a.z,lookAt:a.lookAt}});
  assert.equal(arrived.phase,'watching');assert(Math.abs(arrived.x-.5)>=4||Math.abs(arrived.z+2)>=4.5);
  await page.waitForTimeout(100);await page.locator('#game').screenshot({path:out+`${renderer}-button-arrival.png`});
  await page.locator('#resume').click();await page.waitForTimeout(100);
  assert.equal(await page.evaluate(()=>window.garden.life.avatars.get('character').lookAt),null);
  if(renderer==='phaser'){assert.equal(await page.evaluate(()=>window.garden.game.scene.scenes[0].fishingLine.commandBuffer.length),0);assert.equal(await page.evaluate(()=>window.garden.game.scene.scenes[0].fishingBinding.commandBuffer.length),0);assert((await page.evaluate(()=>window.garden.game.scene.scenes[0].avatars.get('character').sprite.texture.key)).includes('idle'));}
  await page.locator('#friend-peach').click();await page.waitForTimeout(100);assert(await page.locator('#request-fishing').isHidden());
  assert.deepEqual(errors,[]);report.push({renderer,buttonWalkAndArrival:arrived,cancelRestoresPose:true,otherFriendsUnaffected:true,errors});
  await page.close();
 }
 await writeFile(out+'verification.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}finally{await browser.close()}
