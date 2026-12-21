"""Check the separate two-sided geometric conflict for the two admitted files."""
import json,sys
p=json.load(open(sys.argv[1])); result=[]
d={r['file'] for r in p['rows'] if r['edge']==1249}
assert len(d)==2
for h in sorted(d):
    a,b=sorted((r for r in p['rows'] if r['file']==h and r['edge']==1249),key=lambda r:r['fin'])
    assert [a['fin'],b['fin']]==[1512,1520]
    assert [a['peer'],b['peer']]==[1520,1512]
    assert all(r['degree']==1 and not r['rational'] and r['spans']==1 and r['continuous'] for r in [a,b])
    assert a['plane']==b['peerPlane']==1502 and b['plane']==a['peerPlane']==1507
    assert a['peerPlaneSigns']==[0,0] and b['peerPlaneSigns']==[-1,-1]
    assert a['matchesFIN']==[False,False] and b['matchesFIN']==[True,True]
    assert a['matchesTrim']==b['matchesTrim']==[True,True]
    result.append(dict(file=h,edge=1249,finInBothPlanes=1512,oppositeExactVertexFin=1520,
                       strictlyDisjointWholeTraces=True))
assert len({r['literalGeometryWordsSHA256'] for r in p['rows'] if r['edge']==1249})==4
print(json.dumps(result,sort_keys=True,separators=(',',':')))

