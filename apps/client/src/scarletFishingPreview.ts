import { PixelGarden } from './pixelGarden';
import { SCARLET_FISHING_V2, fishingFloat, fishingMarks, fishingBindingMarks } from './scarletFishing';
import { SCARLET2, SCARLET2_DIRECTIONS } from './scarlet2';
import { footprint, GARDEN, type Point, type PlacedItem } from './layout';
import { project } from './isometric';
import { scarletDirection } from './scarletDirections';

// A local art-review scene. It never imports persistence or opens the player's saved garden.
const host=document.getElementById('lake-view')!,status=document.getElementById('status')!;
const lake:PlacedItem={id:'fishing-review-lake',kind:'pond',x:.5,z:-2,turn:0};
let direction='ne',close=false,ready=false,cameraTarget:Point={x:-.4,z:-.4};
const garden=new PixelGarden(host,{select:()=>{},zoom:()=>{},notice:()=>{},pet:()=>{},error:()=>{status.textContent='그림을 불러오지 못했어요. 새로고침해 주세요.';}},SCARLET_FISHING_V2);
const layoutError=garden.restoreLayout({items:[lake],stored:[]});if(layoutError)throw new Error(layoutError);
garden.life.dayCycle=false;
garden.life.update=dt=>{garden.life.time+=dt;};
for(const a of garden.life.avatars.values())Object.assign(a,{x:-11,z:-11,phase:'idle',until:1e9,seatId:null});
const a=garden.life.avatars.get('character')!;
function pose(){
  const f=footprint(lake),spots:Record<string,Point>={se:{x:f.x-f.w/2-1.5,z:f.z},sw:{x:f.x,z:f.z-f.d/2-1.5},ne:{x:f.x,z:f.z+f.d/2+1.5},nw:{x:f.x+f.w/2+1.5,z:f.z}};
  const p=spots[direction];
  Object.assign(a,{...p,phase:'watching',watchKind:'pond',lookAt:{x:f.x,z:f.z},watchSpot:p,yaw:Math.atan2(f.x-p.x,f.z-p.z),since:garden.life.time,until:1e9});
  garden.zoom=close?5.5:3.5;
  // Landscape scenes use the game zoom; narrow screens fit the same shoreline in their width.
  if(host.clientWidth<650)garden.zoom*=.70;
  cameraTarget=close?{x:a.x*.6+f.x*.4-.9,z:a.z*.6+f.z*.4-.9}:{x:f.x-.4,z:f.z-.4};garden.centerOn(cameraTarget);
  document.querySelectorAll<HTMLButtonElement>('[data-dir]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.dir===direction)));
  document.getElementById('wide')!.setAttribute('aria-pressed',String(!close));document.getElementById('close')!.setAttribute('aria-pressed',String(close));
  if(ready)status.textContent='칼집 2배 길이 · 칼집 끝에 묶은 줄 → 물 위 찌';
}
document.querySelectorAll<HTMLButtonElement>('[data-dir]').forEach(b=>b.onclick=()=>{direction=b.dataset.dir!;pose();});
document.getElementById('wide')!.onclick=()=>{close=false;pose();};document.getElementById('close')!.onclick=()=>{close=true;pose();};
new ResizeObserver(pose).observe(host);pose();

const detail=document.getElementById('detail') as HTMLCanvasElement;
function frame(){
  const canvas=host.querySelector('canvas');
  if(garden.scarletModel==='ready'&&canvas){
    if(!ready){ready=true;pose();}
    const unit=Math.min(canvas.width/(2*GARDEN+3),canvas.height/(GARDEN*1.5))*garden.zoom;
    const c=project(cameraTarget,unit),p=project(a,unit),sx=Math.round(p.x+canvas.width/2-c.x),sy=Math.round(p.y+canvas.height*.56-c.y);
    const size=Math.round(unit*SCARLET2.worldSize),x=Math.round(sx-size/2),y=Math.round(sy-size*SCARLET2.originY);
    const {flipX}=SCARLET2_DIRECTIONS[scarletDirection(a.yaw)],w=Math.ceil(size*84/128),h=Math.ceil(size*38/128);
    const factor=Math.max(2,Math.min(6,Math.floor((detail.parentElement!.clientWidth-12)/w)));
    detail.width=w*factor;detail.height=h*factor;const ctx=detail.getContext('2d')!;ctx.imageSmoothingEnabled=false;
    ctx.drawImage(canvas,Math.round(x+(flipX?2:42)*size/128),Math.round(y+66*size/128),w,h,0,0,detail.width,detail.height);
  }
  requestAnimationFrame(frame);
}
frame();
Object.assign(window,{fishingLakePreview:{garden,get ready(){return ready;},get direction(){return direction;},get close(){return close;},lake,
  geometry(){const unit=18,screen=(p:Point)=>project(p,unit);return {actor:{x:a.x,z:a.z},float:fishingFloat(a,lake),marks:fishingMarks(a,lake,screen,unit,garden.life.time,true,SCARLET_FISHING_V2),binding:fishingBindingMarks(a,screen,unit,SCARLET_FISHING_V2)};}}});
window.addEventListener('pagehide',()=>garden.dispose(),{once:true});
