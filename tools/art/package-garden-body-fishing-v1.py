from pathlib import Path
import hashlib,json,shutil,zipfile
from PIL import Image,ImageOps
import numpy as np
from scipy.ndimage import label

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'docs/art/pixel/garden-body-fishing-v1'
PUBLIC=ROOT/'apps/client/public/body-fishing-v1';PUBLIC.mkdir(exist_ok=True)
refs={'se':ROOT/'docs/art/pixel/garden-body-base-v2/base-idle-se.png','ne':ROOT/'docs/art/pixel/garden-friends-base-walk-v2/base-idle-ne.png'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:Image.open(p).convert('RGBA')
def pixels(im):
    a=np.array(im);a[a[:,:,3]==0]=0 # Invisible RGB differs between native exporters; visible RGBA is exact.
    return a
protected=ART/'preserved-sources.json'
if not protected.exists():
    files=[*refs.values(),ROOT/'docs/art/pixel/garden-body-base-v2/garden-body-idle-relaxed-v2.pxo']
    for folder in ['scarlet2-fishing-v1','snow-white-walk-v1','garden-body-walk-ne-v8','garden-body-walk-se-v20']:
        files.extend(p for p in (ROOT/'docs/art/pixel'/folder).iterdir() if p.suffix in ['.png','.pxo'])
    protected.write_text(json.dumps({p.relative_to(ROOT).as_posix():sha(p) for p in files},indent=2))
for n,h in json.loads(protected.read_text()).items():assert sha(ROOT/n)==h,f'Existing source changed: {n}'

metrics={};colors=set()
sheet=Image.new('RGBA',(192,192))
for d in ['se','ne']:
    im=load(ART/f'full-{d}.png');a=pixels(im);old=pixels(load(refs[d]))
    assert im.size==(96,96) and set(np.unique(a[:,:,3]))=={0,255}
    assert np.array_equal(a,pixels(load(ART/f'editor-{d}.png'))),'Native export differs'
    head_pixels=old[:52,:,3]>0
    assert np.array_equal(a[:52][head_pixels],old[:52][head_pixels]),'Approved head changed'
    assert np.array_equal(a[75:],old[75:]),'Planted legs or shoes changed'
    merged=load(ART/f'lower-{d}.png')
    for part in ['body','guide','head']:merged.alpha_composite(load(ART/f'{part}-{d}.png'))
    assert np.array_equal(a,pixels(merged)),'Layer composition differs'
    _,components=label(a[:,:,3]>0,np.ones((3,3)));assert components==1
    used={tuple(c) for c in a[a[:,:,3]>0,:3]};colors|=used
    im.save(ART/f'pose-{d}.png');shutil.copyfile(refs[d],ART/f'idle-{d}.png')
    opposite='sw' if d=='se' else 'nw'
    ImageOps.mirror(im).save(ART/f'pose-{opposite}.png');ImageOps.mirror(load(refs[d])).save(ART/f'idle-{opposite}.png')
    row=0 if d=='se' else 96
    sheet.alpha_composite(im,(0,row));sheet.alpha_composite(ImageOps.mirror(im),(96,row))
    metrics[d]={'colors':len(used),'size':96,'layers':4,'frames':1,'nativeExportExact':True,'approvedOpaqueHeadPixelsExact':True,'legsRows75onExact':True,'components':components,'bounds':im.getbbox()}
assert len(colors)<=64
sheet.save(ART/'pose-four.png')
(ART/'palette.json').write_text(json.dumps(['#%02x%02x%02x'%c for c in sorted(colors)],indent=2))
manifest={'pose':'공통 몸체 · 낚시 V1','status':'사용자 검수 전','runtimeConnected':False,'scarletRedressPending':True,'frameSize':96,'directions':metrics,'mirrors':{'sw':'se','nw':'ne'},'colors':len(colors),'method':'Built-in ImageGen pose draft, native Pixelorama palette mapping and rear hand occlusion; approved standing head and lower legs reused','nativeLayers':['기존 다리·신발','낚시 몸통·팔·손·하단 막대','상단 막대 가이드','기존 머리·목'],'sourceNote':'SE is the first generation. NE uses its rear torso and near arm plus the edited lower grip, moved (+2,-2) along the shaft so the far forearm stays behind the torso. The second generation alone is not the final rear pose.'}
(ART/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
for p in ART.iterdir():
    if p.suffix in ['.png','.pxo','.json','.txt','.md']:shutil.copyfile(p,PUBLIC/p.name)
with zipfile.ZipFile(PUBLIC/'body-fishing-v1.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in ART.iterdir():
        if p.suffix in ['.png','.pxo','.json','.txt','.md']:z.write(p,p.name)
    z.write(ROOT/'tools/art/build-garden-body-fishing-v1.gd','build-garden-body-fishing-v1.gd')
print(json.dumps({'directions':metrics,'totalColors':len(colors),'previousFilesPreserved':len(json.loads(protected.read_text()))},ensure_ascii=False))
