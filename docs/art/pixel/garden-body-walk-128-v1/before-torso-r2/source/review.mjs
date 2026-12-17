// Run from the repo root. Optional argument is the review URL or "file".
import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';
import { writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const url = process.argv[2]==='file' ? pathToFileURL(resolve('apps/client/public/body-walk-128-v1/index.html')).href :
  (process.argv[2] || 'http://127.0.0.1:5173/body-walk-128-v1/index.html');
const browser = await chromium.launch({headless:true});
const results=[];
try {
  for(const [width,height] of [[1440,940],[330,800],[768,1024]]) {
    const page=await browser.newPage({viewport:{width,height}});
    const errors=[];
    page.on('pageerror',e=>errors.push(String(e)));
    page.on('response',r=>{if (r.status()>=400) errors.push(String(r.status())+' '+r.url())});
    await page.goto(url);
    await page.waitForSelector('#frames button',{timeout:6000});
    const answer=await page.evaluate(async()=>{
      const el=id=>document.getElementById(id);
      const check=(success,label)=>{if(!success) throw new Error(label);};
      const press=s=>document.querySelector(s).click();
      const playing=()=>el('playText').textContent==='일시정지';
      check(playing(),'autoplay');
      const seen=new Set();
      await new Promise(resolve=>{
        let start;
        function sample(t){
          start??=t;
          seen.add(el('position').textContent);
          if(t-start>=880) resolve();else requestAnimationFrame(sample);
        }
        requestAnimationFrame(sample);
      });
      check(seen.size===4,'all frames during playback');
      let count=0;
      const dt=window.walk128;
      const sample=document.createElement('canvas');
      const num = s=>parseInt(s,10);
      const originalFile=location.protocol==='file:';
      function pixels(canvas,img,index){
        const size=canvas.width;
        sample.width=sample.height=size;
        const ctx=sample.getContext('2d');
        ctx.drawImage(img,index*size,0,size,size,0,0,size,size);
        if(!originalFile){
          const p=canvas.getContext('2d').getImageData(0,0,size,size).data;
          const q=ctx.getImageData(0,0,size,size).data;
          check(p.every((v,i)=>v===q[i]),canvas.id+' mismatched sheet at '+index);
        }
      }
      function visible(canvas,scale){
        const r=canvas.getBoundingClientRect(), box=canvas.parentNode.getBoundingClientRect();
        check(r.width===canvas.width*scale && r.height===canvas.height*scale,'scale');
        if(originalFile) return;
        const w=canvas.width;
        const data=canvas.getContext('2d').getImageData(0,0,w,w).data;
        let left=w,top=w,right=0,bottom=0;
        for(let y=0;y<w;y++)for(let x=0;x<w;x++)if(data[(w*y+x)*4+3]){
          left=Math.min(left,x);right=Math.max(right,x+1);top=Math.min(top,y);bottom=Math.max(bottom,y+1);
        }
        check(r.left+scale*left>=box.left-.5 && r.left+scale*right<=box.right+.5 &&
            r.top+scale*top>=box.top-.5 && r.top+scale*bottom<=box.bottom+.5,'clipped '+canvas.id+' '+innerWidth+' '+el('tag').textContent);
      }
      for(const d of ['se','sw','ne','nw']){
        press('[data-dir="'+d+'"]');
        const imgs={};
        await Promise.all(['base','test','uncovered','original'].map(async k=>{
          const img=new Image(); img.src=k+'-'+d+'.png'; await img.decode();imgs[k]=img;
        }));
        for(const s of [1,2]){
          press('[data-scale="'+s+'"]');
          for(const variant of ['base','test','uncovered']){
            press('[data-mode="'+(variant==='base'?'base':'test')+'"]');
            if(variant!=='base'&&el('uncover').checked!==(variant==='uncovered')) el('uncover').click();
            for(let i=0;i<4;i++){
              el('frames').children[i].click();
              check(!playing(),'pause on select');
              check(el('tag').textContent===d.toUpperCase()+' · 0'+(i+1),'tag');
              const f=dt.frames[d[0]+'e'][i];
              const mirror=d[1]==='w';
              check(el('support').textContent===f.support+' ('+(mirror?127-f.contact[0]:f.contact[0])+', '+f.contact[1]+')','contact');
              check(el('parts').rows.length===4 && el('reason').textContent.length>10,'notes');
              check(document.documentElement.scrollWidth<=innerWidth,'horizontal overflow');
              visible(el('old'),s);visible(el('new'),s);visible(el('frames').children[i].querySelector('canvas'),1);
              pixels(el('old'),imgs.original,i);pixels(el('new'),imgs[variant],i);
              count++;
            }
          }
        }
      }
      el('next').click();check(num(el('position').textContent)===1,'next');
      el('prev').click();check(num(el('position').textContent)===4,'previous');
      el('play').click();check(playing(),'resume');
      return {count,autoplay:seen.size,pixelComparison:!originalFile};
    });
    assert.deepEqual(errors,[]);
    results.push({width,height,...answer});
    await page.close();
  }
  console.log(JSON.stringify(results));
  if(!url.startsWith('file:')) writeFileSync(new URL('../browser-checks.json',import.meta.url),JSON.stringify(results,null,2)+'\n');
} finally {await browser.close()}
