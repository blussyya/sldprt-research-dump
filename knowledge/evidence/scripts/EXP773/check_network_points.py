from collections import Counter,defaultdict
import json,math,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml

T=1e-9
def get(b,p):
    return struct.unpack_from('<3d',b,p)
def is_point(p,a):
    return math.dist(p,a)<=T
def endpoints(a,z,p,q):
    return (is_point(a,p) and is_point(z,q)) or (is_point(a,q) and is_point(z,p))

((cfg,history),)=json.load(open(sys.argv[3]))['rows']
assert cfg==1
sheets=[face for _phase,_stage,attrs,faces,_body in history for face in faces]
assert len(sheets)==4
state_edges=[]
for s in sheets:
    group,=s[5]
    assert len(group)==4
    E={r[0]:r[5] for r in group}
    assert len(E)==4 and all(len(x)==2 for x in E.values())
    state_edges.append(E)
cases={v[0]:v for v in json.load(open(sys.argv[4]))['ranges']}
out=[]
C=Counter()
F=[]
for part in inputs(*map(Path,sys.argv[1:3])):
    if part['sha'] not in cases:
        continue
    _sha,code,i,begin,end,rows=cases[part['sha']]
    assert code==part['version']==16000
    kw=next(s for s in part['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    names={(int(v.get('id')),v.get('Name')):v.tag for v in xml(kw) if v.get('id') and v.get('Name')}
    s=next(s for s in part['streams'] if s['id']==i)
    b=s['data']
    points=defaultdict(list)
    nodes=[(a,j,names[j,n]) for a,_,j,n in candidates(b,features_tag(b)) if (j,n) in names]
    for j,(x,body,ref,z,selector,_delta) in enumerate(rows):
        limit=rows[j+1][0] if j+1<len(rows) else end
        source,=struct.unpack_from('<I',b,ref+83)
        associated,=[n for n in nodes if n[1]==source and n[2]=='Sketch']
        assert associated[0]<begin
        at=ref+(360 if selector==1 else 452)
        assert z<at+24<=limit
        assert b[at-16:at]==bytes(12)+bytes([255])*4
        value=get(b,at)
        C['checkedSlots']+=1
        if value[:2]==(0,1) and math.isnan(value[2]):
            assert b[at:at+16]==struct.pack('<2d',0,1) and b[at+16:at+24]==bytes([0]+[255]*7)
            C['alternateSlotShape']+=1
            continue
        assert all(math.isfinite(v) for v in value)
        u,w=struct.unpack_from('<dI',b,at+24)
        assert u in (0,0.5) and w==1
        if value==(0,0,0):
            C['zeroPointSlots']+=1
            continue
        points[selector].append((j,at,value))
        C['nonzeroCheckedPointSlots']+=1
    for selector,selected in sorted(points.items()):
        (r0,a,x),(r1,z,y)=selected
        matches=[]
        for E in state_edges:
            hit,=[j for j,(p,q) in E.items() if endpoints(x,y,p,q)]
            p,q=E[hit]
            C['samePairAt1nm']+=1
            C['shiftedPairMatches']+=sum(endpoints(get(b,a+j),get(b,z+j),p,q) for j in (-2,2))
            matches.append(hit)
        assert len(set(matches))==1
        other=[v[2] for v in points[3-selector]]
        C['wrongSelectorMatches']+=sum(endpoints(*other,*E[matches[0]]) for E in state_edges)
        F.extend([[part['sha'][:8],i,a,a+24],[part['sha'][:8],i,z,z+24]])
        out.append([selector,r0,r1,a,z,matches[0],associated[0],source])
assert len(out)==2 and C['checkedSlots']==14
print(json.dumps(dict(counts=C,rows=out,fields=F),indent=2,sort_keys=True))
