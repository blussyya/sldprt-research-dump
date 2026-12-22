from collections import Counter
from hashlib import sha256
import json
import sys

r=json.load(sys.stdin)
assert len(r)==289 and len({a['h'] for a in r})==40
members=Counter()
tails={}
scoped=[]
total=0
shape=Counter()
counterexamples=[]
for a in r:
    mem=str(a['membership'])
    members[mem]+=1
    c=tails.setdefault(mem,Counter())
    ss=Counter()
    assert len({z[0] for z in a['names']})==len(a['names'])==a['counts']['totalFaces']
    shape.update(a['counts'])
    total+=len(a['names'])
    for face,attr,at,y,x,d in a['names']:
        assert len(x)==5 and len(y)==2 and len(d)==4
        ss[y[1]]+=1
        c[y[1]]+=1
    if a['h'].startswith('d0d61cde'):
        expect=3 if a['cfg']==0 else 5
        assert ss=={expect:len(a['names'])}
        shifted=[sum(n[5][j]==expect for n in a['names']) for j in range(4)]
        other=[sum(n[4][j]==expect for n in a['names']) for j in range(5)]
        scoped.append([a['h'],a['cfg'],a['frame'],a['slot'],a['atom'],a['membership'],len(a['names']),expect,
                       shifted,other,a['expanded']])
    if a['membership']==0 and not a['h'].startswith('d0d61cde'):
        assert ss=={0:len(a['names'])}
        counterexamples.append([a['h'],a['code'],a['cfg'],a['frame'],a['atom'],len(a['names'])])
assert members=={'1':265,'0':8,'absent':16}
assert set(tails['absent'])=={0}
assert tails['1'][5]==456 and tails['0'][5]==84 and tails['0'][0]==2354
assert total==13267 and len(scoped)==6 and len(counterexamples)==7
p=json.dumps(r,sort_keys=True,separators=(',',':')).encode()
print(json.dumps({'typedRoleDigest':sha256(p).hexdigest(),'frameMembership':members,'observedTailSecondWords':tails,
                  'ordinaryLocalBodiesFrames':len(r),'sourceFiles':40,'ownedFaceUses':total,'primaryCaseScoping':scoped,
                  'otherExplicitMemberZero':counterexamples,'counts':shape},sort_keys=True,separators=(',',':')))
