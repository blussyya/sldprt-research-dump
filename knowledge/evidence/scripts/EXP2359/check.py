import base64, hashlib, json, re, struct, sys
from fractions import Fraction as Q
from pathlib import Path
from xml.etree import ElementTree as ET
s=Path(sys.argv[1])
sys.path.insert(0,str(s/'EXP207'))
from units import table,UNITS

def out(x):
    d=base64.b64decode(x['bytes'])
    assert hashlib.sha256(d).hexdigest()==x['digest']
    return d

def tag(x):return x.tag.split('}')[-1]
def vec(x):return tuple(Q(struct.unpack('>d',bytes.fromhex(v))[0]) for v in x)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def diff(a,b):return tuple(x-y for x,y in zip(a,b))

def display(tree):
    rs={}
    for k in ('SW_UnitsLinear','SW_UnitsDualLinear','SW_UnitsAngular'):
        v=[n for n in tree.iter() if n.get('name')==k]
        if not v:rs[k]=dict(state='absent');continue
        intRows=[n for n in v if len(n)==1 and n[0].tag=='{http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes}i4']
        if len(intRows)!=1:rs[k]=dict(state='no unique typed i4',namedOccurrences=len(v),typedCount=len(intRows),childTypes=[[tag(y) for y in n] for n in v]);continue
        v=intRows
        val=int(v[0][0].text)
        d={0:'degrees'} if k.endswith('Angular') else {0:'millimetres'}
        rs[k]=dict(state='typed i4',code=val,checkedName=d.get(val))
    return rs

def tube_witness(root,faces,xml):
    if not faces:return None
    cap=[x for x in faces if x['kind']=='PLANE'];cyl=[x for x in faces if x['kind']=='CYLINDER']
    assert len(cap)==len(cyl)==2
    ext=[x for x in root.iter() if tag(x)=='Extrusion'];e,=ext;fid=int(e.get('id'))
    assert all(x['feature']==[fid] for x in cyl)
    d,=[x for x in e if tag(x)=='Dimension' and x.get('Name')=='D1']
    assert re.fullmatch(r'[1-9][0-9]*',d.text) and xml['SW_UnitsLinear']['code']==0
    a=vec(cyl[0]['axis']);assert dot(a,a)==1
    other=[vec(x['axis']) for x in (cap+cyl)]
    assert all(dot(v,v)==1 and abs(dot(a,v))==1 for v in other)
    extent=abs(dot(diff(vec(cap[1]['origin']),vec(cap[0]['origin'])),a))
    label=Q(int(d.text));scaled=label/1000
    e0=Q(float(scaled))
    return dict(feature=fid,dimension='D1',keywordDisplayMagnitude=str(label),keywordDisplayUnit='millimetres',
                cylinderFeatureMatch=[x['face'] for x in cyl],capFaces=[x['face'] for x in cap],
                nativeExtentExactlyRoundedMetres=extent==e0,nativeExtentLiteralEqualsExactSI=extent==scaled,
                incompatibleWithUnscaledLabel=extent!=label,
                nativeExtentMetreBinary64=struct.pack('>d',float(extent)).hex() if extent==Q(float(extent)) else None,
                arithmetic='exact projection on source unit axes')

rr=[]
for r in json.load(sys.stdin):
    dd=r.pop('metadata')
    f=r.pop('unitsNative')
    assert set(dd)=={'Definition','Config-0','ISolidWorksInformation.xml','KeyWords'}
    cc=out(dd['Config-0']);d=out(dd['Definition'])
    t=table(cc,r['code'])
    at,_,end,width,follow,tags,slots=t
    assert tags[0][2]=='moLengthUserUnits_c'
    L=[]
    for a,b,v,n in slots:
        if a>=tags[1][0]:break
        assert n=='length' and b-a==width
        L.append(dict(span=[a,b],firstWordBits=cc[a:a+4].hex(),firstWordLE32=v[0],
                      nextWordLE32=v[1],literalF64BitsLE=cc[a+8:a+16].hex(),decimalsWordLE32=v[3]))
    D=display(ET.fromstring(out(dd['ISolidWorksInformation.xml'])))
    kw=out(dd['KeyWords']);kw=ET.fromstring(kw if kw.startswith(b'<') else kw[1:])
    witness=tube_witness(kw,f,D)
    if witness:assert witness['nativeExtentExactlyRoundedMetres'] and witness['incompatibleWithUnscaledLabel']
    rr.append(r|dict(documentXMLUnits=D,configUnitTable=dict(span=[at,end],width=width,follower=follow,lengthRecords=L),
                     definitionLiteralCountedTableMarkerCount=d.count(UNITS),independentDimensionalWitness=witness,
                     keywordDimensionCount=sum(tag(x)=='Dimension' for x in kw.iter()),
                     metadataDigests={k:v['digest'] for k,v in dd.items()}))
assert len(rr)==3 and sum(bool(r['independentDimensionalWitness']) for r in rr)==1
print(json.dumps(sorted(rr,key=lambda r:r['h']),sort_keys=True,separators=(',',':')))
