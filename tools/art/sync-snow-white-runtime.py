"""Publish the exact approved Snow White art for the game: standing, walking and chair sitting at the
96px base body size (docs/art/pixel/snow-white-*-96-v2, user approved 2026-12-18, walk SE 2 / NE 4 leg
fixes approved 2026-12-19). The front (SE) three come from docs/art/pixel/snow-white-eyelight-96-v1: the same V2
art with a white catchlight in the left eye (user, 2026-12-19); run its eyelight.py after editing V2. Same 128px
canvas, (16,24) body padding and sole row 114 as Scarlet2, so the game's size and origins do not change."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'apps/client/public/sprites/snow-white/v3';OUT.mkdir(parents=True,exist_ok=True)
files={}
for d in ['se','ne']:
    for pose,folder in [('idle','snow-white-idle-96-v2'),('walk','snow-white-walk-96-v2'),('sit','snow-white-sit-96-v2')]:
        source=ROOT/f'docs/art/pixel/{folder if d=="ne" else "snow-white-eyelight-96-v1"}/{pose}-{d}.png'
        target=OUT/f'{pose}-{d}.png';shutil.copyfile(source,target)
        files[target.name]={'source':source.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
(OUT/'manifest.json').write_text(json.dumps({'character':'스노우화이트','size':'96px 베이스 몸','standingVersion':'96-v2','sittingVersion':'96-v2','walkingVersion':'96-v2','eyelight':'snow-white-eyelight-96-v1 (SE)','frameSize':128,'frames':4,'fps':6,'mirrors':{'sw':'se','nw':'ne'},'files':files},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print('Synced Snow White 96 V2 standing, walking and chair sitting: 6 exact PNGs.')
