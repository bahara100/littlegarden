"""Read-only final check of the exported Pixelorama project and review files."""
import json
from pathlib import Path
from zipfile import ZipFile
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IDLE = ROOT.parent / 'anis-star-idle-96-v1'
GUIDE = ROOT.parent / 'rapi-redhood-walk-96-v1' / 'guide'
NAMES = ['베이스', '뒤쪽', '먼 팔다리 옷', '몸통 옷', '가까운 다리 옷', '가까운 팔 옷·장비', '머리', '앞쪽 가림']
LEFT = {'ee3c51', 'b3223a', 'be3040', '6e1523', 'f67a86'}
RIGHT = {'2479ec', '6ca8f4', '1c60bc', '1a52a8', '103268'}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def png(path):
    return Image.open(path).convert('RGBA')


def mask(im):
    return {(x,y) for y in range(128) for x in range(128) if im.getpixel((x,y))[3]}


def same(a, b, label):
    assert a.size == b.size and a.tobytes() == b.tobytes(), label


def connected(pixels):
    rest = pixels.copy()
    stack = [rest.pop()]
    while stack:
        x, y = stack.pop()
        for u in range(x-1, x+2):
            for v in range(y-1, y+2):
                if (u,v) in rest:
                    rest.remove((u,v))
                    stack.append((u,v))
    return not rest


def rgb(im, p):
    return bytes(im.getpixel(p)[:3]).hex()


def main():
    info = read(GUIDE/'frames.json')['frames']['se']
    allowed = set(read(IDLE/'source/palette.json')['colours'])
    head = png(IDLE/'head-se.png')
    body = png(IDLE/'body-se.png')
    diagnostics = []
    sheet = png(ROOT/'walk-se.png')
    movie = Image.open(ROOT/'walk-se.gif')
    joints = png(ROOT/'joints-se-5x.png')
    assert sheet.size == (512,128)
    assert movie.n_frames == 4 and movie.info['loop'] == 0
    colors, duration = set(), 0
    with ZipFile(ROOT/'anis-star-walk-96-se-v1.pxo') as z:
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
            base = png(GUIDE/f'base-se-{i}.png')
            same(cels[0],base,(i,'locked base'))
            out = png(ROOT/f'walk-se-{i}.png')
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
            same(cels[6], shifted, (i,'entire SE head'))
            assert all(out.getpixel(p)==shifted.getpixel(p) for p in mask(shifted))
            assert not mask(cels[1]) and not mask(cels[7])
            for box in [(60,74,75,75), (61,75,73,81), (61,81,75,92),
                        (61,92,72,96), (56,94,61,98), (55,98,64,100)]:
                x,y,r,b = box
                same(cels[3].crop((x,y+dy,r,b+dy)),body.crop(box),(i,'torso and pocket',box))
            for y,x,r in [(100,60,65),(101,61,64),(102,62,63)]:
                same(cels[4].crop((x,y+dy,r,y+dy+1)),body.crop((x,y,r,y+1)),(i,'strap',y))
            for x,y in [(59,75),(60,75),(57,90),(58,90),(57,92)]:
                assert rgb(cels[3],(x,y+dy)) in {'673b37','774331','37251e'}
            # Teal trim, purple patch, pink band. Never on the left sleeve.
            for col in ('96c0c2','966c92','eb9fba'):
                assert any(x<61 and rgb(out,(x,y))==col for x,y in mask(cels[5]))
                assert not any(rgb(cels[2],p)==col for p in mask(cels[2]))
            for side,k in [('왼팔',2),('오른팔',5)]:
                tip = tuple(frame['parts'][side]['tip'])
                assert tip in mask(cels[k]), (i,side,tip)
            bmask, visible = mask(base), mask(out)
            missing = sorted(p for p in bmask-visible if p[1]>=74+dy)
            if missing: diagnostics.append((i,'base uncovered',missing))
            gaps = [(x,y) for x in range(1,127) for y in range(74+dy,116)
                    if (x,y) not in visible and {(x-1,y),(x+1,y),(x,y-1),(x,y+1)} <= visible]
            if gaps: diagnostics.append((i,'pinhole',gaps))
            if not connected(visible): diagnostics.append((i,'disconnected pixels'))
            assert max(y for x,y in visible)==frame['lowestRow']
            assert max(y for x,y in mask(cels[3]))==99+dy
            strap = {(x,100+dy) for x in range(60,65)} | {(x,101+dy) for x in range(61,64)} | {(62,102+dy)}
            assert {p for p in visible ^ bmask if p[1]>=100+dy} <= strap, (i,'leg outline')
            far,coat,near = map(mask,cels[2:5])
            assert not (near & coat) and not (near - bmask - strap)
            test = png(GUIDE/f'limbs-se-{i}.png')
            for side,swatches,leg in [('왼다리',LEFT,far),('오른다리',RIGHT,near)]:
                anchors = frame['parts'][side]
                route = {p for p in bmask if p[1]>=95 and rgb(test,p) in swatches}
                exposed = route - coat - strap
                missed = exposed - leg
                if side=='왼다리': missed |= exposed & near
                if missed: diagnostics.append((i,side,'route',sorted(missed)))
                foot = {p for p in leg if p[1]>=97}
                assert max(y for x,y in foot)==anchors['tip'][1]
                assert tuple(anchors['root']) in coat | leg
                assert tuple(anchors['knee']) in coat | leg | near
                assert tuple(anchors['tip']) in foot
                # The near thigh can be occluded by the strap. Include the
                # fabric bridging it, and exclude the far arm above the knee.
                segment = foot-coat if side=='왼다리' else foot
                if not connected(segment): diagnostics.append((i,side,'disconnected leg'))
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
            print('SE',i,'Last row',frame['lowestRow'])
    assert duration==670 and colors<=allowed and len(allowed)==60
    assert not diagnostics, diagnostics
    print('OK: 4 cels x 8 layers, 6 fps,',len(colors),'of 60 palette colors.')


if __name__ == '__main__':
    main()
