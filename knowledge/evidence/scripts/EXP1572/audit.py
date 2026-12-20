"""Keep the new exact face certificates and verify the earlier baseline."""
from collections import Counter
import hashlib,json,sys
from pathlib import Path

all_parts=json.load(sys.stdin)
prior=sys.argv[1]
before=[]
scopes={}
new_parts=[]
for group in ('original','net'):
    checked=0
    old=0
    new=0
    counts=Counter()
    swaps=Counter()
    tests=Counter()
    for part in all_parts:
        if part['group']!=group:continue
        base={k:v for k,v in part.items()if k!='rows'}
        old_p=[]
        new_p=[]
        for row in part['rows']:
            checked+=1
            old_p.append({k:v for k,v in row.items()if k!='extended'})
            before_state=row['contain']['status']=='strict geometric containment'
            after=row.get('extended')and row['extended']['status']=='strict simple-loop containment'
            if before_state:
                old+=1
                assert after
            elif after:
                new+=1
                C=row['extended']
                counts['concaveOuter']+=C['outerReflex']>0
                counts['collinearOuter']+=C['outerCollinear']>0
                counts['polygonHole']+=C['polygonHoles']>0
                counts['circularOuter']+=C['outer']=='circle'
                for k in ('segmentTests','diskTests','windingTests','simpleTests'):
                    tests[k]+=C[k]
                assert C['swappedOuterControl']!='strict simple-loop containment'
                swaps[C['swappedOuterControl']]+=1
                new_p.append(row)
        before.append({**base,'rows':old_p})
        if new_p:new_parts.append({**base,'rows':new_p})
    scopes[group]=dict(checked=checked,prior=old,new=new,shapeCounts=counts,tests=tests,swappedOuterRefusals=swaps,
                       newParts=sum(p['group']==group for p in new_parts))
before.sort(key=lambda p:p['h'])
sha=hashlib.sha256((json.dumps(before,ensure_ascii=False,separators=(',',':'))+'\n').encode()).hexdigest()
assert sha==Path(prior).read_text().strip()
assert scopes['original']['new']==10 and scopes['net']['new']==25
print(json.dumps({'baselineSHA256':sha,'scopes':scopes,'parts':new_parts},ensure_ascii=False,sort_keys=True,separators=(',',':')))
