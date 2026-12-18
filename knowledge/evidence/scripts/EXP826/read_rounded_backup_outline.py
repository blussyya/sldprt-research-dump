"""EXP-826. Read doubled points and the eight-edge copied outline."""
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{i}') for i in (183,203,825)]
from arrays import u16,u32,inputs
from check_hexagon_line_bias import get_arrays
from feature_nodes import candidates,features_tag,xml

SHA='4803f393c2928c7ea77815e6bda2b3feb954190fb1f4b2448858d1b890ce6101'
T=1e-9
def geometry(b,G,arc,Q,expected_construction,offset=0.):
    XY=[struct.unpack_from('<2d',b,p[3]+2) for p in G[2]]
    hits=[]
    for j,p in enumerate(G[4 if arc else 3]):
        if bool(u32(b,p[4])&1)!=expected_construction:
            continue
        a,z=struct.unpack_from('<HH',b,p[3])
        C=(u16(b,p[2]),) if arc else ()
        match=[]
        for row in ((a,z,*C),(z,a,*C)):
            if max(row)>=len(XY):
                continue
            e=max(math.dist((x+offset,y),XY[k]) for (x,y,*_),k in zip(Q,row))
            match.append(e)
        if match and min(match)<=T:
            hits.append([j,u32(b,p[1]),u32(b,p[1]+4),min(match)])
    return hits

def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha']==SHA)
    s=next(s for s in f['streams'] if s['id']==9)
    b=s['data']
    assert s['type']=='Config-N-ResolvedFeatures' and f['version']==16000
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    M={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    K={j:(p,M[j,n]) for p,z,j,n in candidates(b,features_tag(b)) if (j,n) in M}
    assert K[127]==(156587,'Sketch') and K[303]==(251650,'Sketch')
    X={x[0]:x for x in get_arrays(b,16000)}
    source,local=X[156770],X[251835]
    assert source[0]>K[127][0] and source[1]<K[303][0] and local[0]>K[303][0]
    a=265204
    assert u16(b,a)==8 and b[a-48:a-24]==b[a-24:a]
    mid=struct.unpack_from('<3d',b,a-48)
    fields=[]
    rows=[]
    counts=Counter()
    edges=[]
    def add(x,y,name):
        assert x<y
        fields.append([SHA[:8],s['id'],x,y,'roundedBackup.'+name])
    add(a-48,a-24,'leftMidpointMetres')
    add(a-24,a,'leftMidpointCopyMetres')
    add(a,a+2,'outlineCount')
    p=a+2
    for j in range(8):
        assert b[p:p+10]==bytes.fromhex('e781e9812d8002000000')
        owner,second,t,slot=struct.unpack_from('<IIHH',b,p+85)
        arc=t==0x81fd
        assert (owner,second,t)==(127,1768748051,0x81fd if j%2 else 0x81ef)
        assert slot==(12+j//2 if arc else 13+j//2)
        assert u16(b,p+171)==(0x8689 if arc else 0x83fb)
        locs=[p+k for k in ((175,201,239) if arc else (175,201))]
        Q=[struct.unpack_from('<3d',b,v) for v in locs]
        assert all(u16(b,v-2)==0x81ed for v in locs) and all(q[2]==0. for q in Q)
        now=geometry(b,local,arc,Q,True)
        old=geometry(b,source,arc,Q,False)
        assert now and old and not geometry(b,local,arc,Q,False)
        assert not geometry(b,source,arc,Q,True)
        assert all(not geometry(b,G,arc,Q,mode,1e-6) for G,mode in ((local,True),(source,False)))
        direct=any(o[0]==slot for o in old)
        counts['directSourceSlot']+=direct
        counts['sourceRows']+=bool(old)
        counts['localRows']+=bool(now)
        counts['sourceAliases']+=len(old)>1
        counts['localAliases']+=len(now)>1
        counts['backupVectors']+=len(Q)
        rad=None
        if arc:
            ra,rb=(math.dist(q,Q[2]) for q in Q[:2])
            assert abs(ra-rb)<=T and abs(ra-.009)<=T
            A=[x-y for x,y in zip(Q[1],Q[2])]
            B=[x-y for x,y in zip(Q[0],Q[2])]
            w=math.atan2(A[0]*B[1]-A[1]*B[0],A[0]*B[0]+A[1]*B[1])
            assert abs(w+math.pi/2)<=1e-12
            rad=[min(ra,rb),abs(ra-rb),w]
        v,w=Q[:2]
        edges.append((w,v) if arc else (v,w))
        e=p+(271 if arc else 233)
        add(p,p+10,'referenceHeaderWordsUnknown')
        add(p+10,p+85,'referenceBodyUnknown')
        add(p+85,p+89,'sourceSketchId')
        add(p+89,p+93,'sourceWordUnknown')
        add(p+93,p+95,'arcHandleTag' if arc else 'lineHandleTag')
        add(p+95,p+97,'handleSlotUnresolved')
        add(p+97,p+171,'betweenReferenceAndBackupUnknown')
        add(p+171,p+173,'arcBackupTag' if arc else 'lineBackupTag')
        q=p+173
        for k,at in enumerate(locs):
            if q<at-2:
                add(q,at-2,'pointBridgeUnknown')
            add(at-2,at,'backupPointTag')
            add(at,at+24,'arcCentreMetres' if k==2 else 'endPointMetres')
            q=at+24
        add(q,e,'backupTailUnknown')
        rows.append([p,e,'arc' if arc else 'line',slot,locs,rad,old,now])
        p=e
    assert p==267222 and struct.unpack_from('<8I',b,p)==tuple(range(9,17))
    add(p,p+32,'nextEightWordsUnknown')
    joins=[math.dist(q[1],w[0]) for q,w in zip(edges,edges[1:]+edges[:1])]
    assert max(joins)<=T
    mids=[math.dist(mid,[(a+z)/2 for a,z in zip(*edge)]) for edge in edges]
    assert [j for j,e in enumerate(mids) if e<=T]==[4]
    assert counts=={'directSourceSlot':2,'sourceRows':8,'localRows':8,
                    'sourceAliases':8,'localAliases':8,'backupVectors':20}
    dest.write_text(json.dumps(dict(file=SHA,stream=s['id'],save=16000,source=127,receiving=303,
                                    countAt=a,range=[a-48,p+32],joinsMetres=joins,midpointErrorMetres=mids[4],
                                    counts=counts,rows=rows,fields=fields),sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
