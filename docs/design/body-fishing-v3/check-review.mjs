import {chromium} from '@playwright/test';
import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';
const out='C:/nikke-playground/docs/design/body-fishing-v3/';
const browser=await chromium.launch({headless:true}),report=[];
try{for(const [name,width,height] of [['desktop',1440,1050],['mobile',390,844],['narrow',330,750]]){
 const page=await browser.newPage({viewport:{width,height}}),errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
 await page.goto('http://127.0.0.1:4185/body-fishing-v3/index.html?dir=ne');await page.waitForFunction(()=>window.review?.ready);assert.equal(await page.evaluate(()=>window.review.dir),'ne');
 for(const d of ['se','sw','ne','nw']){
  await page.locator(`[data-dir="${d}"]`).click();
  for(let zoom=0;zoom<2;zoom++){
   const data=await page.evaluate(async d=>{
    const im=document.getElementById('pose'),c=document.getElementById('hands'),ref=new Image();ref.src=`pose-${d}.png`;await ref.decode();
    const expected=document.createElement('canvas');expected.width=c.width;expected.height=c.height;const ctx=expected.getContext('2d');ctx.imageSmoothingEnabled=false;ctx.drawImage(ref,d.endsWith('w')?40:48,68,40,24,0,0,c.width,c.height);
    const a=ctx.getImageData(0,0,c.width,c.height).data,b=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
    return {dir:window.review.dir,handPixelsExact:a.every((v,i)=>v===b[i]),integerScale:im.width/128,clipped:im.width>im.parentElement.clientWidth,overflow:document.documentElement.scrollWidth>innerWidth,loaded:im.complete&&im.naturalWidth===128};
   },d);assert.equal(data.dir,d);assert(data.handPixelsExact&&data.loaded);assert(Number.isInteger(data.integerScale));assert(!data.clipped&&!data.overflow,JSON.stringify({viewport:name,zoom,...data}));report.push({viewport:name,...data});
   if(zoom===0&&name==='desktop'&&(d==='se'||d==='ne'))await page.screenshot({path:out+`${name}-${d}.png`,fullPage:true});
   await page.locator('#scale').click();
  }
 }
 await page.locator('#dark').click();assert(await page.locator('body.dark').count());
 if(name==='mobile')await page.screenshot({path:out+'mobile.png',fullPage:true});
 assert.equal((await page.request.get('http://127.0.0.1:4185/body-fishing-v3/body-fishing-v3.zip')).status(),200);assert.deepEqual(errors,[]);await page.close();
}await writeFile(out+'browser-check.json',JSON.stringify(report,null,2));console.log(JSON.stringify({cases:report.length,nativeAndIntegerScale:true,handsExact:true,noClipping:true,download:true}));}finally{await browser.close()}
