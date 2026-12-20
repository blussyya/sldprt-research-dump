from bisect import bisect_right
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys


def read(p):
    return (lzma.open if p.endswith('.xz') else open)(p, 'rt')


def key(x):
    return x['h'],x['stream'],x['frame']


proof=json.load(read(sys.argv[1]))
population={key(r):r for r in proof['frames']}
assert len(population)==14 and len(sys.argv) in (9,11)
stat={key(s):s for s in json.load(read(sys.argv[2]))}
assert len(stat)==289 and population.keys()<=stat.keys()
groups={}
summary={}
for stage, p_path, r_path in zip(('geometry','topology','syntax','attributes'),sys.argv[3::2],sys.argv[4::2]):
    baseline={key(f):f for f in json.load(read(p_path))['frames']}
    assert len(baseline)==289
    local={}
    spans=0
    for line in read(r_path):
        h,i,j,a=json.loads(line)
        k=h,i,j
        if k not in population:
            continue
        b=baseline[k]
        f=population[k]
        assert k not in local and b['expandedDigest']==f['expandedDigest'] and b['streamDigest']==f['streamDigest']
        assert sha256(line.rstrip('\n').encode()).hexdigest()==b['assignmentDigest']
        assert len(a)==b['spans']
        assert all(y[0]<y[1] and (j==0 or a[j-1][1]<=y[0]) for j,y in enumerate(a))
        spans+=len(a)
        local[k]=a
    assert local.keys()==population.keys()
    summary[stage]={'checkedPriorSpans':spans,'overlapBytes':0}
    groups[stage]=local

summary['static']={'checkedPriorSpans':0,'overlapBytes':0}
new=0
count=0
for k,r in population.items():
    scopes={g:rows[k] for g,rows in groups.items()}
    scopes['static']=[x for x in stat[k]['labels'] if x[2]!='plain']
    summary['static']['checkedPriorSpans']+=len(scopes['static'])
    for a,b,role in r['candidateSpans']:
        count+=1
        new+=b-a
        for g,spans in scopes.items():
            j=bisect_right(spans,a,key=lambda x:x[0])
            for x,y,*_ in spans[max(0,j-1):]:
                if x>=b:
                    break
                summary[g]['overlapBytes']+=max(0,min(b,y)-max(a,x))
assert all(g['overlapBytes']==0 for g in summary.values())
assert (new,count)==(32064,2404)
print(json.dumps({'checkedScopes':summary,'candidateSpans':count,'candidateBytes':new},sort_keys=True,separators=(',',':')))
