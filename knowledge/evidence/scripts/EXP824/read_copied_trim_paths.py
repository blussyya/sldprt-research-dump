"""EXP-824. Read a profile's four chains and typed trim names."""
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B/f'EXP{i}') for i in (183,203,594,790)]
from arrays import arrays,u16,u32
from extrusion_end_headers import feature_header
from feature_nodes import candidates,features_tag,inputs,xml
from verify_template_radii import read_parameter,tag

SHA = '4803f393c2928c7ea77815e6bda2b3feb954190fb1f4b2448858d1b890ce6101'
CLASS = {'R':'moSegmRightTrimEdgeIdRep_c','L':'moSegmLeftTrimEdgeIdRep_c'}
SHORT = {0x9e7e:'R',0x9e87:'L'}

def ring(a,b):
    return any(a[j:]+a[:j]==b for j in range(len(a)))

def main(root,maps,dest):
    f = next(f for f in inputs(root,maps) if f['sha']==SHA)
    s = next(s for s in f['streams'] if s['id']==9)
    b,c = s['data'],f['version']
    assert c==16000 and s['type']=='Config-N-ResolvedFeatures'
    kw = next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    name = {(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
    ids = {i:(a,name[i,n]) for a,z,i,n in candidates(b,features_tag(b)) if (i,n) in name}
    assert ids[478]==(380387,'Sketch') and ids[485]==(413648,'Extrusion')
    assert u16(b,413646)==0x84a5
    G = next(q for q in arrays(b,c) if q[0]==380572)
    XY = [struct.unpack_from('<2d',b,o[3]+2) for o in G[2]]
    P = {u32(b,o[1]):struct.unpack_from('<HH',b,o[3]) for o in G[3] if u32(b,o[1])}
    N = {u32(b,o[1]+4):struct.unpack_from('<HH',b,o[3]) for o in G[3]}
    assert len(P)==len([o for o in G[3] if u32(b,o[1])]) and not G[4]
    A = b.index(tag('suObArray'),411500,411700)
    q = A+len(tag('suObArray'))
    assert q==411577 and u16(b,q)==4
    fields=[]
    def add(a,z,role):
        assert a<z
        fields.append([SHA[:8],s['id'],a,z,'copiedTrimPath.'+role])
    add(A,q,'chainArrayTag')
    add(q,q+2,'chainArrayCount')
    q+=2
    C, shape=[],[]
    for j in range(4):
        p=q+80*j
        assert struct.unpack_from('<HH',b,p)==(0x8378,4)
        keys=list(struct.unpack_from('<4I',b,p+4))
        assert struct.unpack_from('<HII',b,p+20)==(1,j,1)
        assert b[p+30:p+42]==b'\xff'*12
        assert struct.unpack_from('<II',b,p+42)==(5,5)
        assert b[p+50:p+54]==b'\xff\xfe\xff\0'
        L=[P[k] for k in keys]
        assert any(k not in N for k in keys)
        assert all(a[1]==z[0] for a,z in zip(L,L[1:]+L[:1]))
        shape.append([XY[a] for a,_ in L])
        C.append([p,keys])
        add(p,p+2,'chainShortTag')
        add(p+2,p+4,'chainKeyCount')
        add(p+4,p+20,'chainLineP')
        add(p+20,p+22,'chainLeadWordUnknown')
        add(p+22,p+26,'chainOrdinal')
        add(p+26,p+50,'chainWordsUnknown')
        add(p+50,p+54,'chainEmptyCString')
        add(p+54,p+80,'chainTailUnknown')
    assert q+320==411899
    a=b.index(tag(CLASS['R']),q+320,412000)
    assert a==411927 and u16(b,a-2)==69
    add(a-2,a,'trimRowCount')
    rows,counts=[],Counter()
    p=a
    all_keys={k for _,ks in C for k in ks}
    for j in range(69):
        at=p
        w=u16(b,p)
        if w==65535:
            k,=[key for key,n in CLASS.items() if b.startswith(tag(n),p)]
            p+=len(tag(CLASS[k]))
            counts['literalDeclarations']+=1
        else:
            k=SHORT[w]
            p+=2
        ctx,fr,doc,owner,second,k0,tail=struct.unpack_from('<HHH4I',b,p)
        assert (ctx,fr,doc,owner,second,tail)==(7232,0x8042,69,478,1768757158,0)
        rows.append([at,p+22,k,k0])
        counts[k]+=1
        add(at,p,'rightTrimTag' if k=='R' else 'leftTrimTag')
        add(p,p+2,'contextIndexUnresolved')
        add(p+2,p+4,'featureReferenceTag')
        add(p+4,p+6,'documentObjectSlot')
        add(p+6,p+10,'sketchFeatureId')
        add(p+10,p+14,'featureSecondWordUnknown')
        add(p+14,p+18,'matchedLineP' if k0 in all_keys else 'trimKeyUnknown')
        add(p+18,p+22,'trimTailUnknown')
        p+=22
    assert p==413642 and b[p:p+4]==bytes(4) and counts=={'literalDeclarations':2,'R':37,'L':32}
    add(p,p+4,'trimTableTailUnknown')
    K=[]
    for j,(at,keys) in enumerate(C):
        seq={k:[v for _,_,key,v in rows if key==k and v in keys] for k in CLASS}
        assert set(seq['R'])==set(seq['L'])==set(keys)
        assert ring(keys[::-1],seq['R']) and not ring(keys,seq['R'])
        assert ring(keys,seq['L'])==(j!=1)
        assert not ring(keys[::-1],seq['L'])
        K.append([at,keys,seq])
    M=struct.unpack_from('<9d',b,411311)
    T=struct.unpack_from('<3d',b,411383)
    assert b[411310]==1 and struct.unpack_from('<d',b,411407)==(1.,)
    assert max(abs(sum(M[i*3+k]*M[j*3+k] for k in range(3))-(i==j)) for i in range(3) for j in range(3))<1e-12
    add(411311,411383,'checkedRotation')
    add(411383,411407,'checkedInverseOriginMetres')
    p,depth=read_parameter(b,415891,'D1')
    assert (p,depth)==(415923,0.004) and feature_header(b,415196)==(1,0,'shortDimension')
    report=dict(file=SHA,stream=s['id'],save=c,profile=478,extrusion=485,
                range=[a,413642],lists=K,rows=rows,counts=counts,
                pose=[411311,411383],depth=[p,depth],endSpec=415196,fields=sorted(fields))
    if str(dest)=='-':
        print(json.dumps(dict(file=SHA,stream=s['id'],R=M,t=T,shape=shape,depth=depth)))
    else:
        dest.write_text(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
