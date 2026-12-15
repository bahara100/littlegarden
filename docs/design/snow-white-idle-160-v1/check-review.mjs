import {chromium} from '@playwright/test';
import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';
const out='C:/nikke-playground/docs/design/snow-white-idle-160-v1/';
const browser=await chromium.launch({headless:true}),report=[];
try{
 for(const [name,width,height] of [['desktop',1440,1100],['mobile',390,844],['narrow',330,844]]){
  const page=await browser.newPage({viewport:{width,height}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)errors.push(r.url());});
  await page.goto('http://127.0.0.1:4185/snow-white-idle-160-v1/index.html');
  await page.waitForFunction(()=>window.comparisonReady);
  for(const mode of ['same-size','same-pixel']){
   await page.locator('#'+mode).click();
   const state=await page.evaluate(()=>{
    const bounds={};for(const id of ['old','new']){
     const c=document.getElementById(id),a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
     let left=c.width,top=c.height,right=0,bottom=0;
     for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++)if(a[(y*c.width+x)*4+3]){left=Math.min(left,x);top=Math.min(top,y);right=Math.max(right,x+1);bottom=Math.max(bottom,y+1);}
     bounds[id]={left,top,right,bottom,width:c.width,height:c.height};
    }
    return {bounds,overflow:document.documentElement.scrollWidth>innerWidth,note:document.querySelector('#scale-note').textContent};
   });
   assert(!state.overflow);
   for(const b of Object.values(state.bounds)){assert(b.left>0&&b.right<b.width&&b.top>0&&b.bottom<b.height);}
   if(mode==='same-size'){assert.equal(state.bounds.old.bottom-state.bounds.old.top,510);assert.equal(state.bounds.new.bottom-state.bounds.new.top,512);}
   report.push({name,mode,...state});
   if(name==='desktop'&&mode==='same-size')await page.locator('.cards').screenshot({path:out+'comparison.png'});
  }
  await page.locator('#checker').check();assert.equal(await page.locator('.stage.checker').count(),3);
  await page.locator('summary').click();await page.locator('#control').scrollIntoViewIfNeeded();
  for(const path of ['idle-se.png','snow-white-idle-se-160-v1.pxo','snow-white-idle-160-v1.zip','prompt.txt'])assert((await page.request.get('http://127.0.0.1:4185/snow-white-idle-160-v1/'+path)).ok());
  assert.deepEqual(errors,[]);await page.screenshot({path:out+name+'.png',fullPage:true});await page.close();
 }
 await writeFile(out+'verification.json',JSON.stringify(report,null,2));console.log(JSON.stringify({cases:report.length,noClipping:true,noOverflow:true,integerPixelScale:true,downloads:true}));
}finally{await browser.close();}
