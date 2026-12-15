import {chromium} from '@playwright/test';
import assert from 'node:assert/strict';
import {writeFile} from 'node:fs/promises';
const browser=await chromium.launch({headless:true}),result=[];
try{for(const renderer of ['phaser','canvas']){
 const page=await browser.newPage();
 await page.goto('http://127.0.0.1:4185/?renderer='+renderer);
 await page.waitForFunction(()=>window.garden?.scarletModel==='ready');
 const match=await page.evaluate(async renderer=>{
  const g=window.garden,source=renderer==='phaser'?g.game.scene.scenes[0].textures.get('snow-walk-ne').getSourceImage():g.snowArt.get('ne').walk;
  const ref=new Image();ref.src='/snow-white-walk-v1/frame-ne-4-bandage-r11.png';await ref.decode();
  const a=document.createElement('canvas'),b=document.createElement('canvas');a.width=b.width=128;a.height=b.height=128;
  a.getContext('2d').drawImage(source,384,0,128,128,0,0,128,128);b.getContext('2d').drawImage(ref,0,0);
  const aa=a.getContext('2d').getImageData(0,0,128,128).data,bb=b.getContext('2d').getImageData(0,0,128,128).data;return aa.every((v,i)=>v===bb[i]);
 },renderer);assert(match);result.push({renderer,actualRuntimeFrame4Exact:true});await page.close();
}await writeFile('docs/design/snow-white-rear-bandage-r11/runtime-check.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result));}finally{await browser.close()}




