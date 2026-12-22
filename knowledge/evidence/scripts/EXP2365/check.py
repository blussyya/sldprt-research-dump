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
        d={0:'degrees'} if k.endswith('Angular') else {0:'millimetres',1:'centimetres',2:'metres',3:'inches',4:'feet'}
        rs[k]=dict(state='typed i4',code=val,checkedName=d.get(val))
    return rs

scales={0:('millimetres',Q(1,1000)),1:('centimetres',Q(1,100)),2:('metres',Q(1)),
        3:('inches',Q(127,5000)),4:('feet',Q(381,1250))}
def verify(r,root,xml):
    code=xml.get('SW_UnitsLinear',{}).get('code')
    if code not in scales:return {'status':'no supported typed document length'}
    if not r['noTransformInstanceAssemblyRecords'] or not r['bodyRefInstanceLiteralShortNull']:
        return {'status':'native placement or reference-instance guard refused'}
    faces=r['unitsNative'];cap=[x for x in faces if x['kind']=='PLANE'];cyl=[x for x in faces if x['kind']=='CYLINDER']
    if len(cap)!=2 or len(cyl) not in (1,2):return {'status':'not two caps and one or two cylinders'}
    ids={t for x in cyl for t in x['feature']}
    if len(ids)!=1:return {'status':'ambiguous native cylinder extrusion feature'}
    fid,=ids
    if any(x['feature']!=[fid] for x in cyl):return {'status':'not every cylinder names the feature'}
    ex=[x for x in root.iter() if tag(x)=='Extrusion' and x.get('id')==str(fid)]
    if len(ex)!=1:return {'status':'no unique typed extrusion keyword'}
    ds=[x for x in ex[0] if tag(x)=='Dimension' and x.get('Name')=='D1']
    if len(ds)!=1 or not ds[0].text or not re.fullmatch(r'[0-9]+(?:[.,][0-9]+)?',ds[0].text):
        return {'status':'no unique plain positive D1 keyword'}
    label=Q(ds[0].text.replace(',','.'))
    if label<=0:return {'status':'no unique plain positive D1 keyword'}
    a=vec(cyl[0]['axis'])
    axis=[vec(x['axis']) for x in (cap+cyl)]
    if dot(a,a)!=1 or any(dot(v,v)!=1 or abs(dot(a,v))!=1 for v in axis):
        return {'status':'non-unit or non-parallel cap axis guard'}
    faceBy={x['face']:x for x in faces}
    links=[]
    for ring in r['rings']:
        A=vec(ring['normal']); X=vec(ring['xAxis']);C=vec(ring['centre']);R,=vec(ring['radius'])
        if dot(A,A)!=1 or dot(X,X)!=1 or dot(A,X)!=0 or R<=0 or abs(dot(A,a))!=1:
            return dict(status='literal rim frame refused')
        ff=[faceBy[u['face']] for u in ring['uses']]
        if {f['kind'] for f in ff}!={'PLANE','CYLINDER'}:
            return dict(status='not direct cylinder to cap ring')
        plane,=[f for f in ff if f['kind']=='PLANE'];wall,=[f for f in ff if f['kind']=='CYLINDER']
        cp=diff(C,vec(plane['origin']));cw=diff(C,vec(wall['origin']))
        if dot(cp,a)!=0 or dot(cw,cw)!=dot(cw,a)**2 or vec(wall['radius'])!=(R,):
            return dict(status='literal rim on its cylinder and plane refused')
        links.append([ring['edge'],ring['circle'],plane['face'],wall['face']])
    if len(links)!=2*len(cyl) or any(sum(z[2]==f['face'] for z in links)!=len(cyl) for f in cap):
        return dict(status='incomplete ordinary literal ring roster')
    extent=abs(dot(diff(vec(cap[1]['origin']),vec(cap[0]['origin'])),a))
    unit,scale=scales[code];scaled=label*scale
    rounded=Q(float(scaled))
    cand=[c for c,(_,p) in scales.items() if extent==Q(float(label*p))]
    pstar=extent==rounded
    return dict(status='exact rounded native length witness' if pstar and cand==[code] else 'stored cap separation disagrees or unit ambiguous',
                feature=fid,dimension='D1',keywordDisplayMagnitude=str(label),documentUnit=unit,
                capFaces=[x['face'] for x in cap],exactRimOwnership=links,cylinderFaces=[x['face'] for x in cyl],
                exactScaleRational=str(scale),nativeExtentExactlyRoundedMetres=pstar,nativeExtentEqualsExactDecimal=extent==scaled,
                matchingCandidateDocumentEnums=cand,
                nativeExtentMetreBinary64=struct.pack('>d',float(extent)).hex() if extent==Q(float(extent)) else None)
rr=[]
for z in json.load(sys.stdin):
    dd=z.pop('metadata',{})
    raw=z.pop('unitsNative',None)
    rings=z.pop('rings',[])
    kw=None
    xml=display(ET.fromstring(out(dd['ISolidWorksInformation.xml']))) if 'ISolidWorksInformation.xml' in dd else {}
    if 'KeyWords' in dd:
        qq=out(dd['KeyWords']);kw=ET.fromstring(qq if qq.startswith(b'<') else qq[1:])
    if z.get('reason'):w=dict(status=z['reason'])
    else:
        assert raw and kw is not None
        w=verify(z|dict(unitsNative=raw,rings=rings),kw,xml)
    rr.append(z|dict(typedDocumentLength=xml.get('SW_UnitsLinear'),verdict=w,metadataDigests={k:v['digest'] for k,v in dd.items()}))
assert len(rr)==35
print(json.dumps(sorted(rr,key=lambda x:x['h']),sort_keys=True,separators=(',',':')))
