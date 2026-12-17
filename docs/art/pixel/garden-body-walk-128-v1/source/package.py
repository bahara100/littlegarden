"""Read-only checks on Pixelorama cels and protected sources. Only derived copies are packed here."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
import json, shutil, numpy as np

OUT=Path(__file__).resolve().parents[1]
ROOT=OUT.parents[3]
PUBLIC=ROOT/'apps/client/public/body-walk-128-v1'
ART=OUT.parent
def load(path):
    return json.loads(path.read_text(encoding='utf8'))
def read(path):
    return Image.open(path).convert('RGBA')
def same(a,b):
    return a.size==b.size and a.tobytes()==b.tobytes()
def refl(image):
    return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
def sha(path):
    return sha256(path.read_bytes()).hexdigest()
def verify_preserved():
    old=load(OUT/'preserved.json')
    for path,expected in old.items():
        assert sha(ROOT/path.replace('\\','/'))==expected, path
    return len(old)
def read_cels(z,n,count):
    return [Image.frombytes('RGBA',(128,128),z.read(f'image_data/frames/{n}/layer_{i}')) for i in range(1,count+1)]
def alpha(a):
    return np.array(a)[:,:,3]>0
def color(a,rgb):
    return np.all(np.array(a)[:,:,:3]==np.frombuffer(bytes.fromhex(rgb),dtype=np.uint8),axis=2)
def stats(m):
    return int(ndi.label(m,np.ones((3,3)))[1])
def composite(seq):
    total=Image.new('RGBA',(128,128))
    for a in seq:
        total=Image.alpha_composite(total,a)
    return total
def save_sheet(seq,path):
    w,h=seq[0].size
    sheet=Image.new('RGBA',(w*4,h))
    for n,img in enumerate(seq):
        sheet.paste(img,(w*n,0))
    sheet.save(path)
    saved=read(path)
    for n,img in enumerate(seq):
        assert same(saved.crop((w*n,0,w*n+w,h)),img)
def save_gif(seq,path):
    # GIF delays are centiseconds. The player uses an exact 1000/6 ms time step.
    colors=sorted(set(rgb[:3] for a in seq for n,rgb in a.getcolors() if rgb[3]))
    ids={rgb:i+1 for i,rgb in enumerate(colors)}
    palette=bytes([0,0,0]+[k for rgb in colors for k in rgb]).ljust(768,b'\0')
    pal=[]
    for a in seq:
        tmp=Image.new('P',a.size,0)
        tmp.putpalette(palette)
        tmp.putdata([ids[c[:3]] if c[3] else 0 for c in a.get_flattened_data()])
        tmp.info['transparency']=0
        pal.append(tmp)
    pal[0].save(path,save_all=True,append_images=pal[1:],loop=0,transparency=0,disposal=2,
                duration=[170,160,170,170],optimize=False)
    with Image.open(path) as test:
        assert test.n_frames==4 and test.info['loop']==0
        for n,frm in enumerate(seq):
            test.seek(n)
            assert test.info['duration']==[170,160,170,170][n]
            assert same(test.convert('RGBA'),frm),(path,n)

R1=OUT/'before-torso-r2'
def check_archive():
    backup=load(R1/'r1-sha256.json')
    for name,digest in backup.items():
        assert sha(R1/name)==digest,name
    return len(backup)

def check_revision(d,n,f,kind,cels,native):
    west=d.endswith('w')
    before=read(R1/f'{kind}-{d}-{n}.png')
    with ZipFile(R1/f'{kind}-{d}.pxo') as z,ZipFile(R1/f'test-{d}.pxo') as trial:
        previous=read_cels(z,n,len(cels))
        guide=read_cels(trial,n,8)
    if kind=='base':
        assert same(previous[1],cels[1])  # exact reference, visibility checked elsewhere
    else:
        for j in (1,6,7): assert same(previous[j],cels[j])
    fields=load(R1/'frames.json')['frames'][d[0]+'e'][n-1]
    for key in ('neck','neckHeight','bob','contact','contactX','support','parts','lowest','order'):
        assert f[key]==fields[key],key
    def diff(a,b): return np.any(np.array(a)!=np.array(b),axis=2)
    delta=diff(before,native)
    edits=delta.copy()
    for a,b in zip(previous,cels): edits |= diff(a,b)
    if west: edits=edits[:,::-1]
    hands=[]
    for j,(x0,y0,x1,y1) in enumerate(f['protectedHands']):
        part=alpha(guide[2 if j==0 else 5])
        if west: part=part[:,::-1]
        points=part[y0:y1+1,x0:x1+1]
        assert points.any() and not (edits[y0:y1+1,x0:x1+1]&points).any(),(d,n,j)
        hands.append(int(points.sum()))
    assert not edits[f['protectFromY']:].any()
    assert not edits[:f['neck'][1]+2].any()
    assert not edits[:,:48].any() and not edits[:,84:].any()
    assert not edits[f['neck'][1],f['neck'][0]]
    if kind=='base':
        edge=alpha(native)&~ndi.binary_erosion(alpha(native))
        assert not (edge&~color(native,'27052d')&~color(native,'593950')).any(),(d,n,'edge')
    assert ndi.label(alpha(native))[1]==1
    # The test outfit leaves the grey torso uncovered, so its composite may show any R1 base colour.
    allowed={c for count,c in before.getcolors()} | {c for count,c in read(R1/f'base-{d}-{n}.png').getcolors()}
    assert {c for count,c in native.getcolors()} <= allowed | {(105,91,116,255)}
    return {'changed':int(delta.sum()),'protectedHandPixels':hands,'handDiff':0,
            'kneeAndBelowDiff':0,'headDiff':0,'protectedFromY':f['protectFromY']}

def check():
    PUBLIC.mkdir(exist_ok=True)
    spec=load(OUT/'frames.json')
    palette=set(load(ART/'garden-body-walk-se-v20/palette.json'))
    assert palette==set(load(ART/'garden-body-walk-ne-v8/palette.json'))
    lock=load(ART/'garden-body-walk-ne-v8/MANUAL_EDIT_LOCK.json')['pixelSha256']
    assert sha256(b''.join(read(ART/f['source']).tobytes() for f in spec['frames']['ne'])).hexdigest()==lock
    report={'revision':'R2','backupCount':check_archive(),'preservedCount':verify_preserved(),'neSourcePixelSHA256':lock,'frames':{},'pxo':{}}
    for direction in ('se','ne','sw','nw'):
        d=direction[0]+'e'
        west=direction[1]=='w'
        refs=[read(ART/f['source']) for f in spec['frames'][d]]
        if west: refs=list(map(refl,refs))
        save_sheet(refs,PUBLIC/f'original-{direction}.png')
        values=[]
        nohair=[]
        for kind in ('base','test'):
            stem=f'{kind}-{direction}'
            file=OUT/f'{stem}.pxo'
            seq=[]
            with ZipFile(file) as z, ZipFile(OUT/f'{kind}-{d}.pxo') as master:
                meta=json.loads(z.read('data.json'))
                layers=meta['layers']
                names=['베이스','참고 96px · 숨김'] if kind=='base' else spec['layers']
                assert [x['name'] for x in layers]==names
                assert meta['size_x']==meta['size_y']==128 and meta['fps']==6
                assert len(meta['frames'])==4 and all(f['duration']==1 for f in meta['frames'])
                assert layers[0]['locked'] and layers[0]['visible']
                assert all(x['opacity']==1 and x['blend_mode']==0 for x in layers)
                assert [x['visible'] for x in layers]==([True,False] if kind=='base' else [True]*8)
                assert not any(x['locked'] for x in layers[1:]) if kind=='test' else layers[1]['locked']
                report['pxo'][stem]=dict(sha256=sha(file),layers=names,fps=6,frames=4)
                for n,f in enumerate(spec['frames'][d],1):
                    cels=read_cels(z,n,len(names))
                    assert all(set(np.unique(np.array(a)[:,:,3])).issubset({0,255}) for a in cels)
                    if west:
                        assert all(same(a,refl(b)) for a,b in zip(cels,read_cels(master,n,len(names))))
                    native=read(OUT/f'{stem}-{n}.png')
                    base=read(OUT/f'base-{direction}-{n}.png')
                    assert same(cels[0],base)
                    assert same(composite([a for a,ly in zip(cels,layers) if ly['visible']]),native)
                    assert stats(alpha(native))==1 and native.getbbox()[3]-1==f['lowest']
                    seq.append(native)
                    def point(pair):
                        x,y=pair
                        return (127-x if west else x,y)
                    tests=check_revision(direction,n,f,kind,cels,native)
                    if kind=='base':
                        assert all('#'+bytes(c[:3]).hex() in palette for _,c in base.getcolors() if c[3])
                        assert not same(base,cels[1]) and cels[1].getbbox()
                        assert base.getbbox()[1]==(13 if d=='se' else 15)+f['bob']
                        assert f['neckHeight']==native.getbbox()[3]-f['neck'][1]
                        for pt in (f['neck'],f['pelvis'],f['contact']):
                            assert base.getpixel(point(pt))[3]==255
                        for part in f['parts'].values():
                            assert base.getpixel(point(part['tip']))[3]==255
                            if 'knee' in part: assert base.getpixel(point(part['knee']))[3]==255
                        for key in ['shoulder','pelvis']:
                            left,right,row=f['shoulderSpan' if key=='shoulder' else 'hipSpan']
                            assert right-left+1==(27 if key=='shoulder' else 22)
                            assert all(base.getpixel(point([x,row]))[3] for x in range(left,right+1))
                        assert f['contactX']==[min(f['contactX']),max(f['contactX'])]
                        for x in range(f['contactX'][0],f['contactX'][1]+1):
                            y=f['contact'][1]
                            assert base.getpixel(point([x,y]))[3] and not base.getpixel(point([x,y+1]))[3]
                        values.append({'base':tests,'frame':n,'lowest':f['lowest'],'neckHeight':f['neckHeight']})
                    else:
                        assert not cels[-1].getbbox()
                        start=read_cels(z,1,len(names))
                        for k in (1,6):
                            assert stats(alpha(cels[k]))==1
                            assert np.array_equal(np.roll(np.array(start[k]),f['bob'],axis=0),np.array(cels[k]))
                        assert not np.any(color(cels[2],'2479ec'))
                        assert not np.any(color(cels[4],'ee3c51') | color(cels[5],'ee3c51'))
                        assert color(cels[2],'ee3c51').any() and all(color(cels[k],'2479ec').any() for k in (4,5))
                        assert not np.any(alpha(cels[4]) & alpha(cels[3]))
                        assert not np.any(alpha(cels[4]) & alpha(cels[2]))
                        exposed=composite([cels[0],*cels[2:6]])
                        nohair.append(exposed)
                        metrics=values[n-1]
                        metrics['test']=tests
                        for side,layer,rgb in [('left',2,'ee3c51'),('right',5,'2479ec')]:
                            hand=f['parts']['왼팔' if side=='left' else '오른팔']['tip']
                            x,y=point(hand)
                            labels,count=ndi.label(alpha(cels[layer]),np.ones((3,3)))
                            assert labels[y,x]!=0
                            arm=(labels==labels[y,x]) & color(cels[layer],rgb)
                            assert arm.any() and np.any(arm & color(exposed,rgb))
                            metrics[side+'ArmColor']=int(arm.sum())
                            metrics[side+'CoveredByHair']=int((arm & alpha(cels[6])).sum())
                        assert not any(np.any(color(native,c)[74:]) for c in ('fcd8b7','fcc09a','fde4c7'))
                assert len({sha256(a.tobytes()).hexdigest() for a in seq})==4
            save_sheet(seq,OUT/f'{stem}.png')
            save_gif(seq,OUT/f'{stem}.gif')
            shutil.copyfile(OUT/f'{stem}.png',PUBLIC/f'{stem}.png')
        save_sheet(nohair,PUBLIC/f'uncovered-{direction}.png')
        report['frames'][direction]=values
    assert all(report['frames'][d+'e']==report['frames'][d+'w'] for d in ('s','n'))
    report['checks']=['original SHA-256','manual NE lock','Pixelorama RGBA cels / locked base / hidden reference',
                      '1-component silhouettes','palette and binary alpha','contact rows and anchors',
                      'integer head and hair shifts','mirrored layers','lossless PNG sheets and decoded GIF frames']
    (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    view={'frames':spec['frames'],'coverage':report['frames'],'r1':{'frames':load(R1/'frames.json')['frames'],'coverage':load(R1/'verification.json')['frames']}}
    for file in (R1/'public').glob('*.png'):
        if file.name.startswith(('test-','base-','uncovered-')): shutil.copyfile(file,PUBLIC/('r1-'+file.name))
    (PUBLIC/'data.js').write_text('window.walk128 = '+json.dumps(view,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
    return spec,report

def torso_plate(spec):
    # The two revisions use identical crop coordinates and an integer display scale.
    sheet=Image.new('RGB',(1620,1176),'#edf2f1')
    draw=ImageDraw.Draw(sheet)
    def put(x,y,s,n=18,fill='#194747',align='lm'):
        draw.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf',n),fill=fill,anchor=align)
    draw.rectangle((0,0,1619,73),fill='#163f44')
    put(30,35,'어깨와 골반 연결부  /  R2',25,'white')
    put(1590,35,'같은 컷 · 5배 확대     |     96px 원본   /   128px R1   /   128px R2',17,'#dcf1ed','rm')
    for j,d in enumerate(['se','ne']):
        for n,f in enumerate(spec['frames'][d]):
            x=20+n%2*800
            y=93+(j*2+n//2)*269
            draw.rounded_rectangle((x,y,x+780,y+250),radius=13,fill='white',outline='#cfdfdd')
            put(x+16,y+23,d.upper()+' 0'+str(n+1),16)
            for k,(file,caption) in enumerate(zip([ART/f['source'],R1/f'base-{d}-{n+1}.png',OUT/f'base-{d}-{n+1}.png'],['96px 원본','R1','R2'])):
                cx=x+135+255*k
                put(cx,y+24,caption,16,'#145d55' if k==2 else '#55676e','mm')
                left,top=((26,44) if d=='se' else (25,40)) if k==0 else ((41,62) if d=='se' else (42,65))
                im=read(file).crop((left,top,left+48,top+38)).resize((240,190),Image.Resampling.NEAREST)
                sheet.paste(im,(cx-120,y+45),im)
                if k: draw.line((cx-128,y+20,cx-128,y+229),fill='#e1e9ea')
    sheet.save(OUT/'torso-comparison.png')
    shutil.copyfile(OUT/'torso-comparison.png',PUBLIC/'torso-comparison.png')
    return sheet

def comparison(spec):
    # Assemble the saved frames on an index sheet. Only the whole plate uses 2× display.
    page=Image.new('RGB',(1320,1320),'#edf2f1')
    draw=ImageDraw.Draw(page)
    def font(n,bold=False):
        return ImageFont.truetype('C:/Windows/Fonts/malgun'+('bd' if bold else '')+'.ttf',n)
    def label(p,s,size,fill='#1b393e',bold=False,anchor='la'):
        draw.text(p,s,font=font(size,bold),fill=fill,anchor=anchor)
    draw.rectangle((0,0,1319,85),fill='#163f44')
    label((30,25),'걷기 자세 비교   /   128px 베이스 R2',25,'white',True)
    label((1286,42),'같은 컷 · 2배 표시     |     캐릭터 기준',17,'#e9f4f1',False,'rm')
    for j,d in enumerate(('se','ne')):
        for n,f in enumerate(spec['frames'][d]):
            x,y=22+n%2*646,105+(j*2+n//2)*295
            draw.rounded_rectangle((x,y,x+630,y+280),radius=14,fill='#ffffff',outline='#d5e0df')
            label((x+16,y+13),d.upper()+' 0'+str(n+1),16,'#216362',True)
            for offset,s in [(124,'96px 원본'),(309,'128px 맨몸'),(504,'128px 시험 옷')]:
                label((x+offset,y+24),s,15,'#425e60',True,'mm')
            line=y+254
            for start in range(x+12,x+614,9):
                draw.line((start,line,start+4,line),fill='#afc4c1')
            for index,(cx,path) in enumerate([(124,ART/f['source']),(309,OUT/f'base-{d}-{n+1}.png'),
                                                  (504,OUT/f'test-{d}-{n+1}.png')]):
                frame=read(path)
                # One scale and one fixed baseline per direction. Do not trim or align per frame.
                anchor=(89 if d=='se' else 91) if index==0 else 115
                tile=frame.resize((frame.width*2,frame.height*2),Image.Resampling.NEAREST)
                page.paste(tile,(x+cx-frame.width,line-anchor*2),tile)
    label((24,1294),'기준선은 각 방향 첫 컷의 발바닥 최하단입니다.',15,'#35575b',False,'lm')
    for xpos,title,fill in [(1020,'왼팔 · 왼다리','#ee3c51'),(1164,'오른팔 · 오른다리','#2479ec')]:
        draw.rectangle((xpos,1287,xpos+12,1299),fill=fill)
        label((xpos+20,1293),title,14,'#35575b',False,'lm')
    detail=torso_plate(spec)
    combined=Image.new('RGB',(1620,2496),'#edf2f1')
    combined.paste(page,(150,0))
    combined.paste(detail,(0,1320))
    combined.save(OUT/'comparison.png')
    shutil.copyfile(OUT/'comparison.png',PUBLIC/'comparison.png')

def archive():
    files=[f for f in OUT.iterdir() if f.suffix in {'.md','.pxo','.png','.gif','.json'}]
    files+=[f for f in (OUT/'source').iterdir() if f.suffix in {'.py','.gd','.json','.mjs','.pixels'}]
    files.extend(f for f in R1.rglob('*') if f.is_file())
    dest=PUBLIC/'walk-128-r2.zip'
    with ZipFile(dest,'w',ZIP_DEFLATED) as z:
        for f in sorted(files):
            z.write(f,f.relative_to(OUT).as_posix())
    with ZipFile(dest) as z:
        assert z.testzip() is None
        for f in files: assert z.read(f.relative_to(OUT).as_posix())==f.read_bytes()
    print('Archive',len(files),'files')

if __name__=='__main__':
    spec,report=check()
    comparison(spec)
    archive()
    print('Verified protected files',report['preservedCount'])
