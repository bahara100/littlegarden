from pathlib import Path
import hashlib,json,shutil,zipfile
from PIL import Image,ImageOps
import numpy as np
from scipy.ndimage import label
ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'docs/art/pixel/garden-body-fishing-v3'
PUBLIC=ROOT/'apps/client/public/body-fishing-v3'
load=lambda p:Image.open(p).convert('RGBA')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def pixels(im):
    a=np.array(im);a[a[:,:,3]==0]=0;return a
protected=json.loads((ART/'preserved-sources.json').read_text())
for n,h in protected.items():assert sha(ROOT/n)==h,n
palette={tuple(bytes.fromhex(h.lstrip('#'))) for h in json.loads((ROOT/'docs/art/pixel/garden-body-base-v2/palette.json').read_text())}
metrics={};sheet=Image.new('RGBA',(256,256))
for d in ['se','ne']:
    im=load(ART/f'full-{d}.png');a=pixels(im)
    assert im.size==(128,128) and set(np.unique(a[:,:,3]))=={0,255}
    assert np.array_equal(a,pixels(load(ART/f'editor-{d}.png')))
    _,components=label(a[:,:,3]>0,np.ones((3,3)));assert components==1
    colors={tuple(c) for c in a[a[:,:,3]>0,:3]};assert colors<=palette
    assert not a[:16,:,3].any() and not a[:,-10:,3].any(),'Rod/head clipped'
    im.save(ART/f'pose-{d}.png');opposite='sw' if d=='se' else 'nw'
    for prefix in ['pose','idle']:ImageOps.mirror(load(ART/f'{prefix}-{d}.png')).save(ART/f'{prefix}-{opposite}.png')
    row=0 if d=='se' else 128
    sheet.alpha_composite(im,(0,row));sheet.alpha_composite(ImageOps.mirror(im),(128,row))
    metrics[d]={'canvas':128,'layers':1,'frames':1,'bounds':im.getbbox(),'colors':len(colors),'components':components,'editorExportExact':True}
sheet.save(ART/'pose-four.png')
(ART/'manifest.json').write_text(json.dumps({'revision':'compact-waist-v3','status':'user-review-pending','runtimeConnected':False,'scarletRedressPending':True,'directions':metrics,'mirrors':{'sw':'se','nw':'ne'},'method':'Built-in ImageGen compact pose, uniform full-body sampling and base32 palette mapping in native Pixelorama. Head/body/arms are a single continuous new illustration; no reused detached hands or limb stamps.','padding':'128px canvas provides 16px margin around the 96px base coordinates; rod extends into that margin. Reference standing is padded at +16,+16 with no resizing.','sourceTransform':{'scale':9.1,'sourceHeadTop':73,'targetHeadTop':21,'targetHeadCenterX':63,'sourceHeadCenterX':{'se':420,'ne':1220}},'previousFilesPreserved':len(protected)},ensure_ascii=False,indent=2),encoding='utf-8')
for p in ART.iterdir():
    if p.is_file():shutil.copyfile(p,PUBLIC/p.name)
with zipfile.ZipFile(PUBLIC/'body-fishing-v3.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in ART.iterdir():
        if p.is_file():z.write(p,p.name)
    for n in ['build-garden-body-fishing-v3.gd','package-garden-body-fishing-v3.py']:z.write(ROOT/'tools/art'/n,n)
print(json.dumps({'directions':metrics,'protected':len(protected),'mirrors':True},ensure_ascii=False))
