"""Check the union of exact LocalBodies offset indexes without source values."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path


def load(path):
    p = Path(path)
    return json.loads((lzma.decompress(p.read_bytes()) if p.suffix == '.xz' else p.read_bytes()))


def key(row):
    return tuple(row[k] for k in ('h', 'stream', 'frame'))


def checks(rows, width):
    last = 0
    for a, z, *_ in rows:
        assert last <= a < z <= width
        last = z
    return sum(z-a for a,z,*_ in rows)


class Index:
    def __init__(self, name, proof, ranges, baseline):
        self.name = name
        self.ranges = open(ranges,'rb')
        self.rows = {key(x):x for x in load(proof)['frames']}
        self.locations = {}
        assert len(self.rows)==289 and self.rows.keys()==baseline.keys()
        while True:
            at=self.ranges.tell()
            line=self.ranges.readline()
            if not line:
                break
            h,i,j,_=json.loads(line)
            k=h,i,j
            assert k not in self.locations
            self.locations[k]=at
        assert self.locations.keys()==baseline.keys()
        for k,q in baseline.items():
            r=self.rows[k]
            assert all(r[f]==q[f] for f in ('bytes','offsets','streamDigest','expandedDigest','code','config'))

    def frame(self,k):
        self.ranges.seek(self.locations[k])
        line=self.ranges.readline().rstrip(b'\n')
        h,i,j,spans=json.loads(line)
        p=self.rows[k]
        assert (h,i,j)==k and sha256(line).hexdigest()==p['assignmentDigest'] and len(spans)==p['spans']
        assert checks(spans,p['bytes'])==p['take']
        return spans


def main():
    arg=ArgumentParser()
    arg.add_argument('static_scope')
    arg.add_argument('geometry_proof')
    arg.add_argument('--index',action='append',nargs=3,default=[],metavar=('NAME','PROOF','RANGES'))
    arg.add_argument('--chart',nargs=2,metavar=('PROOF','OVERLAY'))
    q=arg.parse_args()
    static={key(f):f for f in load(q.static_scope)}
    base={key(f):f for f in load(q.geometry_proof)['frames']}
    assert len(base)==289 and static.keys()==base.keys()
    indexes=[Index(name,p,r,base) for name,p,r in q.index]
    assert len({i.name for i in indexes})==len(indexes)
    chart={}
    if q.chart:
        chartProof={key(f):f for f in load(q.chart[0])['frames']}
        byShort={(h[:8],i,j):(h,i,j) for h,i,j in base}
        assert len(byShort)==len(base) and len(chartProof)==14
        for h,i,j,spans in load(q.chart[1]):
            k=byShort[h,i,j]
            f=chartProof[k]
            assert k not in chart
            assert all(f[x]==base[k][x] for x in ('bytes','offsets','streamDigest','expandedDigest','code','config'))
            assert [[a,z,role,1689,'plain'] for a,z,role in f['candidateSpans']]==spans
            checks(spans,f['bytes'])
            chart[k]=spans
        assert chart.keys()==chartProof.keys()
    result=[]
    totals=Counter()
    byCode=defaultdict(Counter)
    for k,f in sorted(static.items()):
        width=base[k]['bytes']
        assert width==f['bytes']
        last=0
        named=[]
        for a,z,l,*_ in f['labels']:
            assert a==last and a<z<=width
            last=z
            if l!='plain':named.append([a,z])
        assert last==width
        known={'static':named,**{i.name:i.frame(k) for i in indexes}}
        if q.chart:known['chart']=chart.get(k,[])
        spans=sorted((a,z,kind) for kind,seq in known.items() for a,z,*_ in seq)
        checks(spans,width)
        summary={name:sum(z-a for a,z,*_ in seq) for name,seq in known.items()}
        summary['expanded']=width
        summary['remainingCoarse']=width-sum(v for k,v in summary.items() if k!='expanded')
        totals.update(summary)
        byCode[f['code']].update(summary)
        result.append([*k,f['code'],summary])
    assert totals['expanded']==17624770 and totals['static']==3968
    assert totals['remainingCoarse']==totals['expanded']-sum(v for k,v in totals.items() if k not in ('expanded','remainingCoarse'))
    print(json.dumps(dict(totals=totals,byCode=byCode,frames=len(base),
                          orderedPerFrameSHA256=sha256(json.dumps(result,separators=(',',':')).encode()).hexdigest()),
                     sort_keys=True,separators=(',',':')))

if __name__=='__main__':main()
