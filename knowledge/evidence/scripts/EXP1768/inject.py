"""Join older exact archived endpoints by complete frame and native identity."""
import hashlib
import json
import lzma
from pathlib import Path
import sys

base, inc, evidence, children, curves = map(Path,sys.argv[1:])
ranges={}
for n,d in [(1742,children),(1719,curves)]:
    raw=d.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==(evidence/f'EXP{n}/delta.sha256').read_text().strip()
    for h,i,j,v in json.loads(raw):
        k=f'{h}:{i}:{j}'
        ranges.setdefault(k,[]).extend([[a,z,tag] for a,z,tag,p,q in v if tag.startswith(('localTRIMMED_CURVE.basis_curve.','localTRIMMED_CURVE.owner.'))])
known={}
for n in [1699,1706]:
    prior=json.loads(lzma.decompress((evidence/f'EXP{n}/proof.json.xz').read_bytes()))
    for f in prior['frames']:
        k=f"{f['h'][:8]}:{f['stream']}:{f['frame']}"
        q=known.setdefault(k,[f['expandedDigest'],f['streamDigest'],f['h'],f['code'],f['config'],[]])
        assert q[:5]==[f['expandedDigest'],f['streamDigest'],f['h'],f['code'],f['config']]
        for r in f['rows']:
            fields=r.get('fieldOffsets')
            if not fields or not all(fields.get(p) for p in ('param1','param2')):continue
            matched=r['status'] in ('exact finite LINE cut','exact finite rational B-curve cut')
            basis=r.get('line',r.get('curve'))
            order=r.get('sourceParameterOrderSign',r.get('normalizedExplicitParameterOrder'))
            q[-1].append([n,r['trim'],basis,r['edge'],r['body'],r['trimSense'],r.get('lineSense',r.get('curveSense')),
                           r['finOrder'],matched,order,r.get('parameterOrderAgreesSenses'),fields['param1'],fields['param2']])
source=base.read_text()
a='function inspect(bytes,g,r){'
b='const checked=[...spans.values()].sort((a,b)=>a[0]-b[0]),edits=[],excluded={};'
c='assignmentDigest,notes,excluded,refused};'
call='inspect(xt,g,t)'
assert all(source.count(x)==1 for x in (a,b,c,call))
prefix='const trimEarlier='+json.dumps(known,separators=(',',':'))+';\nconst trimPrior='+json.dumps(ranges,separators=(',',':'))+';\n'
sys.stdout.write(source.replace(call,'inspect(xt,g,{...t,streamDigest:proof.streamDigest,config:proof.config})').replace(a,prefix+a).replace(b,inc.read_text()+b).replace(
 c,'assignmentDigest,notes,excluded,refused,trimRoles,trimReject,trimCounts,trimControls};'))
