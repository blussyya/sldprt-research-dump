"""Check CMgr atom tables against independent current and earlier native scopes."""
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

W=json.load(open(sys.argv[2]))['rows']
h,c,r=json.loads(next(sys.stdin))
assert not list(sys.stdin)
d={n.split('/')[-1]:(i,base64.b64decode(v)) for i,n,v in r}
i,b=d['CMgr']
H={r[4]:r for r in headers(d['CMgrHdr2'][1],c)[0]}
N=manager(b)
assert {r[3]:r[4]for r in N}=={i:r[6]for i,r in H.items()}
if sys.argv[3]=='keys':
    out=[]
    for hh,cc,j,a,z in W:
        assert (h,c,i)==(hh,cc,j)
        cfg=next(x[3] for x in reversed(N) if x[0]<a)
        p=a+380
        n=u(b,p)
        roster=list(struct.iter_unpack('<II',b[p+4:p+4+8*n]))
        out.append([h,c,i,a,z,cfg,1-cfg,None,None,roster])
    print(json.dumps(dict(rows=out)))
    raise SystemExit
native={r['id']:r for r in json.load(open(sys.argv[3]))}
old,_,_=rows(b,3610)
tag=struct.unpack_from('<H',b,old[0][4]+4)[0]
check=[]
patch=[]
wide_edges=[]
for hh,cc,j,a,z in W:
    assert (h,c,i)==(hh,cc,j)
    cfg=next(x[3]for x in reversed(N)if x[0]<a)
    assert u(b,a-4)==H[cfg][5]
    native_row=native[cfg]
    own=native_row['own']
    adjacent=native_row['sibling']
    own_set=set(own['atoms']+own['earlierAtoms'])
    comp_set=set(adjacent['atoms']+adjacent['earlierAtoms'])
    assert own['history']==dict(checkedMain=10,checkedFork=0,rejected=0)
    p=a+380
    n=u(b,p)
    r0=p+4
    r1=r0+8*n
    roster=list(struct.iter_unpack('<II',b[r0:r1]))
    keys=[k for k,_ in roster]
    assert all(0<k<65536 and v==0 for k,v in roster)
    assert keys==sorted(set(keys)) and b[r1:r1+4]==bytes(4)
    t=r1+4
    m=u(b,t)
    e0=t+4
    e1=e0+8*m
    e=list(struct.iter_unpack('<II',b[e0:e1]))
    assert m==84 and len(dict(e))==len(e) and all(0<k<65536 for v in e for k in v)
    wide_edges.append(e)
    g=e1+32
    assert b[e1:g]==bytes(32)
    assert u(b,g)==len(own_set)
    dg,end,fields=short_graph(b,g,len(own_set),tag)
    dk={k for k,*_ in dg}
    assert dk==own_set and dk!=comp_set
    assert dk!=set(own['atoms']) and (dk-set(own['atoms']))<=set(own['earlierAtoms'])
    adj={(k,parent)for k,_,ls,*_ in dg for parent in ls[0]}
    assert adj and adj<set(e)
    assert all(k in keys for k in dk)
    ctrl=0
    for delta in (-4,-2,2,4):
        try:short_graph(b,g+delta,len(own_set),tag)
        except (ValueError,AssertionError,struct.error):continue
        ctrl+=1
    assert ctrl==0
    check.append(dict(h=h,i=i,cfg=cfg,gap=[a,z],roster=[p,n],wideEdges=[t,m,e1],
                      graph=[g,end],keys=sorted(dk),ownOnly=sorted(dk-comp_set),
                      siblingOnly=sorted(comp_set-dk),directLinks=sorted(adj),shiftMatches=ctrl))
    patch.extend([h,i,x,y,'managerPrebodyGraph.'+label]for x,y,label in fields)
    patch.extend([[h,i,p,r0,'managerPrebodyGraph.compactRosterCount'],
                  [h,i,r1,t,'managerPrebodyGraph.compactBridgeUnknown'],
                  [h,i,t,e0,'managerPrebodyGraph.wideEdgeCount'],
                  [h,i,e0,e1,'managerPrebodyGraph.wideParentEdges']])
    for q in range(r0,r1,8):
        patch.extend([[h,i,q,q+4,'managerPrebodyGraph.compactRosterKey'],
                      [h,i,q+4,q+8,'managerPrebodyGraph.compactRosterSecondUnknown']])
assert len(wide_edges)==2 and wide_edges[0]==wide_edges[1]
print(json.dumps(dict(rows=check,proposed=sorted(patch)),sort_keys=True,separators=(',',':')))
