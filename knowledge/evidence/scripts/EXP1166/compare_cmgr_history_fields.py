"""Compare the saved build pair and clock with the same History entry."""
from collections import Counter,defaultdict
from hashlib import sha256
import gzip,json,lzma
from pathlib import Path
import re,struct,sys
S=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(S/'EXP1166'))
from check_cmgr_alias_and_clock import ERRORS,inputs,object_end,string,u32,windows_seconds

def entries(b):
    p=object_end(b,0)
    n=u32(b,p); assert n<=1000
    p+=4; out=[]
    for j in range(n):
        secs=u32(b,p+6);p,_=string(b,p+10)
        v=u32(b,p);p=object_end(b,p+4)
        n=u32(b,p); assert n<=100
        w=[u32(b,p+4+4*k) for k in range(n)];p+=4+4*n
        if secs:out.append((secs,v,w[-1]&0xffffff if w else 0,bool(w and w[0]>>24==1),j))
    return out

root,maps,ranges,proof=map(Path,sys.argv[1:])
Q={(r[0][:8],r[1],r[3]):r[-2] for r in json.loads(gzip.decompress(ranges.read_bytes()))}
P=defaultdict(list)
for r in json.loads(lzma.decompress(proof.read_bytes())):P[r[0],r[1]].append(r)
C=Counter();D=defaultdict(Counter);R=[];B=defaultdict(Counter)
for f in inputs(root,maps):
    s=next((x for x in f['streams']if x['type']=='CMgr'),None)
    h=f['sha'][:8]
    if not s or not (jobs:=P.pop((h,s['id']),[])):continue
    b=s['data']
    hist=next((x['data']for x in f['streams']if x['type']=='History'),None)
    try:
        H=entries(hist)
    except (TypeError,)+ERRORS:
        H=[]
    for _,i,c,id,j,start,p,at,copy,is_text,alias,_,_ in jobs:
        a=Q[h,i,id]
        v,d=u32(b,a+25),u32(b,a+37)
        clock=windows_seconds(b,at)
        allsame=[n for n in H if n[0]==clock]
        samepair=[n for n in H if n[1:3]==(v,d)]
        both=[n for n in allsame if n[1:3]==(v,d)]
        c0=Counter(rows=1,history=bool(H),sameSecond=bool(allsame),sameBuild=bool(samepair),
                   sameSecondAndBuild=bool(both),
                   fieldsOnDifferentEntries=bool(allsame and samepair and not both),
                   ambiguous=len(both)>1, sameVersionAtClock=any(n[1]==v for n in allsame),
                   sameBuildDayAtClock=any(n[2]==d for n in allsame),
                   anySameSecondAndMarkedCreation=any(n[3] for n in allsame),
                   sameBuildAndClockMarkedCreation=any(n[3]for n in both),
                   sameBuildAndClockLast=any(n[4]==H[-1][4]for n in both))
        C.update(c0);D[c].update(c0);B['first' if not j else 'other'].update(c0)
        if allsame and samepair and not both:
            R.append((h,i,c,id,len(allsame),len(samepair),j, [v,d], [(n[1],n[2]) for n in allsame]))
assert not P
print(json.dumps(dict(counts=C,byCode=D,byNodeOrder=B,counterexamples=sorted(R)),sort_keys=True,indent=1))
