import {chromium} from '@playwright/test';
import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';
const out='C:/nikke-playground/docs/design/snow-white-idle-256-v1/';
const browser=await chromium.launch({headless:true}),report=[];
try{
 for(const [name,width,height] of [['desktop',1440,1100],['mobile',330,844]]){
  const page=await browser.newPage({viewport:{width,height}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)errors.push(r.url());});
  await page.goto('http://127.0.0.1:4185/snow-white-idle-256-v1/index.html');await page.waitForFunction(()=>window.reviewReady);
  for(const zoom of [1,2,3]){
   await page.locator(`[data-scale="${zoom}"]`).click();
   const state=await page.locator('#sprite').evaluate(im=>({native:[im.naturalWidth,im.naturalHeight],display:[im.width,im.height],pixelated:getComputedStyle(im).imageRendering,overflow:document.documentElement.scrollWidth>innerWidth}));
   assert.deepEqual(state.native,[256,256]);assert.deepEqual(state.display,[256*zoom,256*zoom]);assert.equal(state.pixelated,'pixelated');assert(!state.overflow);
   report.push({name,zoom,...state});
  }
  await page.locator('[data-scale="1"]').click();await page.locator('#checker').check();assert(await page.locator('.viewport').evaluate(e=>e.classList.contains('checker')));
  if(name==='desktop')await page.locator('[data-scale="2"]').click();
  await page.screenshot({path:out+name+'.png',fullPage:true});
  for(const file of ['idle-se.png','snow-white-idle-se-256-v1.pxo','snow-white-idle-256-v1.zip','prompt.txt'])assert((await page.request.get('http://127.0.0.1:4185/snow-white-idle-256-v1/'+file)).ok());
  assert.deepEqual(errors,[]);await page.close();
 }
 await writeFile(out+'verification.json',JSON.stringify(report,null,2));console.log(JSON.stringify({cases:report.length,nativeSize:256,integerZoom:true,noOuterOverflow:true,downloads:true}));
}finally{await browser.close();}
