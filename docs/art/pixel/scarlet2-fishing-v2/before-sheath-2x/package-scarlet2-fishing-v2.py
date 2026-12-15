from pathlib import Path
import hashlib,json,shutil,zipfile
from PIL import Image,ImageOps
import numpy as np
from scipy.ndimage import label
ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'docs/art/pixel/scarlet2-fishing-v2'
PUBLIC=ROOT/'apps/client/public/scarlet2-fishing-v2'
load=lambda p:Image.open(p).convert('RGBA')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def pixels(im):
    a=np.array(im);a[a[:,:,3]==0]=0;return a
protected=json.loads((ART/'preserved-sources.json').read_text())
for n,h in protected.items():assert sha(ROOT/n)==h,n
palette={tuple(bytes.fromhex(h.lstrip('#'))) for h in json.loads((ROOT/'docs/art/pixel/scarlet2-base-v2/palette.json').read_text())}
columns=json.loads((ROOT/'docs/art/pixel/scarlet2-walk-v6/front-scabbard-straight.json').read_text())['columns']
standing=load(ROOT/'docs/art/pixel/scarlet2-base-v2/idle-se.png')
metrics={};sheet=Image.new('RGBA',(256,256))
for d in ['se','ne']:
    im=load(ART/f'full-{d}.png');a=pixels(im);original=load(ROOT/f'docs/art/pixel/scarlet2-base-v2/idle-{d}.png');old=pixels(original)
    assert im.size==(128,128) and set(np.unique(a[:,:,3]))=={0,255}
    assert np.array_equal(a,pixels(load(ART/f'editor-{d}.png')))
    merged=Image.new('RGBA',(128,128))
    for n in ['core','sheath','far','near','cap']:merged.alpha_composite(load(ART/f'{n}-{d}.png'))
    assert np.array_equal(a,pixels(merged))
    mask=old[:80,:,3]>0;assert np.array_equal(a[:80][mask],old[:80][mask]),'Approved head/hat changed'
    assert np.array_equal(a[106:],old[106:]),'Standing boots changed'
    _,components=label(a[:,:,3]>0,np.ones((3,3)));assert components==1
    colors={tuple(c) for c in a[a[:,:,3]>0,:3]};assert colors<=palette
    for side in ['near','far']:
        ref=pixels(load(ART/f'reference-{side}-{d}.png'));dressed=pixels(load(ART/f'{side}-{d}.png'))
        assert np.array_equal(ref[:,:,3],dressed[:,:,3]),'Base arm shape changed during dressing'
        shift=(-5,6) if d=='se' and side=='near' else (-2,7) if d=='se' else (1,5)
        base=pixels(load(ROOT/f'docs/art/pixel/garden-body-fishing-v3/full-{d}.png'))
        yy,xx=np.where(ref[:,:,3]>0)
        assert np.array_equal(ref[yy,xx],base[yy-shift[1],xx-shift[0]]),'Base arm pixels resampled'
    if d=='ne':assert not np.array(load(ART/'far-ne.png'))[:,:,3].any(),'Hidden far arm exposed'
    sheath=load(ART/f'sheath-{d}.png');start_x,top=(63,87) if d=='se' else (68,88)
    copied=0
    for x,y0,y1 in columns:
        if x<83:continue # Four source columns hidden by the standing hand are reconstructed.
        tx=start_x+x-79;ty=top-round((x-79)*.35)
        for y in range(y0,y1+1):
            assert sheath.getpixel((tx,ty+y-y0))==standing.getpixel((x,y)),('Standing sheath differs',d,x,y)
            copied+=1
    # No disconnected sheath tip or lost gold edge.
    _,parts=label(np.array(sheath)[:,:,3]>0,np.ones((3,3)));assert parts==1
    im.save(ART/f'fishing-{d}.png');original.save(ART/f'idle-{d}.png')
    preview=ROOT/'apps/client/public/sprites/scarlet2/fishing-v2';preview.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ART/f'fishing-{d}.png',preview/f'fishing-{d}.png')
    shutil.copyfile(ROOT/f'docs/art/pixel/garden-body-fishing-v3/full-{d}.png',ART/f'base-{d}.png')
    opposite='sw' if d=='se' else 'nw'
    for prefix in ['fishing','idle','base']:ImageOps.mirror(load(ART/f'{prefix}-{d}.png')).save(ART/f'{prefix}-{opposite}.png')
    ImageOps.mirror(load(ART/f'held-scabbard-close-{d}.png')).save(ART/f'held-scabbard-close-{opposite}.png')
    sheet.alpha_composite(im,(0,0 if d=='se' else 128));sheet.alpha_composite(ImageOps.mirror(im),(128,0 if d=='se' else 128))
    metrics[d]={'size':128,'layers':5,'frames':1,'nativeExportExact':True,'colors':len(colors),'components':components,'approvedHeadHatRows0to79OpaqueExact':True,'approvedBootsRows106onExact':True,'baseArmAlphaExact':True,'standingSheathPixelsCopied':copied,'tip':[88,80] if d=='se' else [93,81]}
sheet.save(ART/'fishing-four.png')
(ART/'manifest.json').write_text(json.dumps({'pose':'홍련2 칼집 낚시 V2 · 낮게 잡기','status':'user-review-pending','runtimeConnected':False,'lakePreview':'scarlet2-fishing-v2/lake.html','newImageGeneration':False,'basePose':'User accepted garden-body-fishing-v3','method':'Native Pixelorama dress of actual approved base arm pixels. Exact standing head/hat/boots. Actual approved standing scabbard columns translated to rising grip angle; four obscured root columns reconstructed.','armIntegerShifts':{'seNear':[-5,6],'seFar':[-2,7],'neNear':[1,5],'neFar':'hidden'},'directions':metrics,'mirrors':{'sw':'se','nw':'ne'},'preservedFiles':len(protected)},ensure_ascii=False,indent=2),encoding='utf-8')
for p in ART.iterdir():
    if p.is_file():shutil.copyfile(p,PUBLIC/p.name)
with zipfile.ZipFile(PUBLIC/'scarlet2-fishing-v2.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in ART.iterdir():
        if p.is_file():z.write(p,p.name)
    for n in ['build-scarlet2-fishing-v2.gd','package-scarlet2-fishing-v2.py']:z.write(ROOT/'tools/art'/n,n)
print(json.dumps({'directions':metrics,'preserved':len(protected)},ensure_ascii=False))
