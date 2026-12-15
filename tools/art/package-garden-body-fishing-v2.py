from pathlib import Path
import hashlib,json,shutil,zipfile
from PIL import Image,ImageOps
import numpy as np
from scipy.ndimage import label

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'docs/art/pixel/garden-body-fishing-v2'
OLD=ROOT/'docs/art/pixel/garden-body-fishing-v1'
PUBLIC=ROOT/'apps/client/public/body-fishing-v2'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:Image.open(p).convert('RGBA')
def pixels(im):
    a=np.array(im);a[a[:,:,3]==0]=0
    return a
protected=json.loads((ART/'preserved-sources.json').read_text())
for p,h in protected.items():assert sha(ROOT/p)==h,p
snapshot=ART/'v1-preserved.json'
if not snapshot.exists():snapshot.write_text(json.dumps({p.relative_to(ROOT).as_posix():sha(p) for p in OLD.iterdir() if p.is_file()},indent=2))
for p,h in json.loads(snapshot.read_text()).items():assert sha(ROOT/p)==h,p
BASELINE=ART/'before-arm-r3'
for n,h in json.loads((BASELINE/'sha.json').read_text()).items():assert sha(BASELINE/n)==h,n
for n in ['full-se.png','editor-se.png','garden-body-fishing-se-v2.pxo','head-ne.png','core-ne.png']:
    assert sha(ART/n)==sha(BASELINE/n),f'Unrequested artwork changed: {n}'
metrics={};colors=set();sheet=Image.new('RGBA',(192,192))
for d in ['se','ne']:
    im=load(ART/f'full-{d}.png');a=pixels(im)
    assert im.size==(96,96) and set(np.unique(a[:,:,3]))=={0,255}
    assert np.array_equal(a,pixels(load(ART/f'editor-{d}.png')))
    merged=Image.new('RGBA',(96,96))
    order=['core','pole','far','near','head'] if d=='ne' else ['far','core','pole','near','head']
    for part in order:merged.alpha_composite(load(ART/f'{part}-{d}.png'))
    assert np.array_equal(a,pixels(merged))
    _,components=label(a[:,:,3]>0,np.ones((3,3)));assert components==1,components
    ref=ROOT/('docs/art/pixel/garden-body-base-v2/base-idle-se.png' if d=='se' else 'docs/art/pixel/garden-friends-base-walk-v2/base-idle-ne.png')
    assert np.array_equal(a[77:],pixels(load(ref))[77:]),'Original planted lower legs / shoes differ'
    assert np.array_equal(pixels(load(ART/f'head-{d}.png')),pixels(load(ART/'head-se.png')))
    used={tuple(c) for c in a[a[:,:,3]>0,:3]};colors|=used
    im.save(ART/f'pose-{d}.png');shutil.copyfile(BASELINE/f'pose-{d}.png',ART/f'before-{d}.png')
    shutil.copyfile(ref,ART/f'idle-{d}.png')
    opposite='sw' if d=='se' else 'nw'
    for prefix in ['pose','before','idle']:ImageOps.mirror(load(ART/f'{prefix}-{d}.png')).save(ART/f'{prefix}-{opposite}.png')
    shutil.copyfile(ART/f'pose-{d}.png',ART/f'pose-{d}-arm-r3.png');shutil.copyfile(ART/f'pose-{opposite}.png',ART/f'pose-{opposite}-arm-r3.png')
    row=0 if d=='se' else 96
    sheet.alpha_composite(im,(0,row));sheet.alpha_composite(ImageOps.mirror(im),(96,row))
    proof=Image.new('RGBA',(192,96),'#dfe6d4');proof.alpha_composite(load(BASELINE/f'pose-{d}.png'));proof.alpha_composite(im,(96,0));proof.resize((1152,576),Image.Resampling.NEAREST).save(ART/f'before-after-{d}.png')
    metrics[d]={'colors':len(used),'components':components,'bounds':im.getbbox(),'nativeExportExact':True,'layers':5,'frames':1,'lowerLegsRows77onExact':True}
sheet.save(ART/'pose-four.png')
(ART/'palette.json').write_text(json.dumps(['#%02x%02x%02x'%c for c in sorted(colors)],indent=2))
old=pixels(load(BASELINE/'full-ne.png'));new=pixels(load(ART/'full-ne.png'));allowed=np.zeros((96,96),dtype=bool);allowed[31:74,39:94]=True
assert np.array_equal(old[~allowed],new[~allowed]),'Change outside rear arms / guide'
far=pixels(load(ART/'far-ne.png'));near=pixels(load(ART/'near-ne.png'))
assert not far[:, :54, 3].any(),'Stray far arm on left silhouette'
assert not near[67:74, :54, 3].any(),'Old detached lower hand'
_,fc=label(far[:,:,3]>0,np.ones((3,3)));_,nc=label(near[:,:,3]>0,np.ones((3,3)));assert fc==nc==1
for y in [59,60,61]:
    x=91-round((y-35)*.84)
    assert not far[y,x,3] and not near[y,x,3],'Grips merge over intervening shaft'
proof=Image.new('RGBA',(80,28),'#dfe6d4');proof.alpha_composite(load(BASELINE/'full-ne.png').crop((39,48,79,76)));proof.alpha_composite(load(ART/'full-ne.png').crop((39,48,79,76)),(40,0));proof.resize((960,336),Image.Resampling.NEAREST).save(ART/'rear-arm-r3-before-after.png')
(ART/'manifest.json').write_text(json.dumps({'revision':'rear-arm-r3','status':'user-review-pending','runtimeConnected':False,'scarletRedressPending':True,'frameSize':96,'directions':metrics,'colors':len(colors),'method':'Rear native arm contours rebuilt as two connected shoulder/elbow/grip paths. Far upper arm occluded by torso, upper grip separate from near lower grip; guide moved to their grip line. Head/core/legs and front remain exact R2.','rearLayers':['neck/torso/pelvis/legs','guide shaft','far forearm and upper grip','near arm and lower grip','round head'],'checks':{'frontPreserved':True,'rearHeadCorePreserved':True,'noLeftStub':True,'noDetachedLowerHand':True,'eachArmConnected':True,'visibleShaftBetweenGrips':True},'previousFilesPreserved':len(protected),'v1FilesPreserved':len(json.loads(snapshot.read_text()))},ensure_ascii=False,indent=2),encoding='utf-8')
for p in ART.iterdir():
    if p.is_file():shutil.copyfile(p,PUBLIC/p.name)
with zipfile.ZipFile(PUBLIC/'body-fishing-v2.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in ART.iterdir():
        if p.is_file():z.write(p,p.name)
    for script in ['build-garden-body-fishing-v2.gd','package-garden-body-fishing-v2.py']:z.write(ROOT/'tools/art'/script,script)
print(json.dumps({'directions':metrics,'colors':len(colors),'previousFilesPreserved':len(protected),'v1Preserved':True},ensure_ascii=False))
