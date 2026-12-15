import { test, expect } from '@playwright/test';
import { SAVE_KEY, encodeSave, gardenSave } from '../../apps/client/src/persistence';

for(const renderer of ['phaser','canvas'])test(`${renderer}: Hong walks to the lake, fishes with her sheath and stops on request`,async({page})=>{
 test.slow();
 const errors:string[]=[],fishingArt=new Set<string>();page.on('pageerror',e=>errors.push(e.message));
 page.on('response',r=>{
  if(r.status()>=400&&r.url().includes('127.0.0.1'))errors.push(`${r.status()} ${r.url()}`);
  if(r.ok()&&r.url().includes('/sprites/scarlet2/fishing-v2/'))fishingArt.add(new URL(r.url()).pathname);
 });
 await page.addInitScript(({key,save})=>{localStorage.setItem(key,save);Math.random=()=>.99;},{key:SAVE_KEY,save:encodeSave(gardenSave({items:[{id:'lake',kind:'pond',x:.5,z:-2,turn:0}],stored:[]}))});
 await page.goto(renderer==='canvas'?'/?renderer=canvas':'/');
 await expect(page.locator('#loading')).toBeHidden();
 await page.locator('#friend-character').click();
 await page.locator('#request-fishing').click();
 await expect(page.locator('#status-character')).toHaveText('낚시하는 중',{timeout:90_000});
 await expect(page.locator('#selection-details')).toContainText('낚시하는 중');
 expect([...fishingArt].sort()).toEqual(['/sprites/scarlet2/fishing-v2/fishing-ne.png','/sprites/scarlet2/fishing-v2/fishing-se.png']);
 await page.locator('#resume').click();
 await expect(page.locator('#status-character')).toHaveText('잠깐 쉬는 중');
 await page.locator('#friend-peach').click();await expect(page.locator('#request-fishing')).toBeHidden();
 expect(errors).toEqual([]);
});
