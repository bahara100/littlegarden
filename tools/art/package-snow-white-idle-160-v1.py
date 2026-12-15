"""Validate/copy/pack native Pixelorama exports. Does not paint or resample images."""
from pathlib import Path
import hashlib,json,shutil,zipfile
import numpy as np
from PIL import Image
from scipy.ndimage import label

ROOT=Path(__file__).resolve().parents[2]
ART=ROOT/'docs/art/pixel/snow-white-idle-160-v1'
PUBLIC=ROOT/'apps/client/public/snow-white-idle-160-v1'
PUBLIC.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protected=json.loads((ART/'preserved-sources.json').read_text(encoding='utf-8'))
for path,digest in protected.items():assert sha(ROOT/path)==digest,path
im=Image.open(ART/'idle-se.png').convert('RGBA');a=np.array(im)
editor=np.array(Image.open(ART/'editor-se.png').convert('RGBA'))
assert im.size==(160,160)
assert np.array_equal(a,editor),'Native export mismatch'
assert set(np.unique(a[:,:,3]))=={0,255}
colors={tuple(c) for c in a[a[:,:,3]>0]}
palette={tuple(bytes.fromhex(c[1:]))+(255,) for c in json.loads((ROOT/'docs/art/pixel/snow-white-idle-v1/palette.json').read_text())}
assert colors<=palette
_,components=label(a[:,:,3]>0,np.ones((3,3)))
assert components==1
assert im.getbbox()==(38,16,106,144)
control=np.array(Image.open(ART/'control-upscaled-160.png').convert('RGBA'))
different=int(np.any(a!=control,axis=2).sum())
assert different>2000,'Expected a redraw, not scaled old art'
old=ROOT/'docs/art/pixel/snow-white-idle-v1/idle-se.png'
shutil.copyfile(old,ART/'idle-128-se.png')
manifest={'character':'Snow White','pose':'standing-se','status':'comparison-candidate','runtimeConnected':False,
 'size':[160,160],'contentBounds':[38,16,106,144],'contentSize':[68,128],'colors':len(colors),'components':components,
 'nativeExportExact':True,'alpha':[0,255],'generation':'built-in image_gen','normalization':'Pixelorama whole-body nearest sampling and original 48-color palette',
 'originalSize':[128,128],'originalContentSize':[58,102],'sameScreenScale':{'original':5,'new':4},
 'pixelCountIncreasePercent':56.25,'differentPixelsFromUpscaleControl':different,'preservedSourceFiles':len(protected),
 'scope':'New front-right standing single frame only; existing runtime sprites unchanged. Redraw also changes small forms, so not a resolution-only experiment.'}
(ART/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
names=['idle-se.png','editor-se.png','idle-128-se.png','control-upscaled-160.png','preview-se-4x.png','snow-white-idle-se-160-v1.pxo','manifest.json','prompt.txt','README.md','source-ai.png','preserved-sources.json']
for name in names:
 if (ART/name).exists():shutil.copyfile(ART/name,PUBLIC/name)
with zipfile.ZipFile(PUBLIC/'snow-white-idle-160-v1.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in names:
  if (ART/name).exists():z.write(ART/name,name)
 for name in ['build-snow-white-idle-160-v1.gd','package-snow-white-idle-160-v1.py']:z.write(ROOT/'tools/art'/name,name)
print(json.dumps(manifest,ensure_ascii=False))
