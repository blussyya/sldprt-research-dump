"""EXP-823. Read one-based line starts and signed centres in procedural rows."""
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B/f'EXP{i}') for i in (183,406,815)]
from arrays import inputs, u16, u32
from broader_sketch_arrays import broad
from read_revolved_controls import planes,pose

T = 1e-9
PART = '72b08e3e'
SCOPES = ((25794,26270,6601,26),(79168,79644,60631,47),(119660,120136,101123,59))

def regular(P, C):
    rr = [math.dist(v,C) for v in P]
    ss = [math.dist(v,w) for v,w in zip(P,P[1:]+P[:1])]
    return min(rr), max(rr)-min(rr), max(ss)-min(ss), max(abs(x-y) for x,y in zip(rr,ss))

def boundary(L,start,count):
    rr = L[start:start+count]
    if len(rr)!=count or any(a[1]!=z[0] for a,z in zip(rr,rr[1:]+rr[:1])):
        return None
    P = [v[0] for v in rr]
    return P if len(set(P))==count else None

def main(root,maps,dest):
    f = next(f for f in inputs(root,maps) if f['sha'].startswith(PART))
    s = next(s for s in f['streams'] if s['id']==9)
    b = s['data']
    assert f['version']==13000 and s['type']=='Config-N-ResolvedFeatures'
    all_arrays = {G[0]:G for G in broad(b,13000) if len(G[2])==53}
    P = planes(next(q for q in f['streams'] if q['name']==s['name'].rsplit('-',1)[0]+'-LWDATA'),13000)
    poses = []
    for owner,where in ((26,49225),(47,91720)):
        q=pose(b,where,13000)
        assert q[1]==2 and q[5:7]==P[2][2:]
        assert P[2][0]==(0.,0.,0.) and q[5]==(1.,0.,0.,0.,1.,0.,0.,0.,1.)
        poses.append([owner,where,q[1]])
    F, logs, counts, shape = [],[],Counter(),[]
    for a,z,source,owner in SCOPES:
        G = all_arrays[source]
        assert b[a:a+6]==bytes(6) and u16(b,a+6)==4 and u32(b,z)==24
        XY = [struct.unpack_from('<2d',b,r[3]+2) for r in G[2]]
        L = [struct.unpack_from('<HH',b,r[3]) for r in G[3][0]]
        def add(p,q,label):
            F.append([PART,s['id'],p,q,'sketchHexagon.'+label])
        p=a+8
        add(a,a+6,'leadUnknown')
        add(a+6,p,'rowCount')
        R=[]
        for j in range(4):
            start,n,sign=struct.unpack_from('<3I',b,p)
            assert n==6 and sign in (0,1) and u32(b,p+14)==j
            assert u16(b,p+18)==6 and u32(b,p+20)==6
            value=struct.unpack_from('<d',b,p+30)[0]
            assert value!=0. and (value<0)==bool(sign)
            assert b[p+38:p+46]==bytes(8)
            assert b[p+46:p+62]==b[p+62:p+78]
            assert u16(b,p+46)==0x80cc and u16(b,p+48)==0x777f
            assert u16(b,p+80)==0x8183
            last=start==0xffffffff
            assert last==(j==3)
            ref=u16(b,p+82)
            assert ref==(0x777f if last else j)
            shift=4*last
            assert (u16(b,p+96+shift),b[p+100+shift:p+104+shift])==(0x80c1,b'\xff'*4)
            ctr=u16(b,p+98+shift)
            assert 0<=ctr<len(XY) and (0.,value)==XY[ctr]
            assert b[p+104+shift:p+116+shift]==bytes.fromhex('000000000100000000000000')
            e=p+116+shift
            add(p,p+4,'startSentinel' if last else 'oneBasedLineStart')
            add(p+4,p+8,'sideCountUnknown' if last else 'sideCount')
            add(p+8,p+14,'signWordAndLeadUnknown')
            add(p+14,p+18,'rowOrdinal')
            add(p+18,p+30,'repeatedSideWordsUnknown')
            add(p+30,p+38,'centreVMetres')
            add(p+38,p+80,'centreLeadAndPlaceholdersUnknown')
            add(p+80,p+82,'firstHandleTagUnknown')
            add(p+82,p+84,'firstHandleSlotUnknown')
            add(p+84,p+96+shift,'firstHandleTailUnknown')
            add(p+96+shift,p+98+shift,'centrePointTag')
            add(p+98+shift,p+100+shift,'centrePointSlot')
            add(p+100+shift,e,'centreHandleTailUnknown')
            if not last:
                Q=boundary(L,start-1,n)
                assert Q
                vertices=[XY[k] for k in Q]
                radius,error1,error2,error3=regular(vertices,XY[ctr])
                assert radius>T and max(error1,error2,error3)<=T
                bad=[bool(boundary(L,start-1+d,n)) for d in (-1,1)]
                assert bad==[False,False]
                counts['hexagons']+=1
                counts['shiftedStartMisses']+=2
                counts['vertices']+=len(Q)
                shape.append([owner,j,vertices,[0.,value]])
                R.append([start,n,j,ctr,value,radius,error1,error2,error3])
            else:
                counts['noStart']+=1
                R.append([start,n,j,ctr,value])
            p=e
        assert p==z
        counts['bytes']+=z-a
        logs.append([owner,source,a,z,R])
    assert counts=={'hexagons':9,'shiftedStartMisses':18,'vertices':54,'noStart':3,'bytes':1428}
    assert all(b[a:z]==b[SCOPES[0][0]:SCOPES[0][1]] for a,z,_,_ in SCOPES)
    if str(dest)=='-':
        print(json.dumps(dict(file=f['sha'],stream=s['id'],shape=shape)))
    else:
        dest.write_text(json.dumps(dict(file=f['sha'],stream=s['id'],counts=counts,fields=F,scopes=logs,poses=poses),
                                   sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
