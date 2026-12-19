"""Bound a VisualStates tail between two independently located topology prefixes."""
from bisect import bisect_left
from collections import Counter,defaultdict
from itertools import accumulate
from pathlib import Path
import gzip,json,lzma,re,struct,sys
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

# The position of the 16-byte sentinel is tested relative to this prefix.
WORDS=bytes.fromhex('010000000100000002000000')
SENTINEL=bytes([255])*16
SHIFTS=(-4,-2,2,4)


def main(root,maps,ranges,stats,proof):
    jobs={}
    for h,i,c,k,steps,ids,anchors in json.loads(gzip.decompress(ranges.read_bytes())):
        if k!='VisualStates':continue
        groups=defaultdict(list)
        links=list(accumulate(steps))
        for p,q in anchors:
            groups[p].append(q)
        P=sorted(groups)
        ends=[]
        for p,z in zip(P,P[1:]):
            a=max(groups[p])+16
            if not a<z or z-a>512:continue
            q=bisect_left(links,a)
            if q<len(links) and links[q]<z:continue
            ends.append((p,a,z))
        jobs[h,i]=ends
    C=Counter()
    D=defaultdict(Counter)
    W=defaultdict(Counter)
    R=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            if (h,i) not in jobs:continue
            for prev,a,z in jobs.pop((h,i)):
                x=b[a:z]
                g=len(x)
                C['boundedPairs']+=1
                W[g]['boundedPairs']+=1
                starts=[m.start()for m in re.finditer(re.escape(WORDS),x)]
                finals=[m.start()for m in re.finditer(re.escape(SENTINEL),x)]
                found=[]
                for p in starts:
                    if p+20>g or x[p+14:p+16]!=b'\x0c\0' or x[p+17]<128 or x[p+18:p+20]!=b'\x05\x80':
                        continue
                    if len(finals)!=1 or finals[0]!=p+63:
                        continue
                    found.append(p)
                if len(found)!=1:
                    continue
                p=found[0];q=p+63
                if q+18>g or not 32768<=struct.unpack_from('<H',x,g-2)[0]<65535:
                    C['noEndShortClassTag']+=1
                    continue
                if b[z-2:z] != b[prev-2:prev]:
                    C['nextShortTagDiffers']+=1
                    continue
                C['accepted']+=1
                W[g]['accepted']+=1
                C['sameTagAsEarlierTopology']+=1
                C['zeroSuffixBeforeTag']+=x[q+16:g-2]==bytes(g-2-(q+16))
                for dx in SHIFTS:
                    C['shiftedInnerPrefix'+str(dx)]+=p+dx>=0 and x[p+dx:p+dx+12]==WORDS
                    C['shiftedEndSentinel'+str(dx)]+=q+dx>=0 and x[q+dx:q+dx+16]==SENTINEL
                D[c][g-p-63]+=1
                R.append([h[:8],i,c,prev,a,a+p,a+q,z])
    assert not jobs
    stats.write_text(json.dumps(dict(counts=C,widths=W,suffixByCode=D),sort_keys=True,indent=1)+'\n')
    proof.write_bytes(lzma.compress(json.dumps(sorted(R),separators=(',',':')).encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
