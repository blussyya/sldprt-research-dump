import json,sys
from pathlib import Path
S=Path(sys.argv[1]); p=S/'EXP2130/check.py'
exec(compile(p.read_text().split('source=json.load(sys.stdin)',1)[0],str(p),'exec'),globals())
r,=json.load(sys.stdin)
assert r['status']=='boundedNativeRoster' and r['edges']=={'CIRCLE':6,'INTERSECTION':2}
def sgn(x):return (x>0)-(x<0)
def gap(Q,O,N,R):
    a=sub(Q,O)
    v=dot(cross(a,N),cross(a,N))-R*R
    assert v==dot(a,a)-dot(a,N)**2-R*R
    return v
out=[]
for e in r.pop('edgeDetails'):
    assert all(x['p'] is None and x['v'] is None for x in e['peers'])
    assert e['surfaces']==[x['surface'] for x in e['peers']]
    assert e['limits'][0]==e['limits'][1] and e['limits'][0]['tag']=='H'
    g=[x['words'] for x in e['surfaces']]
    (O,A,X),(P,B,Y)=[tuple(words(d[k]) for k in ('pvec','axis','x_axis')) for d in g]
    rr,ss=[words(d['radius'])[0] for d in g]
    assert rr>ss>0 and dot(A,B)==0
    assert all(dot(v,v)==dot(w,w)==1 and dot(v,w)==0 for v,w in [(A,X),(B,Y)])
    C=cross(A,B);assert dot(C,C)==1 and not dot(C,A) and not dot(C,B)
    Q=add(O,scale(A,dot(sub(P,O),A)))
    assert not any(cross(sub(Q,O),A)) and not any(cross(sub(Q,P),B))
    h=words(e['limits'][0]['coord'])
    words0=words(e['chartWords'])
    q=[words0[i:i+3] for i in range(0,len(words0),3)]
    assert len(q)==e['nChart'] and all(len(x)==3 for x in q) and q[0]==q[-1]==h and len(q)>2
    assert e['chartWords'][:48]==e['chartWords'][-48:]==e['limits'][0]['coord']
    sign=sgn(dot(sub(h,Q),B)); assert sign and all(sgn(dot(sub(z,Q),B))==sign for z in q)
    hs=[gap(h,*k) for k in ((O,A,rr),(P,B,ss))]
    assert hs[0]!=0 and hs[1]==0
    # Check rational meridian extremum where z=0 and the radical is exact.
    for x in (-ss,ss):
     for y in (-rr,rr):
        point=add(Q,add(scale(A,x),scale(B,y)))
        assert gap(point,O,A,rr)==gap(point,P,B,ss)==0
    out.append(dict(edge=e['edge'],curve=e['curve'],faces=[x['face'] for x in e['peers']],
        fins=[x['fin'] for x in e['peers']],carriers=[x['id'] for x in e['surfaces']],finiteFINPoints=0,
        hLimit=e['limits'][0]['id'],chart=e['chart'][0],chartCount=len(q),chartTerminalExactHEcho=True,
        sideOfSmallCylinderAxisCoordinate=sign,
        hSquaredCylinderResidualsMetresSquared=[dict(sign=sgn(v),zeroBasedLog2Bin=to_bin(abs(v))) for v in hs],
        chartExactSupportCounts=[sum(gap(z,*k)==0 for z in q) for k in ((O,A,rr),(P,B,ss))],
        chartExactBoth=sum(gap(z,O,A,rr)==0 and gap(z,P,B,ss)==0 for z in q),
        positiveRadicandLowerBoundLog2BinMetresSquared=to_bin(rr*rr-ss*ss)))
assert len(out)==2 and {x['sideOfSmallCylinderAxisCoordinate'] for x in out}=={-1,1}
r['cases']=out
r['completeSupportComponents']=2
print(json.dumps(r,sort_keys=True,separators=(',',':')))
