import {chromium} from '@playwright/test';
import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';
const out='C:/nikke-playground/docs/design/snow-white-walk-160-v1/';
const browser=await chromium.launch({headless:true}),report=[];
try{
 for(const [name,width,height] of [['desktop',1440,1100],['mobile',390,844],['narrow',330,844]]){
  const page=await browser.newPage({viewport:{width,height}}),errors=[],images=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)errors.push(r.url());if(r.url().endsWith('.png'))images.push(r.url());});
  await page.goto('http://127.0.0.1:4185/snow-white-walk-160-v1/index.html');await page.waitForFunction(()=>window.walkReview?.ready);
  for(const n of [0,1,2,3]){
   await page.locator(`[data-frame="${n}"]`).click();
   assert.equal(await page.evaluate(()=>window.walkReview.frame),n);assert.equal(await page.evaluate(()=>window.walkReview.playing),false);
   const state=await page.evaluate(()=>{
    const c=document.querySelector('#character'),a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
    let left=c.width,right=0,top=c.height,bottom=0;for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++)if(a[(y*c.width+x)*4+3]){left=Math.min(left,x);right=Math.max(right,x+1);top=Math.min(top,y);bottom=Math.max(bottom,y+1);}
    return {bounds:{left,right,top,bottom},canvas:[c.width,c.height],overflow:document.documentElement.scrollWidth>innerWidth,status:document.querySelector('#status').textContent};
   });
   assert(!state.overflow);assert(state.bounds.left>0&&state.bounds.right<state.canvas[0]&&state.bounds.top>0&&state.bounds.bottom<state.canvas[1]);
   report.push({name,frame:n+1,...state});
   if(name==='desktop'&&(n===0||n===2))await page.screenshot({path:out+`desktop-frame-${n+1}.png`,fullPage:true});
  }
  await page.locator('#ownership').check();
  const colors=await page.locator('#character').evaluate(c=>{const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let right=0,left=0;for(let i=0;i<a.length;i+=4){if(a[i]===230&&a[i+1]===92&&a[i+2]===116)right++;if(a[i]===66&&a[i+1]===159&&a[i+2]===199)left++;}return {right,left};});
  assert(colors.right>0&&colors.left>0);await page.locator('#slow').click();assert((await page.locator('#status').textContent()).includes('3 FPS'));
  await page.locator('#play').click();await page.waitForFunction(()=>window.walkReview.frame!==3);await page.locator('#play').click();
  await page.locator('#checker').check();assert(!await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth));
  if(name!=='desktop')await page.screenshot({path:out+name+'.png',fullPage:true});
  for(const file of ['frame-sheet-se.png','snow-white-walk-se-160-v1.pxo','walk-se-3x.gif','snow-white-walk-160-v1.zip','README.md','prompt.txt'])assert((await page.request.get('http://127.0.0.1:4185/snow-white-walk-160-v1/'+file)).ok());
  assert(!images.some(u=>u.includes('rejected')));assert.deepEqual(errors,[]);await page.close();
 }
 await writeFile(out+'verification.json',JSON.stringify(report,null,2));console.log(JSON.stringify({cases:report.length,frameSelection:true,playback:true,anatomyColors:true,noClipping:true,noOverflow:true,downloads:true}));
}finally{await browser.close();}
