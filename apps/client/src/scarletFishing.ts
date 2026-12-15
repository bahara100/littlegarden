import type { Avatar } from './simulation';
import { footprint, type PlacedItem, type Point } from './layout';
import { SCARLET2, SCARLET2_DIRECTIONS } from './scarlet2';
import { scarletDirection } from './scarletDirections';

export type FishingArt = {sources:Record<'se'|'ne',string>;tips:Record<'se'|'ne',{x:number;y:number}>;binding?:boolean};
/** Approved compact fishing pose with the doubled standing scabbard and wrapped line. */
export const SCARLET_FISHING_V2: FishingArt={
  sources:{se:'sprites/scarlet2/fishing-v2/fishing-se.png?v=sheath-2x-r1',ne:'sprites/scarlet2/fishing-v2/fishing-ne.png?v=sheath-2x-r1'},
  tips:{se:{x:114,y:71},ne:{x:119,y:72}},binding:true,
};
export const SCARLET_FISHING=SCARLET_FISHING_V2;
/** The existing dry-shore watching action becomes Scarlet's fishing pose; other friends keep watching. */
export function isScarletFishing(a: Pick<Avatar,'id'|'phase'|'watchKind'|'lookAt'>) {
  return a.id==='character'&&a.phase==='watching'&&a.watchKind==='pond'&&!!a.lookAt;
}
/** Clear-water patches of the actual 256×160 lake sprite, away from the rim and lily pads. */
const FLOAT_WATER={se:{x:112,y:80},sw:{x:144,y:80},ne:{x:112,y:98},nw:{x:144,y:98}} as const;
/** Convert an interior water patch back to ground coordinates at the lake's current size. */
export function fishingFloat(a: Point,pond: PlacedItem): Point {
  const f=footprint(pond),patch=FLOAT_WATER[scarletDirection(Math.atan2(f.x-a.x,f.z-a.z))];
  // Same ground contact and scale as paintPondLayer. Both mirrored patches are clear water.
  const scale=(f.w+f.d)/240,dx=(patch.x-128)*scale,dy=(patch.y-90)*scale;
  return {x:f.x+dy+dx/2,z:f.z+dy-dx/2};
}
export type FishingMark={x:number;y:number;w:number;h:number;color:string;alpha:number};
/** Whole logical pixels, shared by both renderers: a sagging line, red/ivory float and tiny water ripples. */
export function fishingMarks(a: Avatar,pond: PlacedItem,screen:(p:Point)=>{x:number;y:number},unit:number,seconds:number,still=false,art:FishingArt=SCARLET_FISHING): FishingMark[] {
  if(!isScarletFishing(a))return [];
  const {source,flipX}=SCARLET2_DIRECTIONS[scarletDirection(a.yaw)],tip=art.tips[source],p=screen(a),q=Math.max(1,Math.round(unit/18));
  const from={x:p.x+(tip.x/128-.5)*SCARLET2.worldSize*unit*(flipX?-1:1),y:p.y+(tip.y/128-SCARLET2.originY)*SCARLET2.worldSize*unit};
  const end=screen(fishingFloat(a,pond)),phase=still?0:Math.floor((seconds-a.since)*3)%4;
  end.y+=(phase===1?-1:phase===3?1:0)*q;
  const marks:FishingMark[]=[];
  const pixel=(x:number,y:number,color:string,w=q,h=q,alpha=1)=>marks.push({x:Math.round(x),y:Math.round(y),w,h,color,alpha});
  const rx=(5+(phase%2))*q,ry=2*q;
  if(art.binding)pixel(end.x,end.y+q,'#bad7cc',1,3*q,.35);
  for(let i=0;i<16;i++){const t=i*Math.PI/8;pixel(end.x+Math.cos(t)*rx,end.y+Math.sin(t)*ry,'#a9d9db',q,q,.65)}
  const control={x:(from.x+end.x)/2+(flipX?-1:1)*unit*.06,y:(from.y+end.y)/2+unit*.14};
  const steps=Math.ceil(Math.max(Math.abs(end.x-from.x),Math.abs(end.y-from.y))*2);
  for(let i=0;i<=steps;i++){const t=i/(steps||1),v=1-t;pixel(v*v*from.x+2*v*t*control.x+t*t*end.x,v*v*from.y+2*v*t*control.y+t*t*end.y,'#e3d9bf',1,1,.9)}
  pixel(end.x-q,end.y-5*q,'#584650',3*q,6*q);
  pixel(end.x,end.y-5*q,'#ed7868',q,2*q);pixel(end.x,end.y-3*q,'#fff5da',q,3*q);
  return marks;
}

/** Cord turns and a knot, drawn above the sheath so its opaque art cannot hide them. */
export function fishingBindingMarks(a:Avatar,screen:(p:Point)=>{x:number;y:number},unit:number,art:FishingArt=SCARLET_FISHING):FishingMark[]{
  if(!art.binding||!isScarletFishing(a))return [];
  const {source,flipX}=SCARLET2_DIRECTIONS[scarletDirection(a.yaw)],p=screen(a),scale=SCARLET2.worldSize*unit/128;
  const dx=art.tips[source].x-88,dy=art.tips[source].y-80;
  const points=[[80,82],[81,83],[81,84],[82,85],[82,81],[83,82],[83,83],[84,84],[85,81],[86,81],[86,82],[87,80],[88,80]];
  return points.map(([x,y],i)=>({x:Math.round(p.x+(x+dx-64)*scale*(flipX?-1:1)),y:Math.round(p.y+(y+dy-115)*scale),
    w:Math.max(1,Math.round(scale)),h:Math.max(1,Math.round(scale)),color:i<8?'#a98b64':'#e3d9bf',alpha:1}));
}
