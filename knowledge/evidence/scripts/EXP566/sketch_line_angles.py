"""EXP-566. Measure counted two-line angle records against their sketch endpoint slots."""
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (537,183,192,185)]
from tolerance_in_sketch_lists import newwalk
from arrays import arrays, inputs, u16, u32
from virtual import recover

TOL=1e-9  # radians


def angle(b,xy,lines,u,v):
    if max(u,v)>=len(lines):
        return None
    directions=[]
    for k in (u,v):
        r=lines[k]
        if u32(b,r[4])&1:
            return None
        x,y=struct.unpack_from('<HH',b,r[3])
        if max(x,y)>=len(xy):
            return None
        a,z=xy[x],xy[y]
        if math.dist(a,z)<=1e-12:
            return None
        directions.append(math.atan2(z[1]-a[1],z[0]-a[0]))
    return abs(math.remainder(directions[1]-directions[0],math.tau))

def report(root,maps,target):
    counts=Counter()
    stats=defaultdict(Counter)
    selector=defaultdict(Counter)
    spans=[]
    by_code=defaultdict(Counter)
    maxima=defaultdict(float)
    nonmatches=[]
    seen=set()
    for f in inputs(root,maps):
        sha,code=f['sha'][:8],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            ordinary=list(arrays(b,code))
            other,_=recover(b,code,ordinary)
            sketches=sorted(ordinary+[r[0] for r in other],key=lambda v:v[0])
            for j,(a,z,pts,lines,_,_) in enumerate(sketches):
                stop=sketches[j+1][0] if j+1<len(sketches) else len(b)
                if z+38>=stop or b[z:z+30]!=bytes(30) or b[z+30:z+38]==bytes(8):
                    continue
                try:
                    _,groups,_=newwalk(b,z+30,code,stop)
                except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
                    continue
                counts['closedSketches']+=1
                xy=[struct.unpack_from('<dd',b,r[3]+2) for r in pts]
                for _,_,rr in groups:
                    for row in rr:
                        start,_,p,o,tail,_,kind,typ,_,flag,_,hs,_=row
                        if typ!=2 or kind not in (None,'sgAnglDim'):
                            continue
                        counts['type2']+=1
                        if len(hs)!=2 or any(h[-1] is None or h[-2] not in (None,'sgLineHandle') for h in hs):
                            counts['nonLineCandidate']+=1
                            continue
                        u,v=(h[-1] for h in hs)
                        same=u16(b,hs[0][0])==u16(b,hs[1][0])
                        if not same and not any(h[-2]=='sgLineHandle' for h in hs):
                            counts['differentHandleTags']+=1
                            continue
                        value=struct.unpack_from('<d',b,p)[0]
                        key=f"{'declared' if kind else 'repeat'}/{flag}"
                        d=angle(b,xy,lines,u,v)
                        if d is None:
                            stats[key]['outsideOrDegenerate']+=1
                            continue
                        if not TOL<value<math.tau-TOL:
                            stats[key]['outsideValueRange']+=1
                            continue
                        count=stats[key]
                        count['compared']+=1
                        code_count=by_code[code]
                        code_count['compared']+=1
                        xs=[d,math.pi-d]
                        if value>math.pi:
                            xs=[math.tau-x for x in xs]
                        r,s0=(abs(value-x) for x in xs)
                        hit=min(r,s0)<=TOL
                        maxima[key]=max(maxima[key],min(r,s0) if hit else 0)
                        count['included']+=r<=TOL
                        count['supplement']+=s0<=TOL
                        count['both']+=r<=TOL and s0<=TOL
                        count['either']+=hit
                        code_count['either']+=hit
                        count['reflex']+=value>math.pi
                        count['reflexAndFit']+=value>math.pi and hit
                        if not hit:
                            nonmatches.append([sha,s['id'],code,a,start,p,flag,bool(kind)])
                        state=u16(b,tail+4)
                        if flag==0:
                            sel=selector[state]
                            sel['checked']+=1
                            if state in (1,3) and value<=math.pi:
                                err,other=(r,s0) if state==1 else (s0,r)
                                sel['predicted']+=err<=TOL
                                sel['opposite']+=other<=TOL
                                maxima['selector']=max(maxima['selector'],err)
                                if err<=TOL:
                                    spans.append([sha,s['id'],code,a,start,p,tail+4,tail+6,state])
                        for name,u0,v0 in [('nextFirst',u+1,v),('nextSecond',u,v+1),('shiftBoth',u+1,v+1)]:
                            q=angle(b,xy,lines,u0,v0)
                            if q is None:
                                continue
                            cand=[q,math.pi-q]
                            if value>math.pi:
                                cand=[math.tau-x for x in cand]
                            count[name+'Compared']+=1
                            count[name+'Fit']+=min(abs(value-x) for x in cand)<=TOL
                            differs=abs(d-q)>TOL and abs(d-(math.pi-q))>TOL
                            count[name+'Nonidentical']+=differs
                            if flag==0 and state in (1,3) and value<=math.pi and differs:
                                sel=selector[state]
                                no=abs(value-(q if state==1 else math.pi-q))
                                sel[name+'Distinct']+=1
                                sel[name+'DistinctFit']+=no<=TOL
    target.write_text(json.dumps(sorted(spans),separators=(',',':'))+'\n')
    print(json.dumps(dict(counts=counts,rows=stats,byCode=by_code,maxFitDeltaRadians=maxima,
                          unmatched=sorted(nonmatches),selector=selector,
                          rangesSHA256=hashlib.sha256(target.read_bytes()).hexdigest()),indent=2,sort_keys=True))
if __name__=='__main__':
    report(*map(Path,sys.argv[1:]))
