from base64 import b64decode
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import gzip,json,lzma,struct,sys

S=Path(sys.argv[1])
def load(e,n):
    p=S/f'EXP{e}'/n
    return json.load((gzip.open if n.endswith('.gz') else lzma.open if n.endswith('.xz') else open)(p))
p=json.load(sys.stdin); old=p['original']
assert old==load(2459,'proof.json')
h=old['h'];code=old['saveCode']
extra={(d,b):rows for d,b,rows in p['extra']}
assert len(extra)==len(p['extra'])
G={0:[],1:[]}
for v in old['streams']:
    cfg=v['config']
    for kind,rows in [('ordinary',[v['ordinary']] if v['ordinary'] else []),('archive',v['local']['frames'])]:
        for f,r in enumerate(rows):
            d=r['expanded']
            for b in r['bodyData']['body']:
                a=b['attributes']
                def read(k):
                    if k not in a:return None
                    [[n,x,y]]=a[k];assert y-x==4
                    return n
                allfaces=extra.pop((d,b['own']))
                assert len(allfaces)==b['faces']
                G[cfg].append(dict(atom=read('ATOM_ID_2001'),member=read('BODY_IN_LIGHTWEIGHT_PERM'),
                                    modifier=read('LAST_BODY_MODIFYING_FEATURE_ID'),stamp=read('ENT_TIME_STAMP_2001'),
                                    source=[kind,f,d,b['own']],faces=allfaces))
assert not extra
sys.path.insert(0,str(S/'EXP203'))
from feature_nodes import body,clock,candidates,features_tag
sys.path.insert(0,str(S/'EXP301'))
from component_property_rows import COMPONENT,CURVATURE,prefix
F={i:[r for H,I,*r in load(203,'ranges.json.gz') if H==h and I==i] for i in range(30)}
P={i:(tag,a,z,n,rs) for H,i,c,tag,a,z,n,rs in load(301,'ranges.json.gz') if H==h}
A=defaultdict(list)
for H,c,i,x,y in load(1586,'scope.json.xz')['rows']:
    if H==h:
        assert c==code
        A[i].append((x,y))
pub=load(1645,'proof.json.xz')
old_proposed={(i,x,y) for H,i,x,y,role in pub['proposed'] if H==h[:8]}
roster=[]; footer=[]; clk={}; phases={}
for cfg,config,rf in p['scoped']:
    src=old['streams'][cfg]
    o=src['ordinary'];l=src['local']
    record={'config':cfg,'ordinaryPartition':[o['index'],o['digest'],o['expanded']] if o else None,
            'localBodies':[l['index'],l['digest'],[[f['start'],f['end'],f['expanded']] for f in l['frames']]]}
    for label,input in [('ordinaryConfig',config),('rf',rf)]:
        if input is None:
            record[label]=None;continue
        i,s,d,b64=input;b=b64decode(b64)
        assert len(b)==s and sha256(b).hexdigest()==d
        record[label]=[i,s,d]
        if label=='ordinaryConfig':
            if i not in P:
                record['noIndexedPropertyList']=True;continue
            tag,a,z,n,rr=P[i]
            assert b[tag:tag+len(COMPONENT)]==COMPONENT
            assert b[z:z+len(CURVATURE)]==CURVATURE
            assert struct.unpack_from('<I',b,a+3)[0]==n==len(rr)
            assert all(prefix(b,t[0],z) for t in rr)
            for x,y in A[i]:
                assert y in {t[0] for t in rr} and (i,y-8,y-4) in old_proposed and (i,y-4,y) in old_proposed
                assert struct.unpack_from('<I',b,y-12)[0]==1
                fid,stamp=struct.unpack_from('<II',b,x-8)
                offsets=[]
                for shift in (0,-4,-2,2,4):
                    atom,key=struct.unpack_from('<II',b,y-8+shift)
                    joins=[]
                    for target,src in G.items():
                        for bo in src:
                            if atom!=bo['atom']:continue
                            for ptr,nid,attrs in bo['faces']:
                                if key in (ptr,nid):
                                    joins.append(dict(config=target,atom=atom,member=bo['member'],source=bo['source'],
                                        face=ptr,byNodeId=key==nid,byPointer=key==ptr,
                                        ownerClock=[fid,stamp] in attrs))
                    offsets.append([shift,joins])
                footer.append(dict(config=cfg,i=i,at=y-8,rows=offsets,owner=(fid,stamp),key=(atom,key)))
        else:
            E={(a,z,k):(q,p0,t,e,n) for a,z,q,p0,t,e,k,n,*_ in F[i]}
            seen=set();C=defaultdict(set);ph=defaultdict(lambda:defaultdict(set)); withheld=Counter()
            for a,z,k,name in candidates(b,features_tag(b)):
                if (a,z,k) not in E:continue
                q,p0,t,e,n=E[a,z,k]
                raw,err=body(b,z,len(b),code);assert raw==[q,p0,t,e,n] and not err
                sec=clock(b,t+46)
                if 700000000<=sec<=2200000000:C[k].add(sec)
                for d0 in (-4,-2,2,4):
                    if not q<=t+46+d0<=e-8:
                        withheld[d0]+=1;continue
                    s0=clock(b,t+46+d0)
                    if 700000000<=s0<=2200000000:ph[d0][k].add(s0)
                seen.add((a,z,k))
            assert seen==E.keys()
            clk[cfg]=C;phases[cfg]=ph
            record.update(checkedRfNodes=len(seen),validRfClockIds=len(C),ambiguousRfClockIds=sum(len(x)>1 for x in C.values()),
                          shiftedRfLayoutWithholds=withheld,shiftedRfAdmittedClockIds={k:len(v) for k,v in ph.items()})
    roster.append(record)
rfMatches=[]
for origin,C in clk.items():
    for target,src in G.items():
        for b in src:
            attrs=[(q,s) for _,_,a in b['faces'] for q,s in a]
            rfMatches.append(dict(rf=origin,geometry=target,atom=b['atom'],member=b['member'],source=b['source'],
               modifierIdHasRfClock=b['modifier'] in C,
               modifierAndBodyStamp=b['stamp'] in C.get(b['modifier'],()),
               faces=len(b['faces']),namedFaces=sum(bool(a) for _,_,a in b['faces']),
               ownerId=sum(q in C for q,s in attrs),
               ownerAndClock=sum(s in C.get(q,()) for q,s in attrs),
               wrongFeatureSameClock=sum(any(s in sec and j!=q for j,sec in C.items()) for q,s in attrs),
               shiftedOwnerClock={k:sum(s in v.get(q,()) for q,s in attrs) for k,v in phases[origin].items()}))
for f in footer:
    q,s=f.pop('owner');f.pop('key')
    f['footerOwnerClockInOwnRf']=s in clk.get(f['config'],{}).get(q,())
    sibling=clk.get(1-f['config'])
    f['footerOwnerClockInSiblingRf']=None if sibling is None else s in sibling.get(q,())
assert len(footer)==7
siblings=[]
for a in G[0]:
    [b]=[b for b in G[1] if b['atom']==a['atom']]
    aa={nid:(ptr,attrs) for ptr,nid,attrs in a['faces']}
    bb={nid:(ptr,attrs) for ptr,nid,attrs in b['faces']}
    assert len(aa)==len(a['faces']) and len(bb)==len(b['faces'])
    common=aa.keys()&bb.keys()
    siblings.append(dict(atom=a['atom'],member=[a['member'],b['member']],sameModifier=a['modifier']==b['modifier'],
                         sameBodyStamp=a['stamp']==b['stamp'],sameNodeId=len(common),
                         sameFaceClock=sum(aa[n][1]==bb[n][1] for n in common),
                         sameTransportIndex=sum(aa[n][0]==bb[n][0] for n in common)))
print(json.dumps(dict(h=h,saveCode=code,selected=old['selectedMetadata'],physical=roster,footer=footer,rfMatches=rfMatches,siblings=siblings),
                 sort_keys=True,separators=(',',':')))
