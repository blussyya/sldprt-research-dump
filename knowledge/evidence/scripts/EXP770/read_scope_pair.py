from pathlib import Path
import json,struct,sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (179,183,199,203)]
from arrays import inputs
from config import second,walk
from source_refs import body_width
from feature_nodes import candidates,features_tag,xml

config,=json.load(open(sys.argv[4]))['rows']
classes=dict(config[4])
helper,=[r for r in json.load(open(sys.argv[3]))['rows'] if r[0]=='4803f393']
out=[]
for f in inputs(*map(Path,sys.argv[1:3])):
    if not f['sha'].startswith('4803f393'):
        continue
    assert f['version']==16000
    files={s['type']:s for s in f['streams']}
    g=files['Config-N']
    r=files['Config-N-ResolvedFeatures']
    assert g['name']==config[1] and r['id']==helper[1]
    assert struct.unpack_from('<I',r['data'])[0]==config[3]
    cfg=g['data']
    assert len(cfg)==config[2]
    spans=[]
    walk(cfg,second(cfg,struct.unpack_from('<I',cfg,14)[0]),16000,spans,'4803f393',g['id'])
    atom_rows={q[-1]:q[:2] for q in spans if q[2]=='atom'}
    b=r['data']
    first=helper[6]
    scopes=[]
    wnd=body_width(16000)
    for at in (first,first+113):
        outer,inner,marker=struct.unpack_from('<HHH',b,at)
        assert classes[outer&0x7fff]=='moCompSolidBody_c'
        assert classes[inner&0x7fff]=='moUnitComponent_c' and marker==2
        a=at+4
        end=a+wnd
        assert b[a+43:a+59]==bytes([255])*16
        x,y=struct.unpack_from('<II',b,a+7)
        face,n=struct.unpack_from('<HI',b,end)
        assert n==3 and 0<face<0x7fff
        words=list(struct.unpack_from('<3I',b,end+6))
        assert words[0]==y and x in atom_rows and y in atom_rows
        assert all(struct.unpack_from('<HH',b,at+j)!=(outer,inner) for j in (-2,2))
        scopes.append([at,a,end,x,y,face,words,atom_rows[x],atom_rows[y]])
    a,z=scopes
    assert a[3:5]==[127,127] and z[3:5]==[132,127]
    assert a[5:7]==z[5:7]
    assert z[0]-(a[2]+18)==12
    kw=files.get('KeyWords') or files['KeyWords__ZLB']
    names={(int(e.get('id')),e.get('Name')):e.tag for e in xml(kw) if e.get('id') and e.get('Name')}
    indexed=[(j,k,names[k,n]) for j,_,k,n in candidates(b,features_tag(b)) if (k,n) in names and k in (493,527)]
    assert len(indexed)==2 and [k for _,k,t in indexed if t=='Extrusion']==[493,527]
    out.append(dict(stream=r['id'],cfgStream=g['id'],bodyScopes=scopes,nativeAtomPair=[z[3],a[3]],indexedModifiers=indexed))
assert len(out)==1
print(json.dumps(out[0],indent=2,sort_keys=True))
