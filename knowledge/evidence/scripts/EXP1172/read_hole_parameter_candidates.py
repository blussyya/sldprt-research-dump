"""Read only typed scalar fields in a Hole Wizard owner or its indexed child."""
from collections import Counter,defaultdict
import json,math,struct,sys
from pathlib import Path

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{x}')for x in (183,203,458)]
from arrays import inputs
from feature_nodes import xml,candidates,features_tag
from named_scalars import generic
ERROR=(AssertionError,IndexError,ValueError,struct.error)
SHIFTS=(-4,-2,0,2,4,6,8,10)


def main(root,maps,proof):
    jobs=defaultdict(set)
    for x in json.loads(proof.read_text())['candidates']:
        if any(w['eqSlot'] for w in x['matched']) or any(w['mode']=='flipU' for w in x['alternate']):
            jobs[x['file'],x['stream']].add(x['owner'])
    C=Counter()
    rows=[]
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        K=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        prepared=[(s,jobs.pop((h,s['id'])))for s in f['streams']if (h,s['id'])in jobs]
        if not prepared:continue
        names={int(e.get('id')):e for e in xml(K) if e.get('id')and e.get('Name')}
        for s,owners in prepared:
            b=s['data']
            try:
                tag=features_tag(b)
                raw=sorted(candidates(b,tag))
                dims=list(generic(b,tag,c))
            except ERROR:
                C['unreadableArchives']+=1
                continue
            index=defaultdict(list)
            for j,(a,z,i,n) in enumerate(raw):
                if i in names and names[i].get('Name')==n:
                    index[i].append((a,raw[j+1][0]if j+1<len(raw)else len(b)))
            for owner in sorted(owners):
                C['owners']+=1
                assert names[owner].tag=='HoleWizard'
                placements=[int(x)for x in (names[owner].get('DissectableChildren')or'').split(',')if x.isdecimal()]
                values=[]
                for target in [owner]+placements:
                    if len(index[target])!=1:continue
                    start,stop=index[target][0]
                    for p,end,v,dim,kind in dims:
                        if not start<p<stop:continue
                        store=[]
                        for dx in SHIFTS:
                            if end<=v+dx and v+dx+8<=stop:
                                v0=struct.unpack_from('<d',b,v+dx)[0]
                                if math.isfinite(v0) and 1e-10<abs(v0)<=2*math.pi:
                                    store.append([dx,v0])
                        if store:
                            values.append(dict(role='owner' if target==owner else 'child',feature=target,
                                               at=p,valueAt=v,dim=dim,kind=kind,candidates=store))
                C['ownersWithDimension']+=bool(values)
                C['finiteScalarCandidates']+=len(values)
                rows.append(dict(file=h,stream=s['id'],code=c,owner=owner,values=values))
    assert not jobs
    print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda q:(q['file'],q['stream'],q['owner']))),sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
