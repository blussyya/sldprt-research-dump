from collections import Counter
import json,sys

scope={tuple(r[:2])+(r[4],):r for r in json.load(open(sys.argv[1]))['rows']}
out=[]
fields=[]
for d,i,c,owner,states,points in json.load(open(sys.argv[2]))['rows']:
    row=scope.pop((d,i,owner))
    assert row[2]==c
    count,n,_end,_next,_word,raw=row[7]
    assert n==len(points)==len(raw)
    observed=[]
    for [p,at,z,ident,_xyz],[hit,j,origin,matches] in zip(raw,points):
        assert at==hit and ident==j and p<at<at+24<=z
        observed.append([at,ident,origin,bool(matches)])
        if d!='d0d61cde':
            fields.append([d,i,at,at+24,'worldPosition' if matches else 'positionTripleUnknown'])
    if d!='d0d61cde':
        fields.append([d,i,count,count+2,'pointCount'])
    out.append([d,i,c,owner,states,count,n,observed])
assert not scope
C=Counter()
for d,i,a,z,kind in fields:
    C[kind]+=z-a
assert C==Counter({'pointCount':12,'worldPosition':1776,'positionTripleUnknown':1104})
print(json.dumps(dict(fields=fields,rows=out,bytesByKind=C),indent=2,sort_keys=True))
