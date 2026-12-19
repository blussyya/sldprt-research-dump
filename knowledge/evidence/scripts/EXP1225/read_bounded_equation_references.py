"""Locate reference ends with typed suffixes before comparing their names."""
from collections import Counter,defaultdict
from pathlib import Path
from functools import lru_cache
from math import isfinite
import json,re,struct,sys
S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(S/'EXP1219'))
from read_compiled_reference_operands import (
    LHS,NUMBER,OPERATORS,OP,TOKEN,VALUE,WIDE,candidates,declare,net,original,short,text,string,typed_text,
)
TEXT=re.compile(re.escape(WIDE))

SK=declare("moSkDimHandleValG2_c")
FD=declare("moFeatureDimHandle_c")


def bridge_ok(b,p,stop,prior):
    if p+16>stop:return False
    typ,begin,end,k=struct.unpack_from("<4I",b,p)
    if typ==8:return True
    return typ==1 and end>begin and k in (0,1,7) and end-begin==len(prior.encode("utf-16le"))//2


def suffix_parser(b,stop,code,allTokens,ends):
    calls=0

    @lru_cache(None)
    def walk(p,idx,prior):
        nonlocal calls
        calls+=1
        if calls>12000 or p+16>stop:return ()
        if idx==len(allTokens):
            r=text(b,p+16,stop)
            if r is not None and TOKEN.findall(r[1])==allTokens:
                return ((p,p+16,r[0],()),)
            return ()
        if not bridge_ok(b,p,stop,prior):return ()
        tok=allTokens[idx]
        a=p+16
        if a+2>stop:return ()
        if NUMBER.match(tok) or tok in OPERATORS:
            q=typed_text(b,a,stop,VALUE if NUMBER.match(tok) else OP)
            if q is None or q[3]!=tok:return ()
            return tuple((w,x,y,((idx,a,q[1],q[2],q[3],"number" if NUMBER.match(tok) else "operator"),)+steps) for w,x,y,steps in walk(q[2],idx+1,q[3]))
        opts=[(q[2],q[3],q[4])for q in candidates(b,a,stop,code)]
        x=a+2
        if not opts and x+18<stop and short(b,a) and b[x:x+4]==bytes(4) and short(b,x+4):
            n=struct.unpack_from("<d",b,x+6)[0]
            if isfinite(n) and (short(b,x+14) or b.startswith(SK,x+14) or b.startswith(FD,x+14)):
                opts=[(y,z,w)for z,V in ends.items()for y,w in V
                      if y>=x+18 and z+16<=stop and bridge_ok(b,z,stop,w)]
        found=[]
        for u,z,t in opts:
            for q,x,y,steps in walk(z,idx+1,t):
                found.append((q,x,y,((idx,a,u,z,t,"reference"),)+steps))
                if len(found)>1:return tuple(found)
        return tuple(found)
    return walk

def slot_choices(b,a,stop):
    before=defaultdict(list)
    for m in TEXT.finditer(b,a,stop):
        u=m.start()
        q=text(b,u,stop)
        if q is not None and len(q[1])>0 and q[1].isprintable():
            before[q[0]].append((u,q[1]))
    return before

def trial(mode,streams,known,proof,expect,out):
    W={(r['file'],r['stream'],r['relation']):r for r in known['rows']}
    long={(r['file'],r['stream'],r['record'],r['tag']):r for r in proof['rows']}
    short={(r['file'],r['stream'],r['relation'],q['tag']):q
           for r in expect['rows'] for q in r['spans'] if q['kind'] in ('dimension','property')}
    C=Counter()
    results=[]
    for h,c,i,b,rr,_ in streams:
     for j,(s,f,e,_) in enumerate(rr):
      R=W.get((h,i,s))
      if R is None:continue
      prev=R['operator'][-1]; end,formula=string(b,f); assert end==e
      allTokens=TOKEN.findall(formula[LHS.match(formula).end()-1:])
      stop=rr[j+1][0]if j+1<len(rr)else len(b)
      for idx,tok in enumerate(allTokens[1:],start=1):
       a=prev+16
       if a>stop or struct.unpack_from('<I',b,prev)[0]!=8:break
       if NUMBER.match(tok)or tok in OPERATORS:
        Q=typed_text(b,a,stop,VALUE if NUMBER.match(tok)else OP)
        if Q is None or Q[3]!=tok:break
        prev=Q[2];continue
       key=h,i,s,a
       evidence=long.get(key)
       known_short=short.get(key)
       if evidence is None and known_short is None:break
       typ='long'if evidence is not None else 'short'
       C[typ+'Windows']+=1
       textEnds=slot_choices(b,a+2,stop)
       cands=[]
       walk=suffix_parser(b,stop,c,allTokens,textEnds)
       for tail,L in sorted(textEnds.items()):
        if tail+16>stop:continue
        for p,t in L:
         if p<tail and p>a+2:
          for W0 in walk(tail,idx+1,t):
           cands.append((p,tail,W0,t))
       if walk.cache_info().misses>12000:
        C[typ+'BudgetRefused']+=1
        break
       C[typ+'SuffixPossible']+=bool(cands)
       C[typ+'SuffixCount'+str(len(cands))]+=1
       same_name=[(p,tail,s)for p,tail,s,t in cands if t.strip('"')==tok.strip('"')]
       if len(cands)==1 and len(same_name)==1:
        x,z,F=same_name[0]
        C[typ+'UniqueThenName']+=1
        if known_short:C['shortDirectEndAgrees']+=z==known_short['end']
        controls=sum(bool(walk(z+d,idx+1,cands[0][3])) for d in(-4,-2,2,4))
        C[typ+'ShiftedControls']+=controls
        results.append(dict(file=h,stream=i,code=c,relation=s,kind=typ,tag=a,text=x,end=z,footer=list(F[:3]),followingTokens=[[*v[:4],v[-1]]for v in F[3]],
                            firstReferenceMeta=list(struct.unpack_from('<4I',b,z)),
                            suffixReferenceMeta=[list(struct.unpack_from('<4I',b,e))for _,_,_,e,_,ty in F[3]if ty=='reference'],
                            shifted=controls,suffixTokens=len(allTokens)-idx-1))
        if typ=='long':
         C['totalBoundedLongPayloadBytes']+=x-a
        for y0,z0,F0,txt0 in cands:
         if len(cands)==1 and z0==z:
          for _,_,u,v,t,kind0 in F0[3]:
           if kind0=='reference':
            W1=struct.unpack_from('<4I',b,v)
            C['nestedReferenceCountedWidth']+=W1[0]==1 and W1[2]-W1[1]==len(t.encode('utf-16le'))//2
       elif evidence is not None:
        C['longEndpointNotConfirmed']+=1
       if known_short:prev=known_short['end']
       else:break
    out.write_text(json.dumps(dict(counts=C,rows=sorted(results,key=lambda r:(r['file'],r['stream'],r['tag']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(mode,C)

mode=sys.argv[1]
H=json.load(open(S/'EXP1040'/'checked.json'))[mode]
V=json.load(open(sys.argv[2]));E=json.load(open(sys.argv[3]));out=Path(sys.argv[4])
if mode=='original':
 trial(mode,original(*map(Path,sys.argv[5:7])),H,V,E,out)
else:
 with open(sys.argv[5])as f:trial(mode,net(f),H,V,E,out)
