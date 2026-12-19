"""Read-only final check of the exported Pixelorama project and review files."""
import json
from hashlib import sha256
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


# Digests from before NE work, including the untracked SE sources and guide.
ORIGINAL = {
    "joints-se-5x.png": "804765f1b4ce5408e3bc4b83dde6173a180b387dd6ad11986c5942bb0ac735ac",
    "rapi-redhood-walk-96-se-v1.pxo": "caeffea29e20b3b41e1fc1e80b0f2af4b10608e708510c6207a8ba7b6c096427",
    "walk-se-1.png": "5b3d3510b4efeb7bc6206d2ea46d83ec227a4b8cfe27091ddb9b6667651d175a",
    "walk-se-2.png": "50f4b3eb07609867eb0901e4bb6f46f2626b6bf18bd492ab728203fd1976fb3a",
    "walk-se-3.png": "43448b5e9f4b8cb8aecf33aadeeefafae2def00019dbad0dc18d663ae52fd86b",
    "walk-se-4.png": "d8ba2aa31877c966e159b5df302783e0e4cce45d5fe40e6f826a37503dabd514",
    "walk-se.gif": "ca9d81a5a15924d769dabb6e7b78e8a1860a22ee0b5a7ee63b7cd757e01f5786",
    "walk-se.png": "1a8cea721229eeb6191b50220cb14d2b7da2163ba5f5cc8517d0f11fd9aaec47",
    "guide/base-ne-1.png": "5df4c946f2dcf8c84f62e4bb69d99346e6c745eb1fe659ccb4bd2186bd2374cc",
    "guide/base-ne-2.png": "77b04784dea1e50208a1d8d8975e3561a6406e20618c2ddf873098240d010f0e",
    "guide/base-ne-3.png": "ed7a13773855df860150cb0f6d6ea70dc80eb236d798d3786b2952714829e05d",
    "guide/base-ne-4.png": "3bb1cea8fe7ab13dee1c6caf70078a1dd6e499d2491bc00df580855bc8253374",
    "guide/base-se-1.png": "321312c3684e8fdc44cef6dc8bc9cd6b599ef2371d65c5c1df08601e9fcd5659",
    "guide/base-se-2.png": "93f4788b2603fd30143d333341b669904787fafc4cb244ba14c4e3694214a15f",
    "guide/base-se-3.png": "676734f5995b85546e9449ea82cb1a8ba7c019b88647eeef9ea13ece0dc5dc91",
    "guide/base-se-4.png": "7c2d22598d4fee3948cf2a7000dcadd830f40e3f39118adb5d80c616818cca00",
    "guide/frames.json": "cac43d0c4f6546e57e0497cfbb0c4577daccabdbf9a3ccb1b66b5f8ed65f8e3e",
    "guide/limbs-ne-1.png": "58dc436198567f73322f5acca23b531f9a3afd5055fc57d54a82c8ea1759f4a8",
    "guide/limbs-ne-2.png": "1409b9df5176eb28bbc13dff8689042f960e229ea538a471613fd373962ad70b",
    "guide/limbs-ne-3.png": "a673abab08d62a0058f4a173718ada0a7525e84c2709bb8e1f9dafaffc5ff289",
    "guide/limbs-ne-4.png": "4338ab4521e8bff42d56bd950728071e19fb8e61fdf4919c62b85b786695f374",
    "guide/limbs-se-1.png": "be35f913f35df73ea277fb710fc59bd0b0190c024812e15a97575324c8f5c669",
    "guide/limbs-se-2.png": "a1a91116e42739d6aaaa6064d45dda6dbf8cbf141bdfbe3f46d50fe3c3d1625f",
    "guide/limbs-se-3.png": "3471d4015ec4519330a5c5846243a9f3d246179a326561d9d73f2291e3138e7f",
    "guide/limbs-se-4.png": "2be21f54d59fc3594fb5f5a58ce65e5c45552d8b908feee4f718a5c6df782965",
    "guide/preview-ne-arm.png": "9b4e0245da4f0b75423e63bdd7b2da746c3ae832556a618f541273681b0e797c",
    "guide/preview-se.png": "9222e477b6defce6737d89a9dab36e43b48dc6f9afacde002adbc77d0bc55415",
    "guide/REQUEST-NE.md": "636542825f0af63a321dfa882775f65b8ee1bd874503a361f87e3865ba282257",
    "guide/REQUEST-SE.md": "f69149e124a36762f0e05bbeab31425bc666842d5108226d37088cfacd944400",
    "source/build.gd": "7c480dbc3b476070c0af181d0bbead0e1b6b1d70a79840753fb20d2e56facf35",
    "source/review.py": "590022a6db8bc1c52770baf84488abd90c5508efaaa623329c3151e56d7ff7b9",
    "source/rows.json": "23f9311683bf4d687673c40fbb6fb03d32f35a33d129459986aa9abb2d081054",
    "source/verify.py": "7769156a6c75bb00db62cade26a465bcca186fa9ff26443ec37aed418b3c4ce4"
}


def main():
    for name, digest in ORIGINAL.items():
        assert sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
    print('Unchanged SE and guides:', len(ORIGINAL))
    info = read(GUIDE/'frames.json')['frames']['ne']
    allowed = set(read(IDLE/'source/palette.json')['colours'])
    hair = png(IDLE/'head-ne.png')
    sheet = png(ROOT/'walk-ne.png')
    movie = Image.open(ROOT/'walk-ne.gif')
    joints = png(ROOT/'joints-ne-5x.png')
    assert sheet.size == (512,128)
    assert movie.n_frames == 4 and movie.info['loop'] == 0
    colors, duration = set(), 0
    with ZipFile(ROOT/'rapi-redhood-walk-96-ne-v1.pxo') as z:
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
            expected = Image.new('RGBA',(128,128))
            expected.paste(hair, (0,dy))
            same(cels[6],expected,(i,'hair'))
            front = mask(cels[7])
            assert front and front <= mask(expected)
            assert all(x>=77 and 77<=y<=92 for x,y in front)
            for p in mask(expected)-front:
                assert out.getpixel(p)==expected.getpixel(p), (i,'hair',p)
            visible, bmask = mask(out), mask(base)
            assert connected(visible)
            assert max(y for x,y in visible)==frame['lowestRow']
            assert {p for p in visible if p[1]>=97} == {p for p in bmask if p[1]>=97}
            gaps = [(x,y) for x in range(1,127) for y in range(1,127)
                    if (x,y) not in visible and {(x-1,y),(x+1,y),(x,y-1),(x,y+1)} <= visible]
            assert not gaps, (i,'single pixel holes',gaps)
            far,coat,near = map(mask,cels[2:5])
            assert not (near & coat) and near<=bmask
            assert max(y for x,y in coat)==96+dy
            assert all((x,y) in coat for y in range(83+dy,94+dy) for x in range(51,76))
            test = png(GUIDE/f'limbs-ne-{i}.png')
            for side,swatches,leg in [('왼다리',LEFT,far),('오른다리',RIGHT,near)]:
                anchors = frame['parts'][side]
                route = {p for p in bmask if p[1]>=anchors['root'][1] and
                         bytes(test.getpixel(p)[:3]).hex() in swatches}
                # The far hand in NE3 shares the left leg's red swatch
                # at the height of the pelvis, outside the hip.
                if i==3 and side=='왼다리':
                    route = {p for p in route if p[1]>88 or p[0]>=53}
                exposed = route-coat
                assert not (exposed-leg),(i,side,'missed',sorted(exposed-leg))
                if side=='왼다리':
                    assert not (exposed & near), (i,side,sorted(exposed & near))
                foot = {p for p in leg if p[1]>=95}
                end = anchors['tip'][1]
                if i==4 and side=='오른다리':
                    end = 108  # guide tip is on 107, bottom outline extends one more row
                assert max(y for x,y in foot)==end, (i,side,end)
                assert connected(foot) and connected(foot|coat)
                assert tuple(anchors['root']) in coat
                assert tuple(anchors['knee']) in coat | leg
                assert tuple(anchors['tip']) in foot
            # The flat tread is one continuous face on the lifted/trailing boot.
            sole = far-near if i<=2 else near
            sole_color = bytes.fromhex('312830ff')
            tread = {p for p in visible if p[1]>=97 and bytes(out.getpixel(p))==sole_color}
            assert tread<=sole
            assert len(tread)>=35 and connected(tread),(i,'sole',len(tread))
            assert all(bytes(test.getpixel(p)[:3]).hex() not in LEFT|RIGHT or
                       bytes(test.getpixel(p)[:3]).hex() in (LEFT if i<=2 else RIGHT)
                       for p in tread)
            assert sum(1 for p in tread if bytes(test.getpixel(p)[:3]).hex()
                               == ('6e1523' if i<=2 else '103268')) >= 25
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
            print('NE',i,'ok. Last row',frame['lowestRow'])
    assert duration==670 and colors<=allowed and len(allowed)==59
    print('OK: 4 cels x 8 layers, 6 fps,',len(colors),'of 59 palette colors.')


if __name__ == '__main__':
    main()
