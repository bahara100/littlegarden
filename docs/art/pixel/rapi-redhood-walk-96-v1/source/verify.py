"""Read-only final check of the exported Pixelorama project and review files."""
import json
from pathlib import Path
from zipfile import ZipFile
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IDLE = ROOT.parent / 'rapi-redhood-idle-96-v3'
GUIDE = ROOT / 'guide'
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


def main():
    info = read(GUIDE/'frames.json')['frames']['se']
    allowed = set(read(IDLE/'source/palette.json')['colours'])
    idle = png(IDLE/'idle-se.png')
    sheet = png(ROOT/'walk-se.png')
    movie = Image.open(ROOT/'walk-se.gif')
    joints = png(ROOT/'joints-se-5x.png')
    assert sheet.size == (512,128)
    assert movie.n_frames == 4 and movie.info['loop'] == 0
    colors, duration = set(), 0
    with ZipFile(ROOT/'rapi-redhood-walk-96-se-v1.pxo') as z:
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
            same(out.crop((0,0,128,74+dy)),idle.crop((0,-dy,128,74)),(i,'face, beret'))
            for box in [(60,74,73,81),(60,81,75,88),(61,88,75,92)]:
                x,y,r,b=box
                same(out.crop((x,y+dy,r,b+dy)),idle.crop(box),(i,'torso',box))
            for x,y in [(52,78),(86,84),(58,74),(59,75),(58,79),(59,79)]:
                assert out.getpixel((x,y+dy))==idle.getpixel((x,y)), (i,'locks',x,y)
            bmask, visible = mask(base),mask(out)
            missing = {(x,y) for x,y in bmask-visible if y>=74+dy}
            assert not missing,(i,'uncovered body',sorted(missing))
            assert connected(visible),(i,'disconnected')
            assert max(y for x,y in visible)==frame['lowestRow']
            assert {p for p in visible if p[1]>=99} == {p for p in bmask if p[1]>=99}
            # Only exposed guide pixels define a leg. The close thigh must stop at the hem.
            far,coat,near = map(mask,cels[2:5])
            assert not (near & coat)
            assert not (near-bmask)
            test = png(GUIDE/f'limbs-se-{i}.png')
            for side,swatches,leg,other in [('왼다리',LEFT,far,near),('오른다리',RIGHT,near,far)]:
                anchors = frame['parts'][side]
                start = anchors['root'][1]
                route = {(x,y) for x,y in bmask if y>=start and
                         bytes(test.getpixel((x,y))[:3]).hex() in swatches}
                # Exclude hands on the outer sides above the hem.
                route = {(x,y) for x,y in route if y>=95 or 59<=x<=77}
                exposed = route-coat
                assert not (exposed-leg),(i,side,'missed',sorted(exposed-leg))
                if side=='왼다리':
                    assert not (exposed & other), (i, side, sorted(exposed & other))
                end = anchors['tip'][1]
                foot = {(x,y) for x,y in leg if y>=96}
                assert max(y for x,y in foot)==end
                assert connected(foot),(i,side,'broken')
                assert tuple(anchors['root']) in coat | leg
                assert tuple(anchors['knee']) in coat | leg | other
                assert tuple(anchors['tip']) in foot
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
                x,y = 12+266*j+(i-1)%2*544,38+(i-1)//2*286
                same(joints.convert('RGB').crop((x,y,x+260,y+240)),
                     tile.crop((40,69,92,117)).resize((260,240),Image.Resampling.NEAREST),(i,'5x'))
            print('SE',i,'ok. Last row',frame['lowestRow'])
    assert duration==670 and colors<=allowed and len(allowed)==59
    print('OK: 4 cels x 8 layers, 6 fps,',len(colors),'of 59 palette colors.')


if __name__ == '__main__':
    main()
