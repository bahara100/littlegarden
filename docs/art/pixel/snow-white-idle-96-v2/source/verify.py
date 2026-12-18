"""Verify character art without writing sprites. Pass --reports to refresh review metadata."""
import json
import subprocess
import sys
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
ROOT = ART.parents[2]
SPRITES = ROOT / 'apps/client/public/sprites'
MODES = ('idle', 'walk', 'sit')
MIRROR = {'se': 'sw', 'ne': 'nw'}
LOCK = HERE / 'protected.json'
# Only Snow White's own game art is locked (2026-12-19). The snapshots in protected.json and
# walk/source/before-se2.json also hold every other character's sprites, so any later change to another
# friend (Anis and Neon's eye catchlights) stopped this check; those entries are now skipped.
SNOW_SPRITES = 'apps/client/public/sprites/snow-white/'
# The game's front (SE) PNGs are V2 plus a white catchlight in the left eye (user, 2026-12-19).
EYELIGHT = ART / 'snow-white-eyelight-96-v1'

def folder(m, version='96-v2'):
    return ART / f'snow-white-{m}-{version}'

def inventory():
    paths = [SPRITES / 'snow-white'] + [folder(m, v) for m in MODES for v in ('v1','96-v1')]
    return {f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest()
            for path in paths for f in sorted(path.rglob('*')) if f.is_file()}

def load(p):
    return np.asarray(Image.open(p).convert('RGBA'))

def cels(m, d, version, archive=False):
    path=folder(m,'96-'+version)/f'snow-white-{m}-96-{d}-{version}.pxo'
    if archive:
        locks=json.loads((HERE/'before-cleanup.json').read_text(encoding='utf8'))['motion_sha256']
        snapshot=HERE/'before-motion'/path.name
        assert sha256(snapshot.read_bytes()).hexdigest()==locks[path.relative_to(ROOT).as_posix()]
        path=snapshot
    with ZipFile(path) as z:
        meta = json.loads(z.read('data.json'))
        assert (meta['size_x'], meta['size_y'], meta['fps']) == (128, 128, 6)
        assert len(meta['layers']) == 3 and len(meta['frames']) == (4 if m=='walk' else 1)
        assert meta['layers'][0]['locked'] and not meta['layers'][0]['visible']
        assert all(ly['visible'] for ly in meta['layers'][1:])
        assert all(f['duration']==1.0 for f in meta['frames'])
        return [[np.frombuffer(z.read(f'image_data/frames/{f+1}/layer_{i+1}'),dtype=np.uint8)
                 .reshape(128,128,4) for i in range(3)] for f in range(len(meta['frames']))]

def compose(body, head):
    return np.where(head[:,:,3:] != 0, head, body)

if __name__ == '__main__' and sys.argv[1:] == ['freeze']:
    data = inventory()
    with LOCK.open('x',encoding='utf8') as out:
        json.dump(data, out, indent=1)
    print('SHA256 snapshot',len(data),'game sprites',sum(k.startswith('apps/') for k in data))
    raise SystemExit

def assert_panel(actual, ref, scale):
    # Rendered review panels must match the sprite pixel-for-pixel, including the backdrop.
    expected = np.where(ref[:,:,3:] == 255,ref[:,:,:3],(209,221,230))
    expected = expected.repeat(scale,0).repeat(scale,1)
    assert np.array_equal(actual[:,:,:3],expected), ('review mismatch', int((actual[:,:,:3]!=expected).sum()))

def check_boards(d):
    board = load(folder('walk')/f'comparison-{d}.png')
    for r, m in enumerate(('idle','walk','walk','walk','walk','sit')):
        n = r-1 if m=='walk' else 0
        for v, ver in enumerate(('v1','96-v1','96-v2')):
            b = load(folder(m,ver)/f'{m}-{d}.png')[:,n*128:(n+1)*128]
            x,y = 88+432*v,136+288*r
            assert_panel(board[y+76:y+204,x+3:x+95], b[:,16:108], 1)
            assert_panel(board[y+5:y+275,x+102:x+422], b[64:118,27:91], 5)
    return {m:check_gif(m,d) for m in ('walk','sit')}

def check_gif(m,d):
    gif = Image.open(folder(m)/f'{m}-{d}.gif')
    assert gif.n_frames==(4 if m=='walk' else 1) and gif.info['loop']==0
    times=[]
    for n in range(gif.n_frames):
        gif.seek(n)
        times.append(gif.info['duration'])
        frame = np.array(gif.convert('RGB'))
        for v,ver in enumerate(('v1','96-v1','96-v2','base')):
            if ver=='base':
                ref=cels(m,d,'v2')[n][0]
            else:
                ref=load(folder(m,ver)/f'{m}-{d}.png')[:,n*128:(n+1)*128]
            x=56+180*v
            assert_panel(frame[48:166,x+46:x+128],ref[4:122,20:102],1)
            assert_panel(frame[170:416,x+5:x+169],ref[2:125,20:102],2)
    assert times==([170,160,170,170] if m=='walk' else [170])
    return times

def isolated(a, truncate=True):
    # Include a center only when all nine samples belong to the body.
    rgb=a[:,:,:3].astype(np.int32)
    light=rgb @ np.array([299,587,114])
    if truncate:
        light=light//1000*1000
    offsets=[(dy,dx) for dy in (-1,0,1) for dx in (-1,0,1) if dx or dy]
    inner=a[:,:,3]==255
    unique=np.ones(inner.shape, dtype=bool)
    neighbors=[]
    for offset in offsets:
        near=np.roll(a,offset,axis=(0,1))
        inner &= near[:,:,3]==255
        unique &= np.any(near[:,:,:3]!=rgb,axis=2)
        neighbors.append(np.roll(light,offset,axis=(0,1)))
    inner[[0,-1],:]=False
    inner[:,[0,-1]]=False
    diff=np.abs(light-np.median(neighbors,axis=0))
    mask=inner & unique & (diff>45000)
    n,total=int(mask.sum()),int(inner.sum())
    return {'count':n, 'eligible':total, 'percent':round(100*n/total,2)},mask

def inspect_cleanup(d,q,inks,body,head,frame,lock):
    # Replay the old symbol in each run for hash verification only, without exporting an image.
    old_body,old_head=body.copy(),head.copy()
    changes=set()
    parts={}
    for part,rows in q['idle_cleanup'][d].items():
        count=0
        for x0,y,before,after in rows:
            assert len(before)==len(after)
            for i,(left,right) in enumerate(zip(before,after)):
                x=x0+i
                assert (x,y) not in changes and left!=right
                changes.add((x,y))
                owner=old_head if head[y,x,3] else old_body
                if owner is old_head:
                    assert d=='se' and 50<=x<=54 and 78<=y<=82
                assert owner[y,x,3]==255 and tuple(owner[y,x,:3])==inks[right]
                assert all(frame[Y,X,3] for X,Y in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)])
                owner[y,x,:3]=inks[left]
                count+=1
        parts[part]=count
    prior=compose(old_body,old_head)
    for name,raw in [('body',old_body),('head',old_head),('idle',prior)]:
        assert sha256(raw.tobytes()).hexdigest()==lock['idle_rgba_sha256'][d][name]
    assert np.array_equal(prior[:,:,3],frame[:,:,3])
    yy,xx=np.where(np.any(frame!=prior,axis=2))
    assert set(zip(xx,yy))==changes
    if d=='se':
        sit=load(folder('sit')/'sit-se.png')
        assert np.array_equal(frame[78:83,54:59],sit[77:82,54:59])
        assert len(set(map(tuple,frame[78:83,50:54,:3].reshape(-1,3))))==3
    layers={'original_128':load(folder('idle','v1')/f'body-{d}.png'),
            'approved_96':load(folder('idle','96-v1')/f'body-{d}.png'),
            'previous_v2':old_body,'current_v2':body}
    stats={key:isolated(a)[0] for key,a in layers.items()}
    exact={key:isolated(a,False)[0] for key,a in layers.items()}
    limit=15.2 if d=='se' else 10.4
    for measurement in (stats,exact):
        assert measurement['current_v2']['percent']<=limit
    assert stats['current_v2']['eligible']==stats['previous_v2']['eligible']
    counts={'changed_rgba':len(changes),'body':int(np.any(old_body!=body,axis=2).sum()),
            'head':int(np.any(old_head!=head,axis=2).sum()),'alpha_changes':0,
            'changes_by_area':parts, 'isolated_integer_luma':stats,'isolated_full_luma':exact}
    return old_body,old_head,prior,counts

def inspect_motion(m,d,f,prior,current,approved,q,inks):
    k=f'{m}-{d}-{f+1}'
    guide,body,head=current
    g0,b0,h0=prior
    assert np.array_equal(guide,g0) and np.array_equal(head,h0)
    assert np.array_equal(body[:,:,3],b0[:,:,3])
    a0=compose(b0,h0)
    a=compose(body,head)
    assert np.array_equal(a[:,:,3],a0[:,:,3])
    assert np.array_equal(a[:70],a0[:70])
    for x,y,s in q['arm_fill'].get(k,[]):
        assert np.array_equal(body[y,x:x+len(s)],b0[y,x:x+len(s)])
    if k in q['placements']:
        x,y=q['placements'][k]
        assert np.array_equal(a[y:y+3,x:x+3],a0[y:y+3,x:x+3])
    if m=='sit':
        x=58 if d=='se' else 59
        assert np.array_equal(a[97,x],a0[97,x])
    rows=q['motion_detail'][k]
    assert set(rows)=={'plates','gloves','armor','wrap','boots'}
    changes=set()
    parts={}
    rects={}
    for part,runs in rows.items():
        pts=[]
        for x0,y,before,after in runs:
            assert len(before)==len(after)
            for i,(left,right) in enumerate(zip(before,after)):
                x=x0+i
                assert left!=right and (x,y) not in changes
                assert b0[y,x,3]==255 and not head[y,x,3]
                assert all(a0[Y,X,3] for X,Y in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)])
                assert tuple(b0[y,x,:3])==inks[left] and tuple(body[y,x,:3])==inks[right]
                assert left not in 'MNOPQR'
                if part!='wrap':
                    assert left not in 'stuvwxyzIJKL'
                if part=='wrap':
                    assert (x<=68 if d=='se' else x>=63)
                changes.add((x,y))
                pts.append((x,y))
        assert pts
        parts[part]=len(pts)
        xs,ys=zip(*pts)
        rects[part]=[min(xs),min(ys),max(xs),max(ys)]
    for first,second in [(b0,body),(a0,a)]:
        yy,xx=np.where(np.any(first!=second,axis=2))
        assert set(zip(xx,yy))==changes
    rates={name:isolated(img)[0] for name,img in [('approved_v1',approved),('previous_v2',b0),('final_v2',body)]}
    lim,res=rates['approved_v1'],rates['final_v2']
    assert res['count']*lim['eligible']<=lim['count']*res['eligible'],(k,rates)
    return {'changed':len(changes),'parts':parts,'bounds':rects,'isolated':rates,
            'alpha_changes':0,'head_changes':0,'outside_recipe':0}

def inspect_se2(current, approved, rules, inks, lock):
    """Undo only the leg pass in memory so all earlier V2 checks still run unchanged."""
    guide, body, head = current
    assert (rules['frame'], rules['layer'], rules['transparent']) == ('walk-se-2', 2, '.')
    assert rules['offset']==[16,24] and rules['guide']=='garden-body-walk-se-v20/frame-2.png'
    assert np.array_equal(load(ART/rules['guide']), guide[24:120,16:112])
    assert sha256(guide).hexdigest()==lock['base_rgba']
    rgba={c:(*rgb,255) for c,rgb in inks.items()}
    rgba['.']=(0,0,0,0)
    old=body.copy()
    touched=set()
    for x,y,before,after in rules['rows']:
        assert len(before)==len(after) and 94<=y<=113 and 57<=x<x+len(after)<=76
        for i,(src,dst) in enumerate(zip(before,after)):
            p=(y,x+i)
            assert p not in touched and not head[p][3] and tuple(body[p])==rgba[dst]
            touched.add(p)
            old[p]=rgba[src]
    assert sha256(old).hexdigest()==lock['body_rgba']
    region=np.s_[94:114,57:76,3]
    assert np.array_equal(body[region],guide[region])
    for cols,field in [(slice(57,63),'right_lifted_y'),(slice(67,76),'left_support_y')]:
        for pic in [guide,body]:
            assert np.where(pic[:,cols,3])[0].max()==rules[field]
    # Character right (near) wraps match SE4. The divider follows the guide around the knee.
    fourth=cels('walk','se','v2')[3][1]
    assert np.array_equal(body[95:98,62:69],fourth[95:98,61:68])
    for y,x in enumerate([71,71,71,70,70,69,67,66,66,66,66,66,65,64],94):
        assert guide[y,x,0]<=150 and tuple(body[y,x]) in (rgba['*'],rgba['0'])
    for y,x in enumerate([72,72,72,71,71,70,70,70],94):
        assert tuple(body[y,x]) in [rgba[c] for c in 'vwx']
    for y,x in enumerate([61,62,62,63],97):
        assert tuple(body[y,x])==rgba['v'] and tuple(body[y,x-1]) in [rgba[c] for c in '1236']
    assert set(map(tuple,body.reshape(-1,4)))<=set(map(tuple,old.reshape(-1,4)))
    delta=body[:,:,3].astype(int)-old[:,:,3]
    stats=isolated(body)[0]
    limit=isolated(approved)[0]
    assert stats['count']*limit['eligible']<=limit['count']*stats['eligible']
    assert stats['count']*1000<=112*stats['eligible']
    return (guide,old,head), {
        'changed_rgba':int(np.any(body!=old,axis=2).sum()),
        'alpha_added':int((delta>0).sum()),'alpha_removed':int((delta<0).sum()),
        'alpha_changes':int(np.count_nonzero(delta)), 'base_alpha_mismatches':0,
        'bounds':[57,94,75,113], 'right_lifted_y':rules['right_lifted_y'],
        'left_support_y':rules['left_support_y'], 'isolated':stats, 'approved_v1':limit}

def inspect_connections(key, current, rules, inks):
    """Check the current cells first, then recover the input of this pass in memory."""
    guide, body, head = current
    old = body.copy()
    rgba = {c:(*v,255) for c,v in inks.items()}
    rgba['.'] = (0,0,0,0)
    seen = set()
    for x,y,before,after in rules['rows']:
        assert len(before) == len(after) > 0
        for i,(src,dst) in enumerate(zip(before,after)):
            p = y,x+i
            assert p not in seen and not head[p][3] and tuple(body[p]) == rgba[dst], (key,p)
            old[p] = rgba[src]
            seen.add(p)
    assert sha256(old).hexdigest() == rules['before_rgba']
    assert set(map(tuple,body.reshape(-1,4))) <= set(map(tuple,old.reshape(-1,4)))
    yy,xx = np.where(np.any(body!=old,axis=2))
    delta = body[:,:,3].astype(int)-old[:,:,3]
    stats = isolated(body)[0]
    info = {'restored_rgba':sha256(old).hexdigest(), 'changed_rgba':len(xx),
            'bounds':list(map(int,(xx.min(),yy.min(),xx.max(),yy.max()))),
            'alpha_added':int((delta>0).sum()), 'alpha_removed':int((delta<0).sum()), 'isolated':stats}
    if key == 'walk-se-2':
        previous=old.copy()
        for x,y,src,dst in rules['previous_rows']:
            assert np.array_equal(previous[y,x:x+len(src)],[rgba[c] for c in src])
            previous[y,x:x+len(dst)]=[rgba[c] for c in dst]
        assert sha256(previous).hexdigest()==rules['previous_rgba']
        preview=previous.copy()
        preview[93:99,72]=rgba['*']
        preview[93:99,73:75]=rgba['.']
        dy,dx=np.where(np.any(preview!=body,axis=2))
        assert set(zip(dx,dy))=={(71,y) for y in range(94,97)}
        assert np.array_equal(body[94:97,71],[rgba[c] for c in 'utu'])
        assert np.array_equal(body[99:],previous[99:])
        assert np.where(body[:,67:76,3])[0].max() == 112
        assert np.where(body[:,:63,3])[0].max() == 107
        assert stats['count']*10000 <= 1120*stats['eligible']
        info.update(left_support_y=112,right_lifted_y=107,outer_x_y93_to_98=72,
                    changed_from_previous=int(np.any(body!=previous,axis=2).sum()),
                    changed_from_preview=len(dx))
        panel = 'se2-before-after-10x.png'
        left = 50
        panels = [compose(pic,head) for pic in (previous,preview,body)]
    else:
        assert key == 'walk-ne-4'
        assert rules['guide']=='garden-body-walk-ne-v8/frame-4.png' and rules['offset']==[16,24]
        assert np.array_equal(guide[24:120,16:112],load(ART/rules['guide']))
        assert np.all((yy>=92)&(yy<=113)&(xx>=55)&(xx<=76))
        # Preserve the wrap, including the stripe ends. Below the knees the
        # folded right boot occludes the left shin, as on the locked guide.
        for y,x in enumerate([65,67,68,69],93):
            assert np.array_equal(body[y,x:74],old[y,x:74])
        assert np.array_equal(body[98:115,:,3],guide[98:115,:,3])
        assert np.array_equal(body[99:105,58:65],old[99:105,58:65])
        for x,y in [(69,96),(68,97),(67,98)]:
            assert tuple(body[y,x])==rgba['w']
        assert (rules['right_lifted_y'],rules['left_support_y'])==(108,113)
        assert all(tuple(p)==rgba['*'] for p in body[108,60:65])
        # Toe highlights of the support boot move six columns left, no vertical shift.
        assert np.array_equal(body[109:111,63:71],old[109:111,69:77])
        assert np.where(body[:,:,3])[0].max()==113
        assert np.flatnonzero(body[113,:,3]).tolist()==list(range(60,67))
        assert stats['count']*10000 <= 944*stats['eligible']
        info.update(right_lifted_y=108,left_support_y=113,guide_alpha_mismatches_y98_to_114=0)
        panel = 'ne4-before-after-base-10x.png'
        left = 48
        panels = [compose(old,head),compose(body,head),guide]
    board = load(folder('walk')/panel)
    for x,pic in zip((20,356,692),panels):
        assert_panel(board[100:400,x:x+320],pic[87:117,left:left+32],10)
    return (guide,old,head),info

def check_leg_panels():
    walk=folder('walk')
    guide,body,head=cels('walk','se','v2')[1]
    new=compose(body,head)
    fourth=load(walk/'walk-se-4.png')
    joints=load(walk/'se2-joints-5x.png')
    overlay=load(walk/'se2-overlay-10x.png')
    for x,pic in [(20,new),(356,fourth),(692,guide)]:
        assert_panel(joints[100:370,x:x+320],pic[64:118,32:96],5)
    for x,pic in [(20,guide),(692,new)]:
        assert_panel(overlay[100:400,x:x+320],pic[87:117,50:82],10)

def check_cycle(inks):
    # Local anchors on the moving gloves and bandage, in frame order, including the 4->1 seam.
    tracks={
        'se':{'near_glove':[(51,91),(51,90),(54,86),(51,90)],
              'far_glove':[(78,87),(79,86),(78,91),(78,85)],
              'wrap':[(58,99),(63,96),(62,96),(62,96)]},
        'ne':{'near_glove':[(77,86),(77,84),(76,84),(77,83)],
              'wrap':[(68,94),(67,93),(67,92),(68,94)]}}
    for d,track in tracks.items():
        raw=cels('walk',d,'v2')
        for f in range(4):
            b=raw[f][1]
            if d=='se':
                y=78-f%2
                assert np.array_equal(b[y:y+9,63:75],raw[0][1][78:87,63:75])
            for name,pts in track.items():
                x,y=pts[f]
                allowed='CDm' if name=='wrap' else '8'
                for p in b[y,x:x+2,:3]:
                    assert tuple(p) in [inks[s] for s in allowed],(d,f+1,name,x,y)
    return tracks

def check_sheets():
    for m in ('walk','sit'):
        dirs=[load(folder(m)/f'{m}-{d}.png') for d in ('se','sw','ne','nw')]
        expected=np.vstack(dirs) if m=='walk' else np.vstack((np.hstack(dirs[:2]),np.hstack(dirs[2:])))
        assert np.array_equal(expected,load(folder(m)/f'{m}-four.png'))

def playback():
    # Decode the two finished review GIFs on the same clock, including two loop boundaries.
    root=folder('walk')
    args=['ffmpeg','-v','error']
    for d in MIRROR:
        args+=['-re','-stream_loop','2','-ignore_loop','1','-i',str(root/f'walk-{d}.gif')]
    args+=['-filter_complex','[0:v][1:v]vstack=inputs=2:shortest=1[play]','-map','[play]',
           '-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    buf=subprocess.check_output(args,timeout=40)
    frames=np.frombuffer(buf,dtype=np.uint8).reshape(12,852,784,3)
    assert np.array_equal(frames[:4],frames[4:8]) and np.array_equal(frames[:4],frames[8:])
    assert len({sha256(f.tobytes()).hexdigest() for f in frames})==4
    for i,frame in enumerate(frames):
        for j,d in enumerate(MIRROR):
            src=load(root/f'walk-{d}-{1+i%4}.png')
            tile=frame[426*j:426*(j+1)]
            assert_panel(tile[48:166,462:544],src[4:122,20:102],1)
            assert_panel(tile[170:416,421:585],src[2:125,20:102],2)
    return {'fps':6, 'cycles':3, 'loop_transitions':2,'scales':[1,2],'directions':list(MIRROR)}

def check():
    protected={k:v for k,v in json.loads(LOCK.read_text(encoding='utf8')).items()
               if not k.startswith('apps/') or k.startswith(SNOW_SPRITES)}
    se2_lock=json.loads((folder('walk')/'source/before-se2.json').read_text(encoding='utf8'))
    # These eight outputs now depend on NE4. Check their content against the
    # corrected cel, original body hash, mirrors, panels and playback below.
    replaced_ne = {'comparison-ne.png','snow-white-walk-96-ne-v2.pxo','walk-ne-4.png',
                   'walk-nw-4.png','walk-ne.gif','walk-ne.png','walk-nw.png','layers/body-walk-ne-4.png'}
    replaced_ne = {(folder('walk')/p).relative_to(ROOT).as_posix() for p in replaced_ne}
    assert replaced_ne <= se2_lock['files'].keys()
    for name,digest in se2_lock['files'].items():
        if name in replaced_ne:
            continue
        # READMEs keep recording later steps (approval, game apply); the art itself stays locked.
        if name.endswith('/README.md'):
            continue
        if name.startswith('apps/') and not name.startswith(SNOW_SPRITES):
            continue
        assert sha256((ROOT/name).read_bytes()).hexdigest()==digest, name
        if name.startswith('apps/'):
            assert name not in protected
            protected[name]=digest
    # Game apply (2026-12-19): the game moved from sprites/snow-white/v2 (96 V1 copies) to v3,
    # exact copies of the approved 96 V2 PNGs from tools/art/sync-snow-white-runtime.py.
    game=SPRITES/'snow-white'
    for name in [k for k in protected if k.startswith((game/'v2').relative_to(ROOT).as_posix()+'/')]:
        del protected[name]
    manifest=json.loads((game/'v3/manifest.json').read_text(encoding='utf8'))
    assert sorted(manifest['files'])==sorted(f'{m}-{d}.png' for m in MODES for d in MIRROR)
    eyelight=json.loads((EYELIGHT/'eyelight.json').read_text(encoding='utf8'))
    for name,info in manifest['files'].items():
        v2=folder(name.split('-')[0])/name
        src=EYELIGHT/name if name.endswith('-se.png') else v2
        assert info['source']==src.relative_to(ROOT).as_posix(), name
        assert (game/'v3'/name).read_bytes()==(ROOT/info['source']).read_bytes(), name
        if src!=v2:
            # the eyelight copy is V2 with exactly the listed white dots
            a,b=load(v2),load(src)
            ys,xs=np.nonzero((a!=b).any(2))
            assert sorted(zip(xs.tolist(),ys.tolist()))==sorted(map(tuple,eyelight['files'][name]['dots'])), name
            assert all(b[y,x,:3].tobytes().hex()==eyelight['white'] for x,y in zip(xs,ys)), name
    protected.update({f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest()
                      for f in sorted((game/'v3').iterdir())})
    assert protected==inventory(), 'Protected inputs changed'
    q=json.loads((HERE/'recipe.json').read_text(encoding='utf8'))
    pal=json.loads((folder('idle','v1')/'palette.json').read_text(encoding='utf8'))
    inks={k:tuple(bytes.fromhex(v[1:])) for k,v in zip(q['codes'],pal)}
    totals={'sha256_files':len(protected),'sprites':sum(k.startswith('apps/') for k in protected),
            'frames':{},'review_ms':{}}
    lock=json.loads((HERE/'before-cleanup.json').read_text(encoding='utf8'))
    locked=json.loads((HERE/'approved-idle.json').read_text(encoding='utf8'))
    assert len(locked)==12 and all(sha256((ROOT/f).read_bytes()).hexdigest()==v for f,v in locked.items())
    totals['idle_sha256_files']=len(locked)
    totals['motion_detail']={}
    totals['walk_leg_connections']={}
    assert set(q['walk_leg_connections'])=={'walk-se-2','walk-ne-4'}
    rollback=q['walk_leg_rollback']
    assert rollback['restored_rows']=={'walk-se-2':20,'walk-ne-4':11}
    assert rollback['restored_rgba']=={k:v['before_rgba'] for k,v in q['walk_leg_connections'].items()}
    totals['idle_cleanup']={
        'badge_matches_sit_5x5':True,'sleeve_tones':3}
    used=set()
    for m in MODES:
        out=folder(m)
        for d,mirror in MIRROR.items():
            v1=cels(m,d,'v1')
            v2=cels(m,d,'v2')
            if m!='idle': prior=cels(m,d,'v2',archive=True)
            old=load(folder(m,'96-v1')/f'{m}-{d}.png')
            sheet=load(out/f'{m}-{d}.png')
            mirrored=load(out/f'{m}-{mirror}.png')
            assert sheet.shape==old.shape==mirrored.shape==(128,128*len(v1),4)
            for f,((base,b,h),(guide,body,head)) in enumerate(zip(v1,v2)):
                key=f'{m}-{d}-{f+1}'
                frame=sheet[:,128*f:128*(f+1)]
                orig=old[:,128*f:128*(f+1)]
                assert np.array_equal(guide,base) and np.array_equal(compose(b,h),orig)
                assert np.array_equal(compose(body,head),frame)
                assert np.array_equal(mirrored[:,128*f:128*(f+1)],frame[:,::-1])
                extra=q['arm_fill'].get(key,[])
                fill={(x+i,y) for x,y,row in extra for i in range(len(row))}
                stage3=v2[f]
                if key in q['walk_leg_connections']:
                    stage3,info=inspect_connections(key,stage3,q['walk_leg_connections'][key],inks)
                    totals['walk_leg_connections'][key]=info
                if key=='walk-se-2':
                    stage3,totals['walk_se2_legs']=inspect_se2(stage3,b,q['walk_se2_legs'],inks,se2_lock)
                yy,xx=np.where(compose(*stage3[1:])[:,:,3]!=orig[:,:,3])
                assert set(zip(xx,yy))==fill
                if key=='walk-se-1':
                    # Revert only the previously transparent holes in memory. Everything
                    # else must match the V2 art shown in the user's comparison.
                    assert len(fill)==36
                    previous = np.where((orig[:,:,3:]==0),orig,compose(*prior[f][1:]))
                    assert sha256(previous.tobytes()).hexdigest()=='127a659307d57296f3b83dba4f81da9bf14da3bd202cabb032d51dc9c675e0a3'
                    assert sha256(head.tobytes()).hexdigest()=='fcaef514cb235638f3d69140ad3d1a6e1d9ad6b1ab296f78f8274828a8d68e21'
                else:
                    assert not fill
                assert set(np.unique(frame[:,:,3]))=={0,255}
                used.update(map(tuple,frame[frame[:,:,3]>0,:3]))
                if m=='walk':
                    assert np.array_equal(load(out/f'{key}.png'),frame)
                    assert np.array_equal(load(out/f'{m}-{mirror}-{f+1}.png'),frame[:,::-1])
                loc,tag=(out,d) if m=='idle' else (out/'layers',key if m=='walk' else f'sit-{d}')
                for name,data in [('body',body),('head',head)]:
                    assert np.array_equal(data,load(loc/f'{name}-{tag}.png'))
                if m=='idle':
                    body,head,frame,summary=inspect_cleanup(d,q,inks,body,head,frame,lock)
                    totals['idle_cleanup'][d]=summary
                    # The original V2 passes below are verified against their own saved SHA.
                else:
                    summary=inspect_motion(m,d,f,prior[f],stage3,b,q,inks)
                    if key in totals['walk_leg_connections']:
                        legs=totals['walk_leg_connections'][key]
                        summary['stage3']={k:summary.pop(k) for k in ('parts','bounds','changed')}
                        summary['isolated']['stage3']=summary['isolated']['final_v2']
                        summary['isolated']['final_v2']=legs['isolated']
                        summary['changed']=int(np.any(prior[f][1]!=body,axis=2).sum())
                        summary['alpha_changes']=int(np.count_nonzero(body[:,:,3]!=prior[f][1][:,:,3]))
                    totals['motion_detail'][key]=summary
                    _,body,head=prior[f]
                    frame=compose(body,head)
                # Verify transfers on the actual before/after cels, independently of the build script.
                moved={(x,y) for x,y in q['moves'].get(key,[])}
                for before,after in [(b,body),(h,head)]:
                    yy,xx=np.where(before[:,:,3]!=after[:,:,3])
                    assert set(zip(xx,yy))==(moved | (fill if after is body else set()))
                for x,y in moved:
                    assert b[y,x,3]==255 and h[y,x,3]==0 and body[y,x,3]==0
                    assert np.array_equal(b[y,x],head[y,x])
                head_deltas=np.any(head!=h,axis=2) & (h[:,:,3]!=0)
                for y,x in zip(*np.where(head_deltas)):
                    assert key=='idle-se-1' and 50<=x<=53 and 78<=y<=82
                groups={'gold':list(q['neutral'].get(key,[]))}
                if key in q['placements']:
                    sx,sy=q['placements'][key]
                    for i,line in enumerate(q['badge']):
                        groups['gold'].append([sx,sy+i,line if d=='se' else line[::-1]])
                if m=='idle': groups.update(q['details'][d])
                if extra: groups['arm_fill']=extra
                edits=set()
                counts={}
                for part,rows in groups.items():
                    counts[part]=0
                    for x0,y,row in rows:
                        for i,c in enumerate(row):
                            if c=='.': continue
                            x=x0+i
                            assert (x,y) not in edits
                            assert tuple(frame[y,x,:3])==inks[c]
                            if part=='arm_fill':
                                assert 48<=x<=54 and 79<=y<=94
                                assert orig[y,x,3]==0 and body[y,x,3]==255 and head[y,x,3]==0
                            else:
                                assert orig[y,x,3]==255
                                assert tuple(orig[y,x,:3]) not in [inks[t] for t in 'stuvwxyzIJ']
                                assert all(orig[Y,X,3] for X,Y in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)])
                            edits.add((x,y))
                            counts[part]+=int(np.any(frame[y,x]!=orig[y,x]))
                changed=np.any(frame!=orig,axis=2)
                assert changed.sum()==sum(counts.values())
                for old_layer,new_layer in ((b,body),(h,head)):
                    assert not (np.any(old_layer!=new_layer,axis=2) & (old_layer[:,:,3]==new_layer[:,:,3]) & ~changed).any()
                # Removing the known color changes leaves the entire V1 composite including the moved points.
                assert np.array_equal(np.where(changed[:,:,None],orig,compose(body,head)),orig)
                if d=='se':
                    target={inks[k] for k in 'NOPQ'}
                    pts={(x,y) for y in range(77,84) for x in range(49,60) if tuple(frame[y,x,:3]) in target}
                    assert pts=={(sx+1,sy),(sx+2,sy+1),(sx,sy+2),(sx+1,sy+2)}, (key,pts)
                stage='before_cleanup_changes' if m=='idle' else 'changes'
                totals['frames'][key]={'transfers':len(moved),stage:counts}
    assert sum(i['transfers'] for i in totals['frames'].values())==41
    assert used.issubset(set(inks.values())) and len(used)<=64
    totals['colors']=len(used)
    for d in MIRROR:
        totals['review_ms'][d]=check_boards(d)
    check_sheets()
    check_leg_panels()
    totals['cycle_anchors']=check_cycle(inks)
    totals['walk_playback']=playback()
    totals['alpha_from_previous_v2']=sum(v['alpha_changes'] for v in totals['motion_detail'].values())
    totals['alpha_from_v1']={'walk-se-1':totals['frames']['walk-se-1']['changes']['arm_fill'],
                             **{k:v['alpha_changes'] for k,v in totals['motion_detail'].items()
                                if v['alpha_changes']}, 'other_source_frames':0}
    totals['motion_changed_pixels']=sum(v['changed'] for v in totals['motion_detail'].values())
    if '--reports' in sys.argv or '--walk-report' in sys.argv:
        for m in (('walk',) if '--walk-report' in sys.argv else MODES):
            if m=='idle':
                result=totals
            else:
                details={k:v for k,v in totals['motion_detail'].items() if k.startswith(m+'-')}
                result={'frames':details,'changed':sum(v['changed'] for v in details.values()),
                        'colors_all_actions':len(used),'alpha_changes':0,'head_changes':0,
                        'idle_sha256_files':len(locked),'protected_sha256_files':len(protected),
                        'frame_ms':{d:totals['review_ms'][d][m] for d in MIRROR},
                        'mirror_verified':True, 'sheets_verified':True}
                if m=='walk':
                    result.update(playback=totals['walk_playback'],tracks=totals['cycle_anchors'],
                                  se1_restored_arm_unchanged=36,previous_se2_legs=totals['walk_se2_legs'],
                                  walk_leg_connections=totals['walk_leg_connections'],
                                  alpha_changes=totals['alpha_from_previous_v2'])
                else:
                    result['seat_unchanged']={'se':[58,97],'ne':[59,97]}
            (folder(m)/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(json.dumps(totals,indent=2))

if __name__=='__main__':
    check()
