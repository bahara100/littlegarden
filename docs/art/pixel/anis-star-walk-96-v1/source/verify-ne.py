"""Read-only final check of the exported Pixelorama project and review files."""
import json
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IDLE = ROOT.parent / 'anis-star-idle-96-v1'
GUIDE = ROOT.parent / 'rapi-redhood-walk-96-v1' / 'guide'
NAMES = ['베이스', '뒤쪽', '먼 팔다리 옷', '몸통 옷', '가까운 다리 옷', '가까운 팔 옷·장비', '머리', '앞쪽 가림']
LEFT = {'ee3c51', 'b3223a', 'be3040', '6e1523', 'f67a86'}
RIGHT = {'2479ec', '6ca8f4', '1c60bc', '1a52a8', '103268'}


def se_digest():
    h = sha256()
    for path in sorted([*ROOT.glob('*-se*'), *(ROOT/'guide').glob('*'),
                        *(ROOT/'source'/name for name in ('build.gd','rows.json','review.py','verify.py'))]):
        if path.is_file():
            h.update(path.read_bytes())
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def png(path):
    return Image.open(path).convert('RGBA')


def mask(im):
    return {(x,y) for y in range(128) for x in range(128) if im.getpixel((x,y))[3]}


def same(a, b, label):
    assert a.size == b.size and a.tobytes() == b.tobytes(), label


def component_size(rest):
    start = len(rest)
    stack = [rest.pop()]
    while stack:
        x, y = stack.pop()
        for u in range(x-1, x+2):
            for v in range(y-1, y+2):
                if (u,v) in rest:
                    rest.remove((u,v))
                    stack.append((u,v))
    return start - len(rest)


def largest_region(pixels):
    rest = pixels.copy()
    largest = 0
    while rest:
        largest = max(largest,component_size(rest))
    return largest


def connected(pixels):
    return bool(pixels) and largest_region(pixels)==len(pixels)


def rgb(im, p):
    return bytes(im.getpixel(p)[:3]).hex()


def main():
    assert se_digest() == 'a43ddda9c33261f449e3b741f68c275b6fca9d13e581f5bfc3a60b8132165066', 'SE or guide changed'
    info = read(GUIDE/'frames.json')['frames']['ne']
    allowed = set(read(IDLE/'source/palette.json')['colours'])
    head = png(IDLE/'head-ne.png')
    body = png(IDLE/'body-ne.png')
    diagnostics = []
    sheet = png(ROOT/'walk-ne.png')
    movie = Image.open(ROOT/'walk-ne.gif')
    joints = png(ROOT/'joints-ne-5x.png')
    assert sheet.size == (512,128)
    assert movie.n_frames == 4 and movie.info['loop'] == 0
    colors, duration = set(), 0
    with ZipFile(ROOT/'anis-star-walk-96-ne-v1.pxo') as z:
        data = json.loads(z.read('data.json'))
        assert (data['size_x'],data['size_y'],data['fps'],len(data['frames'])) == (128,128,6,4)
        assert [layer['name'] for layer in data['layers']] == NAMES
        assert data['layers'][0]['locked']
        assert [layer['visible'] for layer in data['layers']] == [False]+[True]*7
        assert all(layer['opacity']==1 and layer['blend_mode']==0 for layer in data['layers'])
        for i, frame in enumerate(info,1):
            dy = frame['headMove'][1]
            assert frame['headMove'] == [0,-((i-1)%2)]
            meta = data['frames'][i-1]
            assert meta.get('duration',1)==1 and len(meta['cels'])==8
            assert all(c['opacity']==1 and c['z_index']==0 for c in meta['cels'])
            cels = [Image.frombytes('RGBA',(128,128),z.read(f'image_data/frames/{i}/layer_{k}'))
                    for k in range(1,9)]
            base = png(GUIDE/f'base-ne-{i}.png')
            same(cels[0],base,(i,'locked base'))
            out = png(ROOT/f'walk-ne-{i}.png')
            result = Image.new('RGBA',(128,128))
            for cel in cels[1:]:
                for _,rgba in cel.getcolors(16384):
                    assert rgba[3] in (0,255)
                    if rgba[3]:
                        colors.add(bytes(rgba[:3]).hex())
                result.alpha_composite(cel)
            same(result,out,(i,'pxo'))
            same(sheet.crop((128*(i-1),0,128*i,128)),out,(i,'sheet'))
            shifted = Image.new('RGBA', (128,128))
            shifted.paste(head, (0,dy))
            same(cels[6], shifted, (i,'entire NE head'))
            assert all(out.getpixel(p)==shifted.getpixel(p) for p in mask(shifted))
            assert not mask(cels[1]) and not mask(cels[7])
            far, coat, near, arm = map(mask,cels[2:6])
            for box in [(54,76,70,78),(57,78,71,90),(55,91,71,97),(54,94,56,97)]:
                x,y,r,b = box
                same(cels[3].crop((x,y+dy-2,r,b+dy-2)),body.crop(box),(i,'back',box))
            for x,y,col in [(70,90,'774331'),(54,93,'37251e')]:
                assert rgb(out,(x,y+dy-2))==col
            assert max(y for x,y in coat)==98+dy
            # Only the far arm carries the coloured trim, even after compositing.
            for col in ('96c0c2','966c92','eb9fba'):
                assert any(x<55 and rgb(out,(x,y))==col for x,y in far), (i,col)
                assert not any(rgb(cels[5],p)==col for p in arm)
            for side, sleeve in [('왼팔',far-coat),('오른팔',arm)]:
                x,y = frame['parts'][side]['tip']
                assert (x,y+5) in sleeve, (i,side,'arm')
                inks = {(u,v):rgb(out,(u,v)) for u,v in sleeve if v<=93}
                assert 'f7cb65' in inks.values() and 'fde6d5' in inks.values()
                if (i,side) in [(1,'왼팔'),(3,'오른팔')]:
                    rows = {v for (u,v),col in inks.items() if v<y+5 and abs(u-x)<=3
                            and col in ('f7cb65','b97a3d','cf9041','9f602e')}
                    assert len(rows)>=2
            bmask, visible = mask(base), mask(out)
            gaps = [(x,y) for x in range(1,127) for y in range(74+dy,116)
                    if (x,y) not in visible and {(x-1,y),(x+1,y),(x,y-1),(x,y+1)} <= visible]
            if gaps: diagnostics.append((i,'pinhole',gaps))
            if not connected(visible): diagnostics.append((i,'disconnected pixels'))
            assert max(y for x,y in visible)==frame['lowestRow']
            # Arm placement and outlines intentionally change above the hips.
            delta = {p for p in visible ^ bmask if p[1]>=94 and p not in coat}
            if delta: diagnostics.append((i,'lower outline',sorted(delta)))
            test = png(GUIDE/f'limbs-ne-{i}.png')
            assert not (colors & {rgb(test,p) for p in mask(test)})
            for side,swatches,leg,lowest in [
                ('왼다리',LEFT,far,[114,107,103,113][i-1]),
                ('오른다리',RIGHT,near,[103,111,114,108][i-1])]:
                anchors = frame['parts'][side]
                route = {p for p in bmask if p[1]>=94 and rgb(test,p) in swatches}
                exposed = route - coat
                missed = exposed - leg
                if side=='왼다리': missed |= exposed & near
                if missed: diagnostics.append((i,side,'route',sorted(missed)))
                foot = {p for p in leg if p[1]>=94}
                assert max(y for x,y in foot)==lowest
                assert tuple(anchors['root']) in coat | leg
                assert tuple(anchors['knee']) in coat | leg | near
                assert tuple(anchors['tip']) in foot
                assert connected(foot), (i,side,'leg')
                # Large, continuous light grey sole on the trailing or folded foot only.
                visible_foot = foot - coat - near if side=='왼다리' else foot
                sole = {p for p in visible_foot if rgb(out,p) in ('c9c3cd','b0a7b2')}
                # Exclude grey seam pixels elsewhere on the white upper.
                assert (largest_region(sole)>=30) == ((side=='왼다리') == (i<=2)), (i,side,'sole')
            movie.seek(i-1)
            duration += movie.info['duration']
            for j, pic in enumerate((base,out)):
                tile = Image.new('RGB',pic.size,'#d6e0e8')
                tile.paste(pic,mask=pic.getchannel('A'))
                crop = tile.crop((12,0,116,120))
                for x,y,scale in [(12+108*j,98,1),(234+212*j,34,2)]:
                    w,h = 104*scale,120*scale
                    same(movie.convert('RGB').crop((x,y,x+w,y+h)),
                         crop.resize((w,h), Image.Resampling.NEAREST),(i,'gif',j,scale))
                if j==0:
                    tile = Image.new('RGB',test.size,'#d6e0e8')
                    tile.paste(test,mask=test.getchannel('A'))
                x,y = 12+266*j+(i-1)%2*544,38+(i-1)//2*286
                same(joints.convert('RGB').crop((x,y,x+260,y+240)),
                     tile.crop((40,69,92,117)).resize((260,240),Image.Resampling.NEAREST),(i,'5x'))
            print('NE',i,'Last row',frame['lowestRow'])
    assert duration==670 and colors<=allowed and len(allowed)==60
    assert not diagnostics, diagnostics
    print('OK: 4 cels x 8 layers, 6 fps,',len(colors),'of 60 palette colors.')


if __name__ == '__main__':
    main()
