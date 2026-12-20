"""Read compact and all-short atom tables between checked configuration nodes."""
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

W=defaultdict(list)
for h,c,i,a,z in json.load(open(sys.argv[2]))['rows']:
    W[h].append([c,i,a,z])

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

C=Counter()
o=[]
patch=[]
frozen=defaultdict(set)
for l in sys.stdin:
    h,c,rr=json.loads(l)
    ds={n.split('/')[-1]:(i,base64.b64decode(v)) for i,n,v in rr}
    mid,b=ds['CMgr']
    names=manager(b)
    H={r[4]:r for r in headers(ds['CMgrHdr2'][1],c)[0]}
    assert {x[3]:x[4]for x in names}=={i:x[6]for i,x in H.items()}
    if h.startswith('70477058'):
        lit,_,_=rows(b,1429)
        original=[x[:3]for x in lit]
        local_tag=struct.unpack_from('<H',b,lit[0][4]+4)[0]
    for cc,i,a,z in W.pop(h):
        assert (c,mid)==(cc,i)
        prev=[r for r in names if r[0]<a][-1]
        after=[r for r in names if r[0]>=z][0]
        first,last=prev[3],after[3]
        assert u(b,a-4)==H[first][5] and u(b,a-4)
        C['scopes']+=1
        sig=hashlib.sha256(b[a:z]).hexdigest()
        frozen[(z-a,sig)].add(h)
        if z-a!=905:
            o.append([h,c,i,a,z,first,last,sig])
            continue
        p=a+369
        n=u(b,p)
        k0=p+4
        k1=k0+8*n
        roster=list(struct.iter_unpack('<II',b[k0:k1]))
        assert n==5 and roster==[(r[0],0) for r in lit]
        assert not u(b,k1)
        t=k1+4
        m=u(b,t)
        e1=t+4+8*m
        e=list(struct.iter_unpack('<II',b[t+4:e1]))
        g=a+485
        assert m==4 and b[e1:g]==bytes(32)
        dg,end,fields=short_graph(b,g,n,local_tag)
        rr=[v[:3]for v in dg]
        assert [(k,p)for k,_,ls,*_ in dg for p in ls[0]]==e
        assert [(k,links)for k,_,links in rr]==[(k,links)for k,_,links in original]
        compare=sum(f==old for (_,f,_),(_,old,_) in zip(rr,original))
        C['sameExactFeatureLists']+=compare
        assert end<z
        mods=[]
        for sh in (-4,-2,2,4):
            try:short_graph(b,g+sh,n,local_tag)
            except (AssertionError,ValueError,struct.error):continue
            mods.append(sh)
        assert not mods
        compact=[[p,k0,"compactCount"],[k1,t,"compactBridgeUnknown"],[t,t+4,"compactEdgeCount"],[t+4,e1,"compactChildParentKeys"]]
        for q in range(k0,k1,8):
            compact.extend([[q,q+4,"compactKey"],[q+4,q+8,"compactRosterWordUnknown"]])
        patch.extend([h,i,x,y,"managerStampGraph."+label] for x,y,label in compact+fields)
        C['shortGraphs']+=1
        o.append([h,c,i,a,z,first,last,sig,[p,t,e1,g,end],roster,e,mods,compare])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(o),proposed=sorted(patch),distinct=[list(k)+[len(v)] for k,v in sorted(frozen.items())]),sort_keys=True,separators=(',',':')))
