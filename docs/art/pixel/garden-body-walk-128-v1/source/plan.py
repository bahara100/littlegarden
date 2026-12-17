"""Use the R1 landmarks, hand boundaries and per-frame R2 joint notes. Does not draw."""
from pathlib import Path
import json
OUT=Path(__file__).resolve().parents[1]
R1=OUT/'before-torso-r2'
# Source pixel masks are restricted to these inclusive rectangles. L, R are character sides.
# The two raised fists nearly touch the neckline. Treat the whole clenched end as protected.
controls={
 'se':[
  (53, [77,76,85,84],[43,81,55,91], '오른팔 소매가 뒤로 기울고 왼팔 소매가 위로 돌아간다. 허리를 왼쪽으로 좁히고 왼발 쪽 바짓단을 먼저 연다.'),
  (55, [74,80,86,88],[45,81,56,92], '양쪽 소매가 아래로 향한다. 허리가 오른쪽으로 옮겨가고 들린 오른무릎 위로 오른쪽 바짓단이 깊게 파인다.'),
  (53, [75,81,87,91],[45,79,55,86], '오른쪽 소매를 짧게 접고 왼쪽 소매를 아래로 늘린다. 왼쪽으로 기운 허리에서 오른 허벅지가 중앙으로 이어진다.'),
  (54, [78,73,84,81],[44,81,55,91], '올라간 왼손 쪽 소매를 세우고 허리를 중앙으로 되돌린다. 왼무릎 방향으로 바짓단을 높게 올린다.')],
 'ne':[
  (56, [49,69,55,76],[78,83,88,91], '접힌 왼팔에 맞춰 소매를 세우고 오른쪽 어깨선을 길게 내린다. 오른쪽으로 기운 허리 아래에서 앞쪽 오른다리 입구를 높인다.'),
  (56, [47,81,56,88],[77,81,85,87], '양팔이 아래로 지나며 소매 끝이 서로 마주 보게 기운다. 허리를 약간 오른쪽에 두고 들린 왼다리 쪽 엉덩이를 올린다.'),
  (56, [44,83,56,91],[79,74,88,83], '굽힌 오른팔 소매는 가로로 돌리고 왼쪽 어깨를 내린다. 허리를 왼쪽으로 비틀고 오른쪽 골반에서 화면 왼쪽으로 나가는 허벅지를 앞에 둔다.'),
  (56, [47,81,56,87],[77,82,86,89], '왼쪽 소매를 2번보다 올리고 오른쪽 소매를 내린다. 허리를 왼쪽에 두고 들린 오른다리 위로 바짓단을 비스듬히 올린다.')]
}
doc=json.loads((R1/'frames.json').read_text(encoding='utf8'))
doc['revision']='R2'
for d,seq in doc['frames'].items():
    t=doc['targets'][d]
    for key in ('collar','tunic','skirt'): t.pop(key,None)
    for f,(x,l,r,reason) in zip(seq,controls[d]):
        y=f['pelvis'][1]
        f['hipSpan']=[x,x+21,y]
        f['pelvis']=[x+11,y]
        f['shoulderSpan']=[*t['shoulder'][:2],t['shoulder'][2]+f['bob']]
        f['protectedHands']=[l,r]
        f['protectFromY']=min(p['knee'][1] for p in f['parts'].values() if 'knee' in p)
        f['torso']=reason
        f['waistSpan']={'se':[[56,73,82],[56,74,83],[55,72,83],[56,73,82]],
                        'ne':[[57,75,83],[58,76,82],[56,74,83],[57,74,82]]}[d][f['frame']-1]
(OUT/'frames.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
