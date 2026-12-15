from pathlib import Path
import hashlib,json,shutil
root=Path(__file__).resolve().parents[2]/'docs/art/pixel/snow-white-walk-v1'
backup=root/'before-hip-edge-r10';backup.mkdir(exist_ok=True)
if not (backup/'baseline.json').exists():
    files=[p for p in root.iterdir() if p.suffix in ['.png','.pxo','.gif'] and p.name!='rear-hip-inspect-r10.png']
    for p in files:shutil.copyfile(p,backup/p.name)
    (backup/'baseline.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2))
print('R9 preserved before two marked hip-edge corrections')
