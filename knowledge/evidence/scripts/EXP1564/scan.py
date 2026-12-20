"""Find all-short atom graphs with a checked compact roster and edge companion."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct
import sys

S=Path(sys.argv[1])
sys.path[:0]=[str(S/'EXP582'),str(S/'EXP191')]
from linked_atom_graph import atom_lists, feature_lists, rows, verify_graph
from manager import headers, manager

I=struct.Struct('<I')
def u(b,p):return I.unpack_from(b,p)[0]

def short_graph(b,a,key_count,tag):
    assert u(b,a)==key_count
    p=a+4
    entries=[]
    fields=[[a,a+4,"shortAtomCount"]]
    for _ in range(key_count):
        k,t,repeat=struct.unpack_from('<IHI',b,p)
        assert t==tag and k==repeat and (not entries or k>entries[-1][0])
        fields.extend([[p,p+4,"shortTableKey"],[p+4,p+6,"shortAtomClass"],[p+6,p+10,"shortRepeatedKey"]])
        p,f,fr=feature_lists(b,p+10)
        z,links,ln=atom_lists(b,p)
        fields.extend([x,y,"short"+name[0].upper()+name[1:]+("Unknown" if name.endswith("Ids") else "")] for x,y,name in fr+ln)
        entries.append((k,f,links,p,z))
        p=z
    verify_graph(entries,Counter())
    return entries,p,fields

import bisect
import re
from linked_atom_graph import CLASS
original=set(json.load(open(sys.argv[2])))
label=sys.argv[3]
T=Counter()
out=[]

def companion(b,g,keys,edges,start):
    for trailer in (24,32):
        e1=g-trailer
        if e1<start or b[e1:g]!=bytes(trailer):continue
        for m in range(max(1,len(edges)),min((e1-start-4)//8,4096)+1):
            t=e1-4-8*m
            if u(b,t)!=m or t-4<start or u(b,t-4):continue
            rr=list(struct.iter_unpack('<II',b[t+4:e1]))
            if any(not 0<x<=65535 or not 0<y<=65535 or x==y for x,y in rr):continue
            if len(dict(rr))!=m or not edges<=set(rr):continue
            z=t-4
            for n in range(len(keys),min((z-start-4)//8,4096)+1):
                p=z-4-8*n
                if u(b,p)!=n:continue
                K=list(struct.iter_unpack('<II',b[p+4:z]))
                R=[k for k,_ in K]
                if not all(0<k<=65535 for k in R) or R!=sorted(set(R)) or not keys<=set(R):continue
                yield p,z,t,e1,g,K,rr

for la in sys.stdin:
    h,c,rr=json.loads(la)
    if (label=='original')!=(h in original):continue
    D={n.split('/')[-1]:(i,base64.b64decode(v)) for i,n,v in rr}
    i,b=D['CMgr']
    if 'CMgrHdr2' not in D:continue
    try:
        M=manager(b)
        H={r[4]:r for r in headers(D['CMgrHdr2'][1],c)[0]}
    except (AssertionError,ValueError,IndexError,struct.error):continue
    if len(H)<2 or len(M)!=len(H) or {r[3]:r[4]for r in M}!={k:r[6]for k,r in H.items()}:continue
    T['multiScoped']+=1
    bounds=[r[0]for r in M]
    tags={}
    for match in re.finditer(re.escape(CLASS),b):
        p=match.start()
        try:
            rt,_,_=rows(b,p)
            if len(rt)<2:continue
            verify_graph(rt,Counter())
            key=struct.unpack_from('<H',b,rt[0][4]+4)[0]
        except (AssertionError,ValueError,IndexError,struct.error):continue
        tags.setdefault(key,p)
    if not tags:continue
    T['literalGraphAvailable']+=1
    for tag,literal in sorted(tags.items()):
        for q in re.finditer(re.escape(struct.pack('<H',tag)),b):
            g=q.start()-8
            if g<literal or g+16>=len(b):continue
            k=u(b,g+4)
            if not 0<k<=65535 or u(b,g+10)!=k:continue
            n=u(b,g)
            if not 2<=n<=4096:continue
            pp=bisect.bisect_right(bounds,g)-1
            if pp<0:continue
            start=M[pp][2]
            end=bounds[pp+1] if pp+1<len(bounds) else len(b)
            if g<start:continue
            try:rt,z,fields=short_graph(b,g,n,tag)
            except (AssertionError,ValueError,IndexError,struct.error):continue
            if z>end:continue
            T['allShortClosed']+=1
            keys={k for k,*_ in rt}
            edges={(k,p)for k,_,adj,*_ in rt for p in adj[0]}
            if not edges:continue
            rs=list(companion(b,g,keys,edges,start))
            if len(rs)!=1:
                T['noUniqueCompanion']+=1
                continue
            p,r,t,e1,_,roster,parent=rs[0]
            cid=M[pp][3]
            shifted=[]
            for d in (-4,-2,2,4):
                try:short_graph(b,g+d,n,tag)
                except (AssertionError,ValueError,IndexError,struct.error):continue
                shifted.append(d)
            assert not shifted
            T['companion']+=1
            out.append(dict(h=h,code=c,stream=i,cfg=cid,siblings=sorted(set(H)-{cid}),
                active=bool(H[cid][3]),table=[g,z],literal=literal,tag=tag,keys=sorted(keys),edges=sorted(edges),
                roster=[p,r,len(roster)],rosterKeys=[k for k,_ in roster],wideEdges=[t,e1,len(parent)],
                wideEdgeDigest=hashlib.sha256(b[t:e1]).hexdigest(),shifted=shifted,tableFields=fields))
print(json.dumps(dict(counts=T,rows=sorted(out,key=lambda r:(r['h'],r['table']))),sort_keys=True,separators=(',',':')))
