"""Keep relative wrapper words where the short and literal counts agree."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

a,b,previous=map(Path,sys.argv[1:])
out=defaultdict(list)
prior=json.load(lzma.open(previous))
rows={(h,i):(ranges) for h,i,j,ranges in prior['delta'] if j is None}
for root in (a,b):
    group=json.loads(root.read_text())
    changes=Counter()
    for r in group:
        assert r['matches'] and r['guardCount']==len(r['wrappers'])==4
        expected=r['allocation'][:-1]
        assert r['shifts']['0']==expected
        assert [-x for x in r['differences']]!=expected
        assert all(r['shifts'][str(shift)]!=expected for shift in (-4,-2,2,4))
        literal=r['literalDeclarations']
        if literal:
            assert r['file'].startswith('ca465363') and r['start']==251616
            assert literal==[[0,251015,251062,0x8da5]]
            assert r['shortOnly']==[9,11,11,11] and r['allocation']==[12,11,11,11]
        if root!=a:continue
        h,i=r['file'][:8],r['stream']
        bit=''
        for start in r['rowStarts']:
            u=start+r['width']-64;z=u+2
            candidates=[l for x,y,l,*_ in rows[h,i] if x<=u<z<=y]
            if candidates:
                old,=candidates
                assert old=='releaseBodyList.rowTailUnknown'
            else:
                assert h=='41b71219' and i==9 and r['start']==134102
                changes['preservedLocalNamedWrapper']+=2
                continue
            out[h,i].append([u,z,'releaseBodyList.relativeWrapperWordLE16',1656,old])
            changes[old]+=2
    if root==a:
        Original=group
        old_labels=changes
    else:
        Net=group
assert len(Original)==10 and len(Net)==4 and sum(old_labels.values())==80
d=[[h,i,None,sorted(v)] for (h,i),v in sorted(out.items())]
print(json.dumps(dict(original=Original,net=Net,old=old_labels,delta=d),sort_keys=True,separators=(',',':')))
