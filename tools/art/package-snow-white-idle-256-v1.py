"""Validate native Pixelorama exports and package them without painting/resampling."""
from pathlib import Path
import json,hashlib,shutil,zipfile
from PIL import Image
import numpy as np
from scipy.ndimage import label
ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'docs/art/pixel/snow-white-idle-256-v1'
PUBLIC=ROOT/'apps/client/public/snow-white-idle-256-v1'
PUBLIC.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protected=json.loads((ART/'preserved-sources.json').read_text(encoding='utf-8'))
for n,h in protected.items():assert sha(ROOT/n)==h,n
im=Image.open(ART/'idle-se.png').convert('RGBA');a=np.array(im)
assert im.size==(256,256)
assert np.array_equal(a,np.array(Image.open(ART/'editor-se.png').convert('RGBA')))
assert set(np.unique(a[:,:,3]))=={0,255}
palette={tuple(bytes.fromhex(c[1:]))+(255,) for c in json.loads((ART/'palette.json').read_text())}
colors={tuple(c) for c in a[a[:,:,3]>0]};assert colors<=palette and len(colors)<=64
_,components=label(a[:,:,3]>0,np.ones((3,3)));assert components==1
assert im.getbbox()==(72,20,183,236)
preview=np.array(Image.open(ART/'preview-se-3x.png').convert('RGBA'))
assert preview.shape==(768,768,4) and np.array_equal(preview,a.repeat(3,0).repeat(3,1))
manifest={'character':'Snow White','pose':'standing-se','status':'user-review-pending','runtimeConnected':False,'size':[256,256],
 'contentBounds':[72,20,183,236],'contentSize':[111,216],'colors':len(colors),'alpha':[0,255],'components':components,
 'nativeExportExact':True,'previewExactIntegerScale':3,'generation':'built-in image_gen','normalization':'whole-body nearest sampling and 64-color palette in Pixelorama',
 'preservedFiles':len(protected),'scope':'Single standing front-right sprite, no runtime replacement or motion work.'}
(ART/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
names=['idle-se.png','editor-se.png','preview-se-3x.png','snow-white-idle-se-256-v1.pxo','palette.json','manifest.json','source-ai.png','prompt.txt','README.md','preserved-sources.json']
for n in names:shutil.copyfile(ART/n,PUBLIC/n)
with zipfile.ZipFile(PUBLIC/'snow-white-idle-256-v1.zip','w',zipfile.ZIP_DEFLATED) as z:
 for n in names:z.write(ART/n,n)
 for n in ['build-snow-white-idle-256-v1.gd','package-snow-white-idle-256-v1.py']:z.write(ROOT/'tools/art'/n,n)
print(json.dumps(manifest,ensure_ascii=False))
