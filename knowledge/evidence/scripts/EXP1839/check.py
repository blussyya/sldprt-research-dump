from collections import Counter
import json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1])
B=json.loads(lzma.open(p/'EXP1776/proof.ndjson.xz').readline())
P=json.load(open(p/'EXP1831/proof.json'))['original']['frames']
R={r['h']:r for r in json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows'] if r['group']=='original'}
targets={}
for h,i,j,d,rows in P:
    for n,form,tests in rows:
        if form==9 and any(q['clamped'] for q in tests):
            k='form9Ruling'
        elif form==11 and any(q.get('nonzeroTranslation') and q['clamped'] for q in tests):
            k='form11Translation'
        else:continue
        targets[h,i,j,d,n]=k
assert Counter(targets.values())=={'form9Ruling':28,'form11Translation':313}
C=Counter();out=[]
for a,b in zip(json.load(sys.stdin),B,strict=True):
    key=tuple(a[k] for k in ('h','stream','frame','expandedDigest'))
    for q in a['associations']:
        owner,hooks,reg,raw=q.pop('witness')
        group=targets.pop((*key,q['nurbs']),None)
        if group is None:continue
        chosen=R[key[0]]
        assert chosen['code']==a['code']
        selected=chosen['sel']['selected']
        scope='unresolvedConfig' if selected is None else 'selectedConfig' if selected==a['config'] else 'siblingConfig'
        vals={r[2] for r in raw}
        member='ownerRefusal' if owner is None else 'unmarked' if not raw else 'member1' if vals=={1} else 'member0' if vals=={0} else 'ambiguous'
        mode='localOnlyBaseline' if chosen['primaryFaces']==0 else 'primaryAlsoPresent'
        C[group,scope,member,mode]+=1
        out.append([*key,a['code'],a['config'],selected,chosen['sel']['why'],mode,group,q['nurbs'],q['surface'],q['face'],owner,hooks,reg,raw,member])
    assert a==b
assert not targets and len(out)==341
print(json.dumps(dict(rows=out,counts=[[*k,n] for k,n in sorted(C.items())]),separators=(',',':')))
