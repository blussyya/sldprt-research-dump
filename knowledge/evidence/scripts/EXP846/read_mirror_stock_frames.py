"""EXP-846. Read six copied plane frames and the mirror placement."""
import gzip
import json
import math
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP170'))
from names import inputs,candidates,features_tag


def text(b,a):
    assert b[a:a+3]==bytes.fromhex('ff fe ff')
    z=a+4+2*b[a+3]
    return z,b[a+4:z].decode('utf-16le')


def cls(b,a,c):
    tag,version,n=struct.unpack_from('<HHH',b,a)
    assert (tag,version,n)==(65535,1,len(c))
    z=a+6+n
    assert b[a+6:z]==c
    return z


def fs(b,a,n):
    return struct.unpack_from(f'<{n}d',b,a)


def u32(b,a):
    return struct.unpack_from('<I',b,a)[0]


def copy(b,a,l,z,n):
    assert fs(b,a,n)==fs(l,z,n)
    return sum(b[a+8*j:a+8*j+8]==l[z+8*j:z+8*j+8] for j in range(n))


def inspect(f):
    streams={s['type']:s for s in f['streams']}
    RF=streams['Config-N-ResolvedFeatures']
    LW=streams['Config-N-LWDATA']
    assert (f['version'],RF['id'],LW['id'],streams['Config-N-StockBodies']['id'])==(17000,9,6,10)
    x=ET.fromstring(streams['Features']['data'])
    l=lambda q:q.tag.rsplit('}',1)[-1]
    e,=[q for q in x.iter() if l(q)=='swExtFeature' and q.get('swFeatureType')=='MirrorStock']
    m,=[q for q in x.iter() if l(q)=='swModel' and q.get('id')==e.get('swModelRef')]
    g,=[q for q in x.iter() if l(q)=='swFile' and q.get('id')==m.get('swFileRef')]
    assert g.get('swPath')
    root=int(e.get('swID'))
    linked=int(e.get('id'))
    model=int(m.get('id'))
    b=RF['data']; L=LW['data']
    a=107851
    assert struct.unpack_from('<H',b,a-2)[0]==model
    c=cls(b,a,b'moDerivedFeatRef_w')
    h=110911
    j=cls(b,h,b'moPlaneRef_w')
    assert struct.unpack_from('<H',b,c+6)[0]==struct.unpack_from('<H',b,j+6)[0]==linked==4
    assert text(b,c+12)[1]==text(b,j+12)[1]==e.get('swConfigurationName')
    assert u32(b,111113)==root==36
    exact_roots={k for p,_,k,_ in candidates(b,features_tag(b)) if p<a}
    assert root in exact_roots
    ranges=json.loads(gzip.decompress((BASE/'EXP175/ranges.json.gz').read_bytes()))
    _,_,q=next(v for v in ranges if v[:2]==[f['sha'][:8],LW['id']])
    pos={k:p for typ,k,_,p,_ in q if typ=='plane'}
    fields=[
        [a-2,a,'mirrorStock.modelLink'],
        [a,c,'mirrorStock.derivedReferenceClass'],
        [c+6,c+8,'mirrorStock.externalFeatureLink'],
        [c+12,text(b,c+12)[0],'mirrorStock.externalConfiguration'],
        [h,j,'mirrorStock.planeReferenceClass'],
        [j+6,j+8,'mirrorStock.externalFeatureLink'],
        [j+12,text(b,j+12)[0],'mirrorStock.externalConfiguration'],
        [111113,111117,'mirrorStock.localFeature'],
    ]
    cases=[]
    for i in range(6):
        p=108156+i*469
        k=u32(b,p-63)
        assert k==39+i and k in exact_roots
        t=pos[k]
        o=fs(b,p-49,3); n=fs(b,p-25,3); R=fs(b,p,9); T=fs(b,p+72,3)
        assert b[p-1]==1
        assert n==R[2::3]
        assert o==tuple(-sum(R[j*3+h]*T[h] for h in range(3)) for j in range(3))
        assert math.isclose(math.hypot(*n),1,abs_tol=1e-14)
        shifted=0
        for wrong in (-2,-1,1,2):
            shifted+=int(fs(b,p+wrong,9)==fs(L,t+140,9))
        assert not shifted
        exact=[copy(b,p-49,L,t+12,3),copy(b,p-25,L,t+36,3),copy(b,p,L,t+140,9),
               copy(b,p+72,L,t+220,3),copy(b,p+105,L,t+264,4)]
        cases.append([k,p,t,exact])
        fields.extend([[p-63,p-59,'mirrorStock.derivedPlaneId'],
                       [p-49,p-25,'mirrorStock.derivedPlaneOrigin'],
                       [p-25,p-1,'mirrorStock.derivedPlaneNormal'],
                       [p-1,p,'mirrorStock.derivedPlaneRotationPresent'],
                       [p,p+72,'mirrorStock.derivedPlaneRotation'],
                       [p+72,p+96,'mirrorStock.derivedPlaneInverseTranslation'],
                       [p+105,p+137,'mirrorStock.derivedPlaneLimits']])
    o=fs(b,111181,3); t=fs(b,111230,3); n=fs(b,cases[-1][1]-25,3)
    assert o==fs(L,pos[44]+12,3) and t==tuple(-v for v in o)
    assert o!=fs(L,pos[39]+12,3)
    fields.extend([[111181,111205,'mirrorStock.placementOrigin'],
                   [111230,111254,'mirrorStock.placementOppositeTranslation']])
    return dict(file=f['sha'],stream=RF['id'],lw=LW['id'],save=f['version'],owner=root,
                ownerLink=linked,modelLink=model,stock=10,mirrorPlane=44,planes=cases,
                fields=sorted(fields),origin=o,normal=n)


def main():
    root,maps,output=map(Path,sys.argv[1:])
    f=next(f for f in inputs(root,maps) if f['sha'][:8]=='2300f35c')
    s=json.dumps(inspect(f),sort_keys=True,separators=(',',':'))+'\n'
    if str(output)=='-':
        print(s,end='')
    else:
        output.write_text(s)


if __name__=='__main__':
    main()
