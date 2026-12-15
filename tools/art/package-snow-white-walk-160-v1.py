"""Read-only pixel QA and packaging of native Pixelorama exports; no raster painting."""
from pathlib import Path
import json,hashlib,shutil,zipfile
from PIL import Image
import numpy as np
from scipy.ndimage import label,binary_dilation
ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'docs/art/pixel/snow-white-walk-160-v1'
PUBLIC=ROOT/'apps/client/public/snow-white-walk-160-v1'
PUBLIC.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:np.array(Image.open(p).convert('RGBA'))
def normalize(a):
 a=a.copy();a[a[:,:,3]==0]=0;return a
protected=json.loads((ART/'preserved-sources.json').read_text(encoding='utf-8'))
for p,h in protected.items():assert sha(ROOT/p)==h,p
palette_path=ROOT/'docs/art/pixel/snow-white-idle-v1/palette.json'
palette={tuple(bytes.fromhex(c[1:]))+(255,) for c in json.loads(palette_path.read_text())}
gif=Image.open(ART/'walk-se.gif');big=Image.open(ART/'walk-se-3x.gif')
assert gif.n_frames==big.n_frames==4
report=[];layers=['left-arm','left-leg','right-leg','core','right-arm']
cores=[];parts=[]
for n in range(1,5):
 p=ART/f'frame-se-{n}.png';im=Image.open(p).convert('RGBA');a=np.array(im)
 assert im.size==(160,160) and set(np.unique(a[:,:,3]))=={0,255}
 assert {tuple(c) for c in a[a[:,:,3]>0]}<=palette
 assert np.array_equal(a,load(ART/f'editor-se_{n-1:04}.png'))
 _,connected=label(a[:,:,3]>0,np.ones((3,3)));assert connected==1
 core=load(ART/f'core-se-{n}.png');cores.append(core)
 composite=Image.new('RGBA',(160,160));limbs={}
 for name in layers:
  part=Image.open(ART/f'{name}-se-{n}.png').convert('RGBA');composite.alpha_composite(part)
  if name!='core':
   mask=np.array(part)[:,:,3]>0;_,count=label(mask,np.ones((3,3)));assert count==1,(n,name,count)
   assert (mask&binary_dilation(core[:,:,3]>0,np.ones((3,3)))).any(),(n,name,'detached')
   limbs[name]=mask
 assert np.array_equal(a,np.array(composite))
 assert not (limbs['right-leg']&limbs['left-leg']).any()
 bandage=load(ART/f'bandage-mask-se-{n}.png')[:,:,3]>0
 assert not (bandage&~limbs['right-leg']).any() and not (bandage&limbs['left-leg']).any()
 visible=bandage&(core[:,:,3]==0)&~limbs['right-arm'];assert visible.any()
 gif.seek(n-1);big.seek(n-1)
 assert np.array_equal(normalize(a),normalize(np.array(gif.convert('RGBA'))))
 assert np.array_equal(normalize(a).repeat(3,0).repeat(3,1),normalize(np.array(big.convert('RGBA'))))
 base=load(ART/f'base-se-{n}.png');guide=load(ART/f'guide-se-{n}.png');assert np.array_equal(base[:,:,3],guide[:,:,3])
 report.append({'frame':n,'bounds':list(im.getbbox()),'sha256':sha(p),'connected':True,'limbsAttachedAndConnected':True,'bandageOnlyRightLeg':True,'visibleBandagePixels':int(visible.sum()),'nativeExportExact':True,'gifExact':True})
for i,c in enumerate(cores):
 if i%2==0:assert np.array_equal(c,cores[0])
 else:
  assert np.array_equal(c[:-1],cores[0][1:]) and not c[-1].any()
assert all(not np.array_equal(load(ART/f'frame-se-{i}.png'),load(ART/f'frame-se-{j}.png')) for i in range(1,5) for j in range(i+1,5))
shutil.copyfile(ROOT/'docs/art/pixel/snow-white-idle-160-v1/idle-se.png',ART/'idle-se.png')
shutil.copyfile(palette_path,ART/'palette.json')
manifest={'character':'Snow White','frameSize':160,'frames':4,'fps':6,'directions':['se'],'layers':layers,'status':'user-review-pending','runtimeConnected':False,
 'method':'Native dressing of approved SE V20 arm and leg silhouettes, one connected standing core from head through pelvis. Standing glove/boot colors transferred only within labeled base alpha.',
 'generationAttempt':'source-rejected-repeat.png rejected: repeated contact leg poses. No generated walking pixels used in final frames.',
 'anatomy':{'right':'pink; bandage thigh','left':'blue; bare thigh','screenIsNotAnatomy':True,'frame1':'left contact, right back','frame2':'left support, right passing','frame3':'right contact, left back','frame4':'right support, left raised; pixels below base row79 belong to supporting right leg'},
 'coreBob':[0,-1,0,-1],'coreRotation':'fixed; shoulder/hip rotation limited in this first candidate','preservedFiles':len(protected),'checks':report}
(ART/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
files=[p for p in ART.iterdir() if p.is_file() and p.suffix in ['.png','.gif','.pxo','.json','.txt','.md'] and p.name!='idle-lower-inspect.png']
for p in files:shutil.copyfile(p,PUBLIC/p.name)
with zipfile.ZipFile(PUBLIC/'snow-white-walk-160-v1.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in files:z.write(p,p.name)
 for n in ['prepare-snow-white-walk-160-v1.gd','build-snow-white-walk-160-v1.gd','package-snow-white-walk-160-v1.py']:z.write(ROOT/'tools/art'/n,n)
print(json.dumps({'size':160,'frames':4,'layers':5,'preserved':len(protected),'checks':report},ensure_ascii=False))
