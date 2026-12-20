"""Verify each new LocalBodies curve basis and child slots against the checked union."""
from collections import Counter,defaultdict
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
import json
import lzma
from pathlib import Path
import sys

S,R,raw,prior_oncurve,prior_fin,extended,prior_chart,prior_vertex,definitions,prior_line,prior_angle,prior_mixed,prior_scale,prior_shared,prior_sp,prior_surface,prior_domains,prior_plane,prior_nonplane,dest=map(Path,sys.argv[1:])
spec=spec_from_file_location('prior_union',S/'EXP1693/union.py')
union=module_from_spec(spec)
spec.loader.exec_module(union)
load=union.load
key=union.key
base={key(r):r for r in load(S/'EXP1670/proof.json.xz')['frames']}
scope={key(r):r for r in load(S/'EXP1681/current-scope.json.xz')}
old=load(S/'EXP1691/proof.json.xz')
new=load(raw)
added={}
for r in new['frames']:
    added[key(r)]=tuple(r.pop(k) for k in ('vertexRoles','vertexReject','vertexCounts','vertexControls'))
assert new==old and len(base)==len(scope)==len(added)==289
specs=[('geometry',1670),('topology',1681),('syntax',1685),('attributes',1687),
       ('face-sense',1739),('line-sense',1737),('type-ids',1732),('vertex-shell-heads',1729),('attribute-links',1724),('loop-face',1718),('definitions',1712),('extended-ids',1707),('values',1703),('precision',1690),('carriers',1691),('generic',1694),('node-ids',1698)]
indices=[union.Index(name,S/f'EXP{n}/proof.json.xz',({1707:extended,1712:definitions}.get(n,R/f'{name}.ndjson')),base) for name,n in specs]
short={(h[:8],i,j):(h,i,j) for h,i,j in base}
chart_scope={}
chart_proof={key(r):r for r in load(S/'EXP1689/proof.json.xz')['frames']}
for h,i,j,spans in load(S/'EXP1689/overlay.json'):
    k=short[h,i,j]
    f=chart_proof[k]
    assert all(f[x]==base[k][x] for x in ('bytes','offsets','streamDigest','expandedDigest','code','config'))
    assert [[a,z,role,1689,'plain'] for a,z,role in f['candidateSpans']]==spans
    chart_scope[k]=spans
assert chart_scope.keys()==chart_proof.keys()
b=lzma.decompress((S/'EXP1692/delta.json.xz').read_bytes())
assert sha256(b).hexdigest()==load(S/'EXP1692/counts.json')['deltaSHA256']
assert all((h,i,j) not in short for h,i,j,_ in json.loads(b))
alias=load(S/'EXP1697/proof.json.xz')
alias_scope=defaultdict(list)
for h,i,j,v in alias['rows']:
    assert v['reason'] is None and v['width']==2
    alias_scope[h,i,j].append([v['at'],v['at']+v['width'],'localCarrier.EDGE.curve.sameBodyOnCurveRingAlias'])
assert sum(map(len,alias_scope.values()))==43
oc=prior_oncurve.read_bytes()
assert sha256(oc).hexdigest()==(S/'EXP1700/delta.sha256').read_text().strip()
oc_ranges={short[h,i,j]:[x[:3] for x in spans] for h,i,j,spans in json.loads(oc)}
assert oc_ranges.keys()==base.keys()
assert sum(z-a for rs in oc_ranges.values() for a,z,*_ in rs)==132216
fin=prior_fin.read_bytes()
assert sha256(fin).hexdigest()==(S/'EXP1704/delta.sha256').read_text().strip()
fin_ranges={short[h,i,j]:[x[:3] for x in spans] for h,i,j,spans in json.loads(fin)}
assert fin_ranges.keys()==base.keys()
assert sum(z-a for rs in fin_ranges.values() for a,z,*_ in rs)==198330

def sparse(n,p,expected_bytes,expected_slots,expected_frames):
    raw=p.read_bytes()
    assert sha256(raw).hexdigest()==(S/f'EXP{n}/delta.sha256').read_text().strip()
    result={}
    for h,i,j,v in json.loads(raw):
        k=short[h,i,j]
        assert k not in result and all(len(x)==5 and x[-2:]==[n,'plain'] for x in v)
        result[k]=v
    assert sum(bool(x) for x in result.values())==expected_frames
    assert sum(map(len,result.values()))==expected_slots
    assert sum(z-a for rows in result.values() for a,z,*_ in rows)==expected_bytes
    return result

vertex=sparse(1708,prior_vertex,245880,122940,271)
axial=sparse(1709,prior_chart,32,4,1)
line=sparse(1714,prior_line,194366,96675,260)
angle=sparse(1715,prior_angle,2672,334,7)
mixed=sparse(1719,prior_mixed,216018,102630,150)
scale=sparse(1721,prior_scale,216,27,1)
shared=sparse(1725,prior_shared,60610,25664,62)
sp=sparse(1726,prior_sp,19696,2462,33)
surface=sparse(1731,prior_surface,29876,12576,41)
domains=sparse(1733,prior_domains,43376,2711,18)
plane=sparse(1735,prior_plane,68540,34250,258)
nonplane=sparse(1738,prior_nonplane,65048,32309,141)

counts=Counter()
by_code=Counter()
controls=Counter()
widths=Counter()
labels=Counter()
rows=[]
applied=[]
indexTotal=Counter()
for k,q in sorted(added.items()):
    candidates,refused,counts0,controls0=q
    sc=scope[k]
    h,i,j=k
    static=[[a,z,label] for a,z,label,*_ in sc['labels'] if label!='plain']
    overlays=sorted([*static,*[x for ix in indices for x in ix.frame(k)],*chart_scope.get(k,[]),*alias_scope.get(k,[]),*oc_ranges[k],*fin_ranges[k],*vertex.get(k,[]),*axial.get(k,[]),*line.get(k,[]),*angle.get(k,[]),*mixed.get(k,[]),*scale.get(k,[]),*shared.get(k,[]),*sp.get(k,[]),*surface.get(k,[]),*domains.get(k,[]),*plane.get(k,[]),*nonplane.get(k,[])])
    union.checks(overlays,sc['bytes'])
    indexTotal['covered']+=sum(z-a for a,z,*_ in overlays)
    indexTotal['expanded']+=sc['bytes']
    v=[];p=0
    for a,z,label in candidates:
        assert 0<=a<z<=sc['bytes'] and z-a in (1,2,4)
        while p<len(overlays) and overlays[p][1]<=a:
            p+=1
        assert p==len(overlays) or overlays[p][0]>=z
        v.append([a,z,label,1742,'plain'])
        widths[str(z-a)]+=1
        labels[label]+=z-a
        by_code[sc['code']]+=z-a
    widths['bytes']+=sum(z-a for a,z,*_ in v)
    counts.update(counts0)
    controls.update(controls0)
    if v:
        union.checks(v,sc['bytes'])
        applied.append([h[:8],i,j,v])
    rows.append([h,i,j,base[k]['expandedDigest'],len(v),sum(z-a for a,z,*_ in v),
                 sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest(),refused])
stored=(json.dumps(applied,separators=(',',':'))+'\n').encode()
dest.write_bytes(stored)
assert indexTotal['expanded']-indexTotal['covered']==541160
print(json.dumps(dict(counts=counts,byCode=by_code,widths=widths,labels=labels,controls=controls,
                      deltaSHA256=sha256(stored).hexdigest(),frames=rows,framesChanged=len(applied),
                      before=indexTotal['expanded']-indexTotal['covered'],
                      after=indexTotal['expanded']-indexTotal['covered']-widths['bytes']),
                      sort_keys=True,separators=(',',':')))
