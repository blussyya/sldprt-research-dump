from pathlib import Path
from hashlib import sha256
import base64,json,struct,sys
source={(h,i):[] for h,i,*_ in json.load(open(sys.argv[1]))['rows']}
for r in json.load(open(sys.argv[1]))['rows']:
    source[tuple(r[:2])].append(r)
out=[]
T={'moBottomEdgeIdRep_c','moDerivedEdgeIdRep_c','moEndEdgeIdRep_c','moStartEdgeIdRep_c','moTopEdgeIdRep_c'}
for line in sys.stdin:
    h,c,rs=json.loads(line)
    for i,n,raw in rs:
        if (h,i) not in source:
            continue
        b=base64.b64decode(raw)
        for h,i,c,a,z,p,q,k,_ in source.pop((h,i)):
            if k not in T or q!=z-2:
                continue
            marker=struct.pack('<3H',65535,1,len(k))+k.encode('ascii')
            assert b[p:q]==marker
            assert not any(b[p+d:q+d]==marker for d in (-4,-2,2,4))
            fr,doc,ow,stamp=struct.unpack_from('<2H2I',b,z)
            if not (32768<=fr<65535 and 0<doc<32768 and 0<ow<100000 and 700000000<=stamp<=2200000000):
                print(h[:8],i,p,k,"right guard refusal",file=sys.stderr); continue
            for w in range(1,9):
                out.append(dict(h=h,i=i,c=c,a=a,z=z,at=p,body=q,width=w,owner=ow,stamp=stamp,name=k,dg=sha256(b).hexdigest()))
assert not source
print(json.dumps(dict(rows=out),separators=(',',':')))
