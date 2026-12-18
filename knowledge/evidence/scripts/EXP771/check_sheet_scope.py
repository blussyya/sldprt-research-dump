from pathlib import Path
import json,struct,sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (179,183,203)]
from arrays import inputs
from config import second,walk
from feature_nodes import candidates,features_tag,xml

def declaration(name):
    n=name.encode()
    return b'\xff\xff'+struct.pack('<HH',1,len(n))+n

CONF,=json.load(open(sys.argv[4]))['rows']
CLASSES=dict(CONF[4])
HELPER,=[r for r in json.load(open(sys.argv[3]))['rows'] if r[0]=='d0d61cde']
out=[]
for f in inputs(*map(Path,sys.argv[1:3])):
    if not f['sha'].startswith('d0d61cde'):
        continue
    assert f['version']==16000
    ss={s['type']:s for s in f['streams']}
    b=ss['Config-N-ResolvedFeatures']['data']
    g=ss['Config-N']
    assert g['name']==CONF[1] and struct.unpack_from('<I',b)[0]==CONF[3]
    spans=[]
    walk(g['data'],second(g['data'],struct.unpack_from('<I',g['data'],14)[0]),16000,spans,'d0d61cde',g['id'])
    kw=ss.get('KeyWords') or ss['KeyWords__ZLB']
    names={(int(v.get('id')),v.get('Name')):v.tag for v in xml(kw) if v.get('id') and v.get('Name')}
    nodes=sorted((x,k) for x,_,k,v in candidates(b,features_tag(b)) if (k,v) in names)
    owner,=[x for x,k in nodes if k==196]
    assert b[owner-len(declaration('moMoveCopyBody_c')):owner]==declaration('moMoveCopyBody_c')
    after,*_= [x for x,k in nodes if x>owner]
    stop=HELPER[3]
    assert owner<stop<after
    d=declaration('moCompSurfaceBody_c')
    found=[x for x in range(owner,stop) if b.startswith(d,x)]
    earlier,=found
    initial=earlier+len(d)
    later=HELPER[6]
    class_tag,short=struct.unpack_from('<HH',b,later)
    assert class_tag>=0x8000 and CLASSES[short&0x7fff]=='moUnitComponent_c'
    assert struct.unpack_from('<H',b,initial)[0]==short
    E,L=initial+2,later+4
    width=79
    assert b[E:E+width]==b[L:L+width] and b[E+43:E+59]==bytes([255])*16
    assert struct.unpack_from('<H',b,E)[0]==2
    first,second_atom=struct.unpack_from('<II',b,E+7)
    assert first==second_atom==118
    found,=[q for q in spans if q[2]=='atom' and q[-1]==first]
    face_tag,=struct.unpack_from('<H',b,E+width)
    assert CLASSES[face_tag&0x7fff]=='moFaceRef_c'
    F=E+width+2
    assert struct.unpack_from('<III',b,F)==(1,0,6)
    assert struct.unpack_from('<ddH',b,F+20)==(1e100,1e100,0)
    alias=class_tag&0x7fff
    old_face=alias+3
    ref,n,kind=struct.unpack_from('<HII',b,L+width)
    assert ref==old_face and (n,kind)==(1,first)
    assert all(struct.unpack_from('<H',b,L+width+j)[0]!=old_face for j in (-2,2))
    source,=[x for x,k in nodes if k==195]
    assert source<owner
    out.append(dict(
        stream=HELPER[1],cfgStream=g['id'],atomId=first,atomOffset=found[:2],
        sourceFeature=195,sourceFeatureNode=source,moveFeature=196,moveFeatureNode=owner,
        earlierBody=earlier,earlierBodyComponent=[E,E+width],reusedBody=later,
        reusedBodyComponent=[L,L+width],earlierFace=[E+width,F+38,face_tag&0x7fff,old_face],
        reusedFaceRef=[L+width,ref],surfaceBodyClass=alias))
assert len(out)==1
print(json.dumps(out[0],indent=2,sort_keys=True))
