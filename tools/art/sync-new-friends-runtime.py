"""Publish the exact approved standing art of Rapi: Red Hood (V3), Anis: Star (V1) and Neon: Vision Eye (V1) for
the game (user: “라피, 아니스, 네온 다 게임에 연결시켜줘”, 2026-12-18), plus the approved walks V1 of Rapi and Anis (2026-12-19).
A friend without walking or sitting drawings shows the standing one (user's choice). Same 128px canvas, (16,24) body padding and
sole row 114 as Scarlet2 and Snow White, so the game's size and origins do not change. SW/NW are mirrored in game."""
from pathlib import Path
import hashlib, json, shutil

ROOT = Path(__file__).resolve().parents[2]
FRIENDS = {
    'rapi': ('라피: 레드 후드', 'rapi-redhood-idle-96-v3'),
    'anis': ('아니스: 스타', 'anis-star-idle-96-v1'),
    'neon': ('네온: 비전아이', 'neon-vision-eye-idle-96-v1'),
}
WALKS = {'rapi': 'rapi-redhood-walk-96-v1', 'anis': 'anis-star-walk-96-v1'}
for key, (name, folder) in FRIENDS.items():
    out = ROOT / f'apps/client/public/sprites/{key}/v1'; out.mkdir(parents=True, exist_ok=True)
    files = {}
    walk = WALKS.get(key)
    for pose, version in (('idle', folder), ('walk', walk)) if walk else (('idle', folder),):
      for d in ('se', 'ne'):
        source = ROOT / f'docs/art/pixel/{version}/{pose}-{d}.png'
        target = out / f'{pose}-{d}.png'; shutil.copyfile(source, target)
        files[target.name] = {'source': source.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
    (out / 'manifest.json').write_text(json.dumps({'character': name, 'size': '96px 베이스 몸', 'standingVersion': folder,
        'walking': f'{walk} (4컷, 6 FPS)' if walk else '없음(정지 그림으로 이동)', 'sitting': '없음(정지 그림으로 기구 이용)', 'frameSize': 128,
        'mirrors': {'sw': 'se', 'nw': 'ne'}, 'files': files}, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
print('Synced Rapi, Anis and Neon standing art and the walks of Rapi and Anis: 10 exact PNGs.')
