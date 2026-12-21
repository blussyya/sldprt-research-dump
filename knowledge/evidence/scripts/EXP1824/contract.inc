def precision(rows,owner,key):
    found=[r for r in rows if r[0]==owner and r[2]==key]
    assert found
    return found
def value(row):
    value=num(bytes.fromhex(row[4]))
    assert value is not None and value>0
    return value
records=[]
for h in sorted({h for h,_ in captures}):
    a,axyz,at=captures[h,1520]
    b,bxyz,bt=captures[h,1512]
    reference,firstSense=owners[h,1520]
    reverse,secondSense=owners[h,1512]
    assert reference==reverse[::-1] and {firstSense,secondSense}=={'+','-'}
    assert a==axyz[1] and axyz[1]==bxyz[1][::-1]
    direct=[d2(p,q) for p,q in zip(a,b[::-1])]
    boundary=[nearest_point_to_segment(p,*b) for p in a]+[nearest_point_to_segment(p,*a) for p in b]
    worst=max(boundary)
    assert worst<=max(direct)
    ae,be=(precision(r,'EDGE','tolerance') for r in (at,bt))
    assert len(ae)==len(be)==1 and ae==be and ae[0][1]==1249
    tolerance=value(ae[0])
    assert 0<worst<=max(direct)<tolerance*tolerance
    cert=[]
    for fin,vertices,trace,actual,rows in [(1520,reference,a,axyz[1],at),(1512,reference[::-1],b,bxyz[1],bt)]:
        vs=precision(rows,'VERTEX','tolerance')
        assert len(vs)==2 and [r[1] for r in vs]==vertices
        for q,p,v in zip(trace,actual,vs):
            distance=d2(q,p)
            limit=value(v)
            assert distance<limit*limit
            cert.append([fin,v[1],bracket(distance),v[4],True])
    records.append(dict(file=h,edge=1249,retainedCurveWords=True,usesNoPrimary3DCurve=True,
        storedEdgeTolerance=ae[0][4],bidirectionalHausdorff24=bracket(worst),
        oppositeOrderPairedUpper24=bracket(max(direct)),edgeBoundPass=True,vertices=cert))
assert len(records)==2
print(json.dumps(dict(distanceUnitMetres='1e-24',results=records),sort_keys=True,separators=(',',':')))
