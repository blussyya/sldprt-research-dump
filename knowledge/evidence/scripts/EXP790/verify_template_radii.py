"""EXP-790. Check modern template defaults and effective edge-flange radii."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP784'))
sys.path.insert(0, str(BASE/'EXP170'))
from verify_legacy_sketch import f64, inputs, u16, u32
from names import candidates, features_tag

TARGET={'636b653d':(12000,8,0.001905),'86514282':(14000,9,0.0012),'f6facc43':(18000,9,0.2032)}
BAR=1e-9


def tag(s):
    return struct.pack('<3H',65535,1,len(s))+s.encode()


def is_short(v):
    return 0x8000<=v<0xffff


def read_parameter(b,at,name):
    raw=b'\xff\xfe\xff\x02'+name.encode('utf-16-le')
    assert is_short(u16(b,at)) and b[at+2:at+10]==raw
    header=struct.pack('<4I',0,0x40000000,0xffffffff,0)+b'\xff\xfe\xff\0\0\0'
    assert b[at+10:at+32]==header
    return at+32,struct.unpack_from('<d',b,at+32)[0]


def favorite(b,at):
    literal=tag('moFavoriteHandle_c')
    z=at+len(literal) if b.startswith(literal,at) else at+2
    return (z!=at+2 or is_short(u16(b,at))) and b[z:z+8]==bytes.fromhex('00000000ffffffff')


def main(root,maps,native,dest):
    N={d:(version,states) for d,version,states in map(json.loads,native.read_text().splitlines())}
    seen,fields,rows,counts=set(),[],[],Counter()
    for f in inputs(root,maps):
        d=f['sha'][:8]
        if d not in TARGET or d in seen:
            continue
        seen.add(d)
        code,key,nominal=TARGET[d]
        assert f['version']==code==N[d][0]
        s=next(s for s in f['streams'] if s['id']==key and s['type']=='Config-N-ResolvedFeatures')
        b=s['data']
        def mark(a,z,k):
            fields.append([d,key,a,z,k])
        T=tag('moTemplateSheetMetal_c')
        a=b.index(T)
        E=[q for q in (b.find(tag('moSMBaseFlange_c'),a),b.find(tag('moSolidToSheetMetal_c'),a)) if q>=0]
        end=min(E)
        literal=tag('ThreeDRadiusDim_c')
        field=b.index(literal,a,end)+len(literal)
        assert u32(b,field)==1 and is_short(u16(b,field+4))
        p,value=read_parameter(b,field+6,'D1')
        assert abs(value-nominal)<=BAR and p==field+38
        node=b.index(tag('moScalerParameter_c'),p,end)+len(tag('moScalerParameter_c'))
        j,v=read_parameter(b,node,'D2')
        assert f64(v)==f64(0.5)
        mark(p,p+8,'sheetTemplate.radiusMetres')
        mark(j,j+8,'sheetTemplate.dimensionlessD2')
        copies=[q for q in range(p+350,p+535) if favorite(b,q)
                and b[q-36:q-28]==b[p:p+8] and b[q-12:q-4]==b[p:p+8]]
        fav,=copies
        for off in (-36,-12):
            k=fav+off
            assert b[k-2:k+6]!=b[p:p+8] and b[k+2:k+10]!=b[p:p+8]
            mark(k,k+8,'sheetTemplate.displayRadiusCopy')
        counts['templateDisplayCopies']+=2
        prior=N[d][1]
        control=[state for state in prior if any(abs(radius-value)<=BAR
                 for atom,V in state[3]['radii'] for radius in V)]
        native=[state for state in prior if state[3]['hits']]
        extras=[]
        if d=='86514282':
            assert not control and len(native)==3
            roles={i:(q,z) for q,z,i,name in candidates(b,features_tag(b)) if q>=a}
            base=roles[57][0]
            assert b[base-len(tag('moEdgeFlange_c')):base]==tag('moEdgeFlange_c')
            for i,off in zip((63,69,75,81),(130477,139494,148405,157316)):
                start,z=roles[i]
                if i==63:
                    assert b[start-len(tag('moOneBend_c')):start]==tag('moOneBend_c')
                else:
                    assert is_short(u16(b,start-2)) and u16(b,start-2)==u16(b,roles[69][0]-2)
                assert u32(b,off-38)==1 and u16(b,off-34)==u16(b,field+4)
                q,effective=read_parameter(b,off-32,'D1')
                assert q==off and f64(effective)==f64(0.0019)
                fx=off+549
                assert favorite(b,fx) and u16(b,fx)==u16(b,fav)
                assert all(b[fx+k:fx+k+8]==f64(effective) for k in (-36,-12))
                assert all(b[fx+k-2:fx+k+6]!=f64(effective) for k in (-36,-12))
                mark(q,q+8,'sheetEdgeBend.effectiveRadiusMetres')
                for k in (-36,-12):
                    mark(fx+k,fx+k+8,'sheetEdgeBend.displayRadiusCopy')
                extras.append([i,start,q,fx])
            early,=[x for x in native if all(q[1]==57 for q in x[3]['hits'])]
            assert len(early[3]['hits'])==4
            for _,_,_,state in native:
                assert len(state['hits'])==4
                assert len(state['pairs'])==4
                assert all(math.isclose(min(q),0.0019,abs_tol=BAR,rel_tol=0) and
                           math.isclose(max(q),0.0029,abs_tol=BAR,rel_tol=0) for q in state['pairs'])
            triples=[b[q+k:q+k+24] for i,start,q,fx in extras for k in (31,55)]
            assert len(set(triples))==1 and all(math.isfinite(v) for v in struct.unpack('<3d',triples[0]))
            assert any(v!=0 for v in struct.unpack('<3d',triples[0]))
            counts['sameTripleInEveryOverride']=len(triples)
            counts['overrideScopeRows']+=len(extras)
            counts['overrideNativePairs']+=sum(len(x[3]['pairs']) for x in native)
        else:
            assert len(control)==len(native)==(4 if code==12000 else 1)
            assert all(abs(row[3]-value)<=BAR for state in native for row in state[3]['hits'])
            assert all(abs(row[3]-(value+1e-6))>BAR for state in native for row in state[3]['hits'])
            if code==18000:
                assert [f64(p[3]) for p in native[0][3]['hits']]==[f64(value)]*2
            counts['matchingTemplateNativeStates']+=len(native)
        rows.append(dict(id=d,stream=key,save=code,template=[a,end,p,fav,value,j,v],
                         cylinderStates=[[x[2],x[3]['hits'],x[3]['pairs']] for x in native],
                         overrides=extras, noTemplateMatch=(not control)))
    assert len(rows)==3 and counts['overrideScopeRows']==4
    dest.write_text(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda q:q['save']),fields=sorted(fields)),
                               indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
