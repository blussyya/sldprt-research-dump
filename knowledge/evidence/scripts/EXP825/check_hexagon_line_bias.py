"""EXP-825. Check whether the original line-start rule transfers."""
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B/f'EXP{i}') for i in (183,192,406,822)]
from arrays import arrays,inputs,u16,u32
from broader_sketch_arrays import broad
from virtual import recover
from read_following_relation_tables import read
from relations import checks

T=1e-9
S={'96c9b33d':(11000,8,284313,273125,4),
   'd70a3eb7':(9000,7,96137,89275,2),
   '77bb1615':(7000,28,44526,39606,1)}
ORIG={'72b08e3e':(13000,9,25794,6601,3),'4803f393':(16000,9,1435841,1425554,1)}

def get_arrays(b,c):
    G=list(arrays(b,c))
    V,_=recover(b,c,G)
    G += [x[0] for x in V]
    have={(x[0],x[1]) for x in G}
    G += [(a,z,P,*L,False) for a,z,P,L in broad(b,c) if (a,z) not in have]
    return G

def cycle(lines,start,n):
    if start<0 or start+n>len(lines):
        return None
    graph={}
    for a,z in lines[start:start+n]:
        graph.setdefault(a,[]).append(z)
        graph.setdefault(z,[]).append(a)
    if len(graph)!=n or any(len(v)!=2 for v in graph.values()):
        return None
    first=lines[start][0]
    a,z=first,lines[start][1]
    path=[a]
    while z not in path:
        path.append(z)
        a,z=z,next(v for v in graph[z] if v!=a)
    return path if z==first and len(path)==n else None

def check(f,case):
    c,i,a,at,n=case
    assert f['version']==c
    s=next(s for s in f['streams'] if s['id']==i)
    b=s['data']
    assert s['type']=='Config-N-ResolvedFeatures' and b[a:a+6]==bytes(6)
    G,=(q for q in get_arrays(b,c) if q[0]==at)
    xy=[struct.unpack_from('<2d',b,p[3]+2) for p in G[2]]
    lines=[struct.unpack_from('<HH',b,p[3]) for p in G[3]]
    keys=[struct.unpack_from('<II',b,p[1]) for p in G[3]]
    rows=[]
    for j in range(n):
        p=a+8+116*j
        start,count=struct.unpack_from('<II',b,p)
        assert start==5+6*j and count==6 and u32(b,p+14)==j
        assert u16(b,p+18)==6 and u16(b,p+20)==6
        node=u16(b,p+96)
        assert node>=0x8000 and b[p+100:p+104]==b'\xff'*4
        slot=u16(b,p+98)
        C=xy[slot]
        value=struct.unpack_from('<2d',b,p+22)
        assert struct.pack('<2d',*C)==b[p+22:p+38]
        good=[]
        for k in range(len(lines)-count+1):
            Q=cycle(lines,k,count)
            if not Q:
                continue
            rr=[math.dist(xy[v],C) for v in Q]
            ds=[math.dist(xy[v],xy[w]) for v,w in zip(Q,Q[1:]+Q[:1])]
            err=max(max(rr)-min(rr), max(ds)-min(ds), max(abs(x-y) for x,y in zip(rr,ds)))
            if min(rr)>T and err<=T:
                good.append([k,err,min(rr)])
        if c==13000:
            ([k,err,radius],)=[v for v in good if v[0]==start-1]
        else:
            ([k,err,radius],)=good
            assert all(v[0]!=start-1 for v in good)
        rows.append([j,p,start,count,slot,value,k,start-k,keys[k],len(good),err,radius])
        if c==16000:
            assert u16(b,a+6)==1 and a+124==1435965 and u32(b,a+124)==6
    bias=rows[0][7]
    assert all(q[2]-bias==q[6] for q in rows[1:])
    relation_fields=[]
    relation_counts=[]
    if c==16000:
        q=a-1120
        assert b[q-32:q]==bytes(32)
        relat=read(b,q,a)
        assert [len(v[2]) for v in relat]==[1,10,0]
        counter=Counter()
        def add(x,y,k):
            if x<y: relation_fields.append([f['sha'][:8],i,x,y,'hexLeadRelation.'+k])
        add(q-32,q,'leadUnknown')
        for arity,(lo,hi,rr) in enumerate(relat,1):
            add(lo,lo+2,'count')
            for at0,z,k,d,H,head,extra in rr:
                assert not extra
                checks(b,G[2],G[3],k,H,counter,arity)
                add(at0,head,'rowPrefixUnknown')
                add(head,head+4,'relationKind')
                add(head+4,head+6,'dispatchWord')
                add(head+6,H[0][3],'rowHeaderUnknown')
                for tag,slot,name,j,p in H:
                    assert name is None
                    add(j,p,'shortHandleTag')
                    add(p,p+2,'handleSlot')
                    add(p+2,p+10,'handleTailUnknown')
                add(H[-1][4]+10,z,'rowTailUnknown')
            relation_counts.append([lo,hi,len(rr)])
        assert counter['axisChecks']==counter['axisMatches']==1
        assert counter['nextSlotChecks']==1 and not counter['nextSlotMatches']
    return dict(file=f['sha'],save=c,stream=i,table=a,array=at,
                storedCount=u16(b,a+6),checkedRows=rows,firstKeys=keys[:4],bias=bias,
                relationFields=relation_fields,relationGroups=relation_counts)

if __name__=='__main__':
    original,omaps,net,nmaps,dest=map(Path,sys.argv[1:])
    out=[check(f,ORIG[f['sha'][:8]]) for f in inputs(original,omaps) if f['sha'][:8] in ORIG]
    for f in inputs(net,nmaps):
        if f['sha'][:8] in S:
            out.append(check(f,S[f['sha'][:8]]))
    out.sort(key=lambda x:x['file'])
    assert len(out)==5 and Counter(x['bias'] for x in out)=={0:1,1:1,4:3}
    assert sum(len(x['checkedRows']) for x in out if x['bias']==4)==7
    a=1435841
    p=a+8
    spans=[(a,p-2,'leadUnknown'),(p-2,p,'rowCount'),(p,p+4,'startWordUnknown'),
           (p+4,p+8,'sideCount'),(p+8,p+14,'leadWordsUnknown'),(p+14,p+18,'rowOrdinal'),
           (p+18,p+22,'sideWordsUnknown'),(p+22,p+38,'centreUVMetres'),
           (p+38,p+96,'helperWordsUnknown'),(p+96,p+98,'centrePointTag'),
           (p+98,p+100,'centrePointSlot'),(p+100,p+116,'centreTailUnknown')]
    fields=[['4803f393',9,x,y,'sketchHexBias.'+label] for x,y,label in spans]
    fields += [r for q in out for r in q.pop('relationFields')]
    dest.write_text(json.dumps(dict(cases=out,fields=fields),sort_keys=True,separators=(',',':'))+'\n')
