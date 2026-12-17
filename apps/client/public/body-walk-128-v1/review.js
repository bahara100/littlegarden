'use strict';
const $ = id => document.getElementById(id);
const query = new URLSearchParams(location.search);
const directions = ['se','sw','ne','nw'];
let dir = directions.includes(query.get('dir')) ? query.get('dir') : 'se';
let mode = query.get('mode') === 'base' ? 'base' : 'test';
let scale = query.get('scale') === '1' ? 1 : 2;
let step = Number(query.get('frame')) - 1;
let playing = ![0,1,2,3].includes(step);
if (playing) step = 0;
const sprites = {};
const frames = [];
const fields = [];
const flip = () => dir.endsWith('w');
const sideSwap = s => flip() ? s.replace(/왼쪽|오른쪽/g, word => word === '왼쪽' ? '오른쪽' : '왼쪽') : s;
const point = ([x,y]) => '(' + (flip() ? 127-x : x) + ', ' + y + ')';
const text = (id,s) => { if ($(id).textContent !== s) $(id).textContent = s; };
function paint(canvas,sheet,index){
  const w = canvas.width, ctx = canvas.getContext('2d');
  ctx.imageSmoothingEnabled=false;
  ctx.clearRect(0,0,w,w);
  ctx.drawImage(sprites[sheet+'-'+dir],index*w,0,w,w,0,0,w,w);
}
function variant(){
  return mode === 'test' && $('uncover').checked ? 'uncovered' : mode;
}
function showFrame(){
  const f = walk128.frames[dir[0]+'e'][step];
  const c = walk128.coverage[dir][step];
  paint($('old'),'original',step);
  paint($('new'),variant(),step);
  frames.forEach((b,i) => b.setAttribute('aria-pressed',String(i===step)));
  text('position',(step+1)+' / 4');
  text('tag',dir.toUpperCase()+' · 0'+(step+1));
  text('phase',f.phase);
  text('support',f.support+' '+point(f.contact));
  text('lowest','y '+f.lowest);
  text('pelvis',point(f.pelvis));
  text('neck',point(f.neck)+' · '+f.bob+'px');
  Object.entries(f.parts).forEach(([name,part],i)=>{
    const cells = fields[i];
    cells[1].textContent = sideSwap(part.screen);
    cells[2].textContent = part.depth;
    cells[3].textContent = point(part.tip);
    cells[3].title = '시작점 '+point(part.root)+(part.knee ? ' · 무릎 '+point(part.knee) : '');
  });
  text('order',f.order.join(' → '));
  // Only mirror explicit screen directions. Names of anatomical limbs remain unchanged.
  const reason = f.reason.replace(/화면 (왼쪽|오른쪽)/g, s=>sideSwap(s));
  text('reason',reason);
  const hidden = c.leftCoveredByHair === c.leftArmColor;
  $('cover').classList.toggle('warn',hidden);
  text('cover',hidden ? '긴 머리가 왼팔의 빨간색 '+c.leftArmColor+'픽셀을 모두 가립니다. 시험 옷에서 긴 머리를 숨기면 팔이 보입니다.'
    : '긴 머리가 왼팔의 빨간색 '+c.leftArmColor+'픽셀 중 '+c.leftCoveredByHair+'픽셀을 가립니다. 오른팔의 파란색은 모두 보입니다.');
}
function syncControls(){
  for (const [key,value] of Object.entries({dir,mode,scale})) {
    for (const btn of document.querySelectorAll('[data-'+key+']')) {
      btn.setAttribute('aria-pressed', String(btn.dataset[key]===String(value)));
    }
  }
  $('uncover').disabled = mode === 'base';
  $('stage').style.setProperty('--s',scale);
  $('newLabel').innerHTML = (mode==='base' ? '맨몸' : '시험 옷')+' <b>128px</b>';
  for (const canvas of [$('old'),$('new')]){
    canvas.style.width = canvas.width*scale+'px';
    canvas.style.height = canvas.height*scale+'px';
  }
  // One shared baseline. The original 96px frame 1 bottoms are 88 (SE) and 90 (NE).
  $('old').style.marginTop = scale*(dir[0]==='s' ? 10 : 8)+'px';
  frames.forEach((btn,i)=>{
    const canvas = btn.querySelector('canvas');
    canvas.style.marginLeft = ((dir[0]==='s' ? 6 : 3)*(flip() ? -1 : 1))+'px';
    paint(canvas,variant(),i);
  });
  text('symbol',playing ? 'Ⅱ' : '▶');
  text('playText',playing ? '일시정지' : '재생');
  $('play').setAttribute('aria-label',playing ? '일시정지' : '재생');
  showFrame();
}
let started, first, handle;
function tick(now){
  if (!playing) return;
  const next = (first+Math.floor(Math.max(0,now-started)*6/1000))%4;
  if (step!==next) {step=next; showFrame();}
  handle=requestAnimationFrame(tick);
}
function playback(on,at=step){
  cancelAnimationFrame(handle);
  playing=on;
  step=(at+4)%4;
  syncControls();
  if (playing) {
    first=step;
    started=performance.now();
    handle=requestAnimationFrame(tick);
  }
}
function init(){
  for (let i=0;i<4;i++){
    const b=document.createElement('button');
    b.innerHTML='<span>0'+(i+1)+'</span><canvas width="128" height="128" aria-hidden="true"></canvas>';
    b.setAttribute('aria-label',(i+1)+'번 컷');
    b.onclick=()=>playback(false,i);
    $('frames').append(b);
    frames.push(b);
  }
  for (const key of ['왼팔','오른팔','왼다리','오른다리']){
    const row=$('parts').insertRow();
    const cells=Array.from({length:4},()=>row.insertCell());
    cells[0].innerHTML='<i class="'+(key[0]==='왼'?'red':'blue')+'"></i>'+key;
    fields.push(cells);
  }
  document.querySelectorAll('[data-dir]').forEach(b=>b.onclick=()=>{dir=b.dataset.dir;syncControls();});
  document.querySelectorAll('[data-scale]').forEach(b=>b.onclick=()=>{scale=Number(b.dataset.scale);syncControls();});
  document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;syncControls();});
  $('uncover').onchange=syncControls;
  $('prev').onclick=()=>playback(false,step-1);
  $('next').onclick=()=>playback(false,step+1);
  $('play').onclick=()=>playback(!playing);
  document.addEventListener('keydown',e=>{
    if (e.altKey || e.ctrlKey || e.metaKey || e.target.tagName==='INPUT') return;
    if (e.key==='ArrowLeft' || e.key==='ArrowRight') {
      e.preventDefault();
      playback(false,step+(e.key==='ArrowLeft' ? -1 : 1));
    } else if(e.code==='Space' && !e.target.matches('button, a')) {
      e.preventDefault();playback(!playing);
    }
  });
  playback(playing);
}
Promise.all(directions.flatMap(d=>['base','test','original','uncovered'].map(async kind=>{
  const key=kind+'-'+d;
  const sheet=new Image();
  sheet.src=key+'.png';
  await sheet.decode();
  sprites[key]=sheet;
}))).then(init).catch(err=>{
  $('error').hidden=false;
  text('error','걷기 시트를 열지 못했습니다. '+err.message);
});
