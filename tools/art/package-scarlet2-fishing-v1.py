from pathlib import Path
import json,hashlib,shutil,zipfile
from PIL import Image,ImageOps
import numpy as np
from scipy.ndimage import label
root=Path(__file__).resolve().parents[2];art=root/'docs/art/pixel/scarlet2-fishing-v1';public=root/'apps/client/public/sprites/scarlet2/fishing-v1'
public.mkdir(parents=True,exist_ok=True)
palette={tuple(bytes.fromhex(c[1:])) for c in json.loads((root/'docs/art/pixel/scarlet2-base-v2/palette.json').read_text())}
preserved=art/'preserved-sources.json'
sources=[p for folder in ['scarlet2-base-v2','scarlet2-walk-v6','scarlet2-sit-v2'] for p in (root/'docs/art/pixel'/folder).glob('*') if p.suffix in ['.png','.pxo']]
sources.extend((root/'docs/art/pixel/scarlet2-walk-v4').glob('neutral-*.png'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if not preserved.exists():preserved.write_text(json.dumps({str(p.relative_to(root)):sha(p) for p in sources},indent=2))
for n,h in json.loads(preserved.read_text()).items():assert sha(root/n)==h
report={}
for d in ['se','ne']:
 im=Image.open(art/f'full-{d}.png').convert('RGBA');a=np.array(im);original=np.array(Image.open(root/f'docs/art/pixel/scarlet2-base-v2/idle-{d}.png').convert('RGBA'))
 assert np.array_equal(a,np.array(Image.open(art/f'editor-{d}.png').convert('RGBA')))
 assert set(np.unique(a[:,:,3]))=={0,255} and {tuple(c) for c in a[a[:,:,3]>0,:3]}<=palette
 assert np.array_equal(a[:77][original[:77,:,3]>0],original[:77][original[:77,:,3]>0]),'Approved head altered'
 assert np.array_equal(a[106:],original[106:]),'Boots altered'
 _,count=label(a[:,:,3]>0,np.ones((3,3)));assert count==1,('disconnected',d,count)
 composed=Image.open(art/f'far-{d}.png').convert('RGBA')
 for p in ['core','rod','near','grip']:composed.alpha_composite(Image.open(art/f'{p}-{d}.png').convert('RGBA'))
 assert np.array_equal(a,np.array(composed))
 im.save(art/f'fishing-{d}.png');shutil.copyfile(art/f'fishing-{d}.png',public/f'fishing-{d}.png')
 mirror='sw' if d=='se' else 'nw';ImageOps.mirror(im).save(art/f'fishing-{mirror}.png')
 report[d]={'size':128,'layers':5,'nativeExportExact':True,'approvedHeadAndBootsPreserved':True,'colors':len({tuple(c) for c in a[a[:,:,3]>0,:3]}),'tip':[112,72] if d=='se' else [116,73]}
(art/'manifest.json').write_text(json.dumps({'pose':'홍련2 칼집 낚시 V1','status':'사용자 검수 전','method':'Native Pixelorama edit of approved art; no AI regeneration','preservedFiles':len(sources),'directions':report,'mirrors':{'sw':'se','nw':'ne'}},ensure_ascii=False,indent=2),encoding='utf-8')
with zipfile.ZipFile(art/'scarlet2-fishing-v1.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in art.iterdir():
  if p.suffix in ['.png','.pxo','.json','.md']:z.write(p,p.name)
 z.write(root/'tools/art/build-scarlet2-fishing-v1.gd','build-scarlet2-fishing-v1.gd')
review=root/'apps/client/public/scarlet2-fishing-v1'
if review.exists():shutil.copyfile(art/'scarlet2-fishing-v1.zip',review/'scarlet2-fishing-v1.zip')
print(json.dumps(report))
