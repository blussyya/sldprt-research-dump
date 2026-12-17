"""EXP-533. Read counted display lists after the newly closed relation walks."""
from collections import Counter,defaultdict
from pathlib import Path
import json,lzma,re,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,192,503,508,510,514,518)]
from arrays import arrays,inputs,u16
from virtual import recover
from sequential_display_lists import checked_member
from sketch_display_list import tag
from display_handle_repeats import WIDTH
from styled_display_headers import style,payload,FONT
from ordinary_display_lists import trailer
from post_favourite_settings import WIDE_EMPTY
ZERO=bytes(8)
E=(AssertionError,IndexError,UnicodeError,ValueError,struct.error)
EARLY={4700:(302,341),5000:(304,343)}
def report(root,maps,source):
 wanted=defaultdict(list);by=defaultdict(Counter);out=[];fails=[]
 for d,i,c,a,z,p,*_ in json.loads(lzma.decompress(source.read_bytes())):
  wanted[d,i].append((a,z,p))
 for f in inputs(root,maps):
  d,c=f['sha'][:8],f['version'];G=by[c]
  for s in f['streams']:
   i,b=s['id'],s['data']
   if not (work:=wanted.pop((d,i),[])):continue
   plain=list(arrays(b,c)); other,_=recover(b,c,plain)
   starts=sorted({r[0] for r in plain}|{r[0][0] for r in other}|{len(b)})
   seeds=set()
   for m in re.finditer(re.escape(FONT),b):
    if x:=payload(b,m.end(),len(b)):
     seeds.add(b[m.end():x[1]])
   for a,z,p in work:
    stop=next(x for x in starts if x>a)
    assert p+14<stop
    n=u16(b,p+12)
    G['lists']+=1;G['empty']+=n==0
    if not 1<=n<=150:
     if n>150:
      G['overLimit']+=1;fails.append([d,i,c,a,p,n,0])
     continue
    G['nonempty']+=1
    if c not in WIDTH and c!=5000:
     G['unhandledCode']+=1
     fails.append([d,i,c,a,p,n,0])
     continue
    def resolve(q,begin=None):
     try:
      rr=checked_member(b,q,c,stop,begin)
      if rr:return rr+[None]
      if c in WIDTH:
       rr=style(b,q,c,stop,seeds)
       if rr and (begin is None or rr[0]==begin):return rr
     except E:pass
    try:q,_=tag(b,p+14,stop)
    except E:
     fails.append([d,i,c,a,p,n,0])
     continue
    first=resolve(q,p+14)
    G['twoByteShiftStarts']+=bool(resolve(q+2,p+14))
    if not first:
     fails.append([d,i,c,a,p,n,0])
     continue
    steps=[first]
    while len(steps)<n:
     foot=steps[-1][-2]
     options=[]
     for q in range(foot+250,min(foot+1450,stop-395)):
      if b.startswith(ZERO,q) and (r:=resolve(q)):
       options.append(r)
     if len(options)!=1:
      G['ambiguousNextMember']+=len(options)>1
      seek=EARLY.get(c,())
      subset=[r for r in options if r[0]-foot in seek]
      if len(subset)==1:
       options=subset
       G['resolvedEarlyFooter']+=1
      else:
       break
     steps.extend(options)
    if len(steps)!=n:
     fails.append([d,i,c,a,p,n,len(steps)])
     continue
    end=trailer(b,steps[-1][-2],stop,c)
    G['closed']+=1;G['members']+=n;G['trailer']+=bool(end)
    ranges=[]
    for j,r in enumerate(steps):
     foot=r[-2]
     after=steps[j+1][0] if j+1<n else end[0] if end else None
     places=[h for h in (198,202,206,210,306,310,326,370)
             if (after is None or foot+h+4<=after) and b.startswith(WIDE_EMPTY,foot+h)]
     ranges.append([after,places])
    out.append([d,i,c,a,p,n,steps,ranges,end])
 assert not wanted
 print(json.dumps(dict(totals=sum(by.values(),Counter()),byCode={c:v for c,v in by.items() if v},rows=sorted(out),failures=sorted(fails)),indent=2,sort_keys=True))
if __name__=='__main__':report(*map(Path,sys.argv[1:]))
