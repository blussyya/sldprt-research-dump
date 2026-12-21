"""Compare complete shared joins of the four independently evaluated UV segments."""
from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
a="rows=json.load(sys.stdin); prior=json.load(open(sys.argv[2])); out=[]; C=Counter()"
b="        assert Y==[direct(S,*t) if y is not None else None for t,y in zip(B,Y)]"
c="print(json.dumps(dict(counts=dict(C),rows=out),separators=(',',':'),sort_keys=True))"
for k in (a,b,c):assert s.count(k)==1
s=s.replace(a,a+'''
topology=json.load(open(sys.argv[3]))
assert topology['face']==646 and topology['loop']==669 and topology['support']==[637,'B_SURFACE']
target={q['alternative']:q for q in topology['finCycle']}
assert len(target)==4 and set(target)=={659,673,685,696}
loopresults={}
''')
s=s.replace(b,b+'''
        if e[2] in target and i['file'].startswith('3c4752f1') and i['body']==2:
            r=target[e[2]]
            assert r['fin']==e[1] and r['edge']==e[0] and src['surf']==637 and src['surf']==i['surf']
            assert len(ts)==2 and all(x is not None for x in Y)
            loopresults[e[2]]=(tuple(B),tuple(Y),tuple(map(numbers,src['fin'])))
''')
s=s.replace(c,'''
assert dict(counts=dict(C),rows=out)==json.load(open(sys.argv[4]))
assert set(loopresults)==set(target)
result=[]
for r0,r1 in zip(topology['finCycle'],topology['finCycle'][1:]+topology['finCycle'][:1],strict=True):
    assert r0['head']==r1['tail'] and r0['next']==r1['fin']
    uv0,x0,f0=loopresults[r0['alternative']]
    uv1,x1,f1=loopresults[r1['alternative']]
    assert f0[1]==f1[0]
    xyzGap=compare_gap(x0[1],x1[0])
    result.append(dict(vertex=r0['head'],edgeFrom=r0['edge'],edgeTo=r1['edge'],
                       exactUvEndpoints=uv0[1]==uv1[0],exactXyzEndpoints=x0[1]==x1[0],
                       xyzEndpointGapPow2Metres=xyzGap, bothAtOwnedVertex=x0[1]==x1[0]==f0[1],
                       eachAtOwnedVertex=[x0[1]==f0[1],x1[0]==f0[1]]))
segs=[loopresults[r['alternative']][0] for r in topology['finCycle']]
assert all(l[1]==r[0] and l[0]!=l[1] for l,r in zip(segs,segs[1:]+segs[:1],strict=True))
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def sign(x):return (x>0)-(x<0)
def on(a,b,c):return cross(a,b,c)==0 and all(min(x,y)<=z<=max(x,y) for x,y,z in zip(a,b,c))
def any_intersection(a,b,c,d):
    V=[sign(cross(a,b,c)),sign(cross(a,b,d)),sign(cross(c,d,a)),sign(cross(c,d,b))]
    return (V[0]*V[1]<0 and V[2]*V[3]<0) or on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)
opposite=[any_intersection(*segs[i],*segs[j]) for i,j in ((0,2),(1,3))]
corners=[sign(cross(l[0],l[1],r[1])) for l,r in zip(segs,segs[1:]+segs[:1],strict=True)]
area2=sum(a[0]*b[1]-b[0]*a[1] for a,b in segs)
assert result and all(x['exactUvEndpoints'] and x['exactXyzEndpoints'] for x in result)
print(json.dumps(dict(face=646,loop=669,nativeSourceJoins=result,uvAreaSign=sign(area2),uvAdjacentTurnSigns=corners,
                      uvNonadjacentIntersection=opposite,
                      uvSimpleNondegenerateFourSegmentLoop=not any(opposite) and all(corners) and bool(area2)),
                 separators=(',',':'),sort_keys=True))
''')
sys.stdout.write(s)

