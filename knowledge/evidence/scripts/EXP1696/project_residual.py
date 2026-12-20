"""Recount the exact residual native payload after verified disjoint optional maps."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from union import Index, checks, key, load
import json


def frame_locations(f):
    result={}
    while True:
        pos=f.tell()
        line=f.readline()
        if not line:
            return result
        h,i,j,_=json.loads(line)
        assert (h,i,j) not in result
        result[h,i,j]=pos


def main():
    a=ArgumentParser()
    a.add_argument('original_payload_proof')
    a.add_argument('original_payload_ranges')
    a.add_argument('geometry_proof')
    a.add_argument('--index',nargs=3,action='append',default=[],metavar=('NAME','PROOF','RANGES'))
    a.add_argument('--chart',nargs=2,metavar=('PROOF','OVERLAY'))
    args=a.parse_args()
    original=load(args.original_payload_proof)
    proof={key(r):r for r in original['frames']}
    base={key(r):r for r in load(args.geometry_proof)['frames']}
    assert len(base)==289 and proof.keys()==base.keys()
    for k,r in proof.items():
        assert all(r[x]==base[k][x] for x in ('bytes','streamDigest','expandedDigest'))
    indexes=[Index(n,p,r,base) for n,p,r in args.index]
    f=open(args.original_payload_ranges,'rb')
    locations=frame_locations(f)
    assert locations.keys()==proof.keys()
    chart={}
    if args.chart:
        ps={key(r):r for r in load(args.chart[0])['frames']}
        short={(h[:8],i,j):(h,i,j) for h,i,j in base}
        assert len(short)==len(base)
        for h,i,j,spans in load(args.chart[1]):
            k=short[h,i,j]
            p=ps[k]
            assert all(p[x]==base[k][x] for x in ('bytes','offsets','streamDigest','expandedDigest','code','config'))
            assert [[a,z,role,1689,'plain'] for a,z,role in p['candidateSpans']]==spans
            chart[k]=spans
        assert ps.keys()==chart.keys()
    before=0; covered=0
    by=Counter(); residual=Counter(); byCode=defaultdict(Counter)
    trace=[]
    for k,b in sorted(base.items()):
        f.seek(locations[k]); raw=f.readline().rstrip(b'\n')
        h,i,j,rows=json.loads(raw)
        p=proof[k]
        assert (h,i,j)==k and sha256(raw).hexdigest()==p['residualDigest']
        assert len(rows)==p['residualSpans'] and checks(rows,b['bytes'])==p['coarseLeft']
        parts={i.name:i.frame(k) for i in indexes}
        if args.chart:
            parts['chart']=chart.get(k,[])
        adds=sorted((a,z,n) for n,rs in parts.items() for a,z,*_ in rs)
        used=checks(adds,b['bytes'])
        n=0;j=0;frame_total=0
        for a,z,slot,kind in rows:
            while j<len(adds) and adds[j][1]<=a:
                j+=1
            m=j;reduced=0
            while m<len(adds) and adds[m][0]<z:
                x,y,tag=adds[m]
                w=max(0,min(y,z)-max(x,a)); reduced+=w; by[tag]+=w
                m+=1
            n+=reduced
            remains=z-a-reduced
            assert remains>=0
            if remains:
                residual[slot+'|'+kind]+=remains
                byCode[b['code']][slot+'|'+kind]+=remains
            frame_total+=remains
        assert n==used and p['coarseLeft']-n==frame_total
        trace.append([*k,p['coarseLeft'],n,frame_total])
        before+=p['coarseLeft'];covered+=n
    assert before==original['counts']['remaining'] and sum(by.values())==covered
    assert sum(residual.values())==before-covered
    print(json.dumps(dict(before=before,covered=dict(by),remaining=before-covered,
                          remainingByDeclaredField=dict(residual),remainingBySaveCode=byCode,
                          frameCount=len(trace),orderedFrameSHA256=sha256(json.dumps(trace,separators=(',',':')).encode()).hexdigest()),
                     sort_keys=True,separators=(',',':')))

if __name__=='__main__':main()
