import {chromium} from '@playwright/test';
import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';
const out='C:/nikke-playground/docs/design/scarlet-fishing-v2-lake/';
const browser=await chromium.launch({headless:true}),report=[];
try{
 for(const [viewport,width,height] of [['desktop',1440,1100],['mobile',390,844]]){
  const page=await browser.newPage({viewport:{width,height}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)errors.push(r.url());});
  await page.addInitScript(()=>localStorage.setItem('fishing-review-sentinel','unchanged'));
  await page.goto('http://127.0.0.1:4185/scarlet2-fishing-v2/lake.html');await page.waitForFunction(()=>window.fishingLakePreview?.ready);
  const storage=await page.evaluate(()=>JSON.stringify({...localStorage}));
  await page.evaluate(()=>{
   const g=window.fishingLakePreview.garden,draw=g.ctx.drawImage.bind(g.ctx),rect=g.ctx.fillRect.bind(g.ctx);
   g.qa=[];g.ctx.drawImage=(im,...args)=>{if(im instanceof HTMLImageElement&&im.src.includes('/scarlet2/fishing-v2/'))g.qa.push('sprite:'+im.src);return draw(im,...args)};
   g.ctx.fillRect=(...args)=>{if(g.ctx.fillStyle==='#a98b64')g.qa.push('binding');return rect(...args)};
  });
  for(const dir of ['se','sw','ne','nw'])for(const close of [false,true]){
   await page.locator(`[data-dir="${dir}"]`).click();await page.locator(close?'#close':'#wide').click();await page.waitForTimeout(120);
   const result=await page.evaluate(async()=>{
    const p=window.fishingLakePreview,g=p.garden,a=g.life.avatars.get('character'),geo=p.geometry();
    const {walkable}=await import('/src/simulation.ts'),{SCARLET2,SCARLET2_DIRECTIONS}=await import('/src/scarlet2.ts'),{scarletDirection}=await import('/src/scarletDirections.ts');
    const {source,flipX}=SCARLET2_DIRECTIONS[scarletDirection(a.yaw)];
    const start=geo.marks.find(m=>m.color==='#e3d9bf'),binding=geo.binding.at(-1),canvas=g.canvas;
    const size=Math.round(g.unit*SCARLET2.worldSize),screen=g.screen(a),x=Math.round(screen.x-size/2),y=Math.round(screen.y-size*SCARLET2.originY);
    const im=g.fishingArt.get(source),c=document.createElement('canvas');c.width=c.height=128;const ctx=c.getContext('2d');ctx.drawImage(im,0,0);const data=ctx.getImageData(0,0,128,128).data;
    let left=128,right=0,top=128,bottom=0;for(let sy=0;sy<128;sy++)for(let sx=0;sx<128;sx++)if(data[(sy*128+sx)*4+3]){const dx=flipX?127-sx:sx;left=Math.min(left,dx);right=Math.max(right,dx);top=Math.min(top,sy);bottom=Math.max(bottom,sy);}
    const bounds={left:x+left/128*size,right:x+(right+1)/128*size,top:y+top/128*size,bottom:y+(bottom+1)/128*size};
    const float=g.screen(geo.float),events=g.qa.slice(-20),sprite=events.findIndex(s=>s.startsWith('sprite:')),tie=events.lastIndexOf('binding');
    const lakeImage=new Image;lakeImage.src='/sprites/garden/pond-v2/pond.png';await lakeImage.decode();const lc=document.createElement('canvas');lc.width=256;lc.height=160;const lctx=lc.getContext('2d');lctx.drawImage(lakeImage,0,0);
    const f=(await import('/src/layout.ts')).footprint(p.lake),scale=(f.w+f.d)/240,dx=geo.float.x-f.x,dz=geo.float.z-f.z;
    const waterPixel=Array.from(lctx.getImageData(Math.round(128+(dx-dz)/scale),Math.round(90+(dx+dz)/2/scale),1,1).data);
    return {direction:p.direction,close:p.close,editing:g.editor.active,dryGround:walkable(a,g.life.world),source:im.src,correctArt:g.qa.some(s=>s.includes('fishing-'+source+'.png')),bindingOverSprite:sprite>=0&&tie>sprite,lineJoined:start.x===binding.x&&start.y===binding.y,
     bounds,canvas:{width:canvas.width,height:canvas.height},float,floatOnWater:waterPixel[3]>0&&waterPixel[1]>waterPixel[0]+12&&waterPixel[2]>waterPixel[0]+12,
     overflow:document.documentElement.scrollWidth>innerWidth,detailOverflow:document.getElementById('detail').width>document.getElementById('detail').parentElement.clientWidth};
   });
   assert.equal(result.direction,dir);assert.equal(result.close,close);assert(!result.editing&&result.dryGround&&result.correctArt&&result.bindingOverSprite&&result.lineJoined&&result.floatOnWater);
   assert(!result.overflow&&!result.detailOverflow,JSON.stringify(result));
   assert(result.bounds.left>=0&&result.bounds.right<=result.canvas.width&&result.bounds.top>=0&&result.bounds.bottom<=result.canvas.height,JSON.stringify({viewport,dir,close,...result}));
   assert(result.float.x>=0&&result.float.x<result.canvas.width&&result.float.y>=0&&result.float.y<result.canvas.height);
   if(dir==='ne'||(viewport==='desktop'&&dir==='se'))await page.screenshot({path:out+`${viewport}-${dir}-${close?'close':'wide'}.png`,fullPage:true});
   report.push({viewport,...result});
  }
  assert.equal(await page.evaluate(()=>JSON.stringify({...localStorage})),storage);assert.deepEqual(errors,[]);await page.close();
 }
 await writeFile(out+'verification.json',JSON.stringify(report,null,2));console.log(JSON.stringify({cases:report.length,dryGround:true,lineJoined:true,tiesForeground:true,floatOnActualWater:true,noClipping:true,savedGardenUntouched:true}));
}finally{await browser.close();}
