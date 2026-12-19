"""Join checked parallel lengths to literal or repeated end-condition headers."""
from bisect import bisect_right,bisect_left
from collections import Counter,defaultdict
from pathlib import Path
import json,math,re,struct,sys
BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (183,195)]
from arrays import inputs
from parameters import CONFIG,candidates,features_tag,keyword

def tag(name):
    return struct.pack('<3H',65535,1,len(name))+name.encode()
END=tag('moEndSpec_c')
FROM=tag('moFromEndSpec_c')
DISPLAY=tag('moDisplayDistanceDim_c')
H=struct.Struct('<HHHHHIHII')
SHIFTS=(-4,-2,2,4)
BAD=(AssertionError,IndexError,UnicodeError,ValueError,KeyError,struct.error)

def body(b,p):
    if p<2 or p+28>len(b):return None
    a,side,c,d,e,reverse,g,mode,role=H.unpack_from(b,p)
    if (a,c,e,g)!=(0,0,0,0)or any(t not in (0,1)for t in (side,d,reverse)):return None
    if mode>16 or role>16:return None
    if b.startswith(DISPLAY,p+24):return (side,d,reverse,mode,role,'literal')
    if 0x8000<struct.unpack_from('<H',b,p+24)[0]<0xffff and b[p+26:p+28]==bytes(2):
        return (side,d,reverse,mode,role,'short')

def main(root,maps,proof):
    W=defaultdict(list)
    for r in json.load(open(proof))['rows']:
        if r[9] in ('Extrusion','Cut'):W[tuple(r[:2])].append(r)
    C=Counter();forms=Counter();out=[]
    for f in inputs(root,maps):
        h=f['sha'][:8];c=f['version']
        K=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if K is None:continue
        try:names,_=keyword(K)
        except BAD:continue
        for s in f['streams']:
            i,b=s['id'],s['data']
            Q=W.pop((h,i),[])
            if not Q:continue
            tag0=features_tag(b)
            F=sorted((a,j,n,names[j,n])for a,_,j,n in candidates(b,tag0)if (j,n)in names)
            starts=[a for a,*_ in F]
            literals=[(m.start(),m.end(),q)for m in re.compile(re.escape(END)).finditer(b)if(q:=body(b,m.end()))]
            template_tags=defaultdict(list)
            for a,p,q in literals:
                marker=b[p:p+10]+b[p+14:p+20]
                template_tags[marker].append([a,p])
            for r in Q:
                _,_,_,at,k,z,v,mode,own,kind,*tail=r
                C['targets']+=1
                j=bisect_left(starts,at)-1
                if j<0 or F[j][1]!=own:continue
                a=starts[j];end=starts[j+1]if j+1<len(starts)else len(b)
                L=[(p,t,body0)for p,t,body0 in literals if a<=p<t<at]
                if len(L)==1:
                    p,t,body0=L[0]; use='literalHead'
                else:
                    alternatives=[]
                    for t in range(max(a+2,at-1600),at-24):
                        tag0=struct.unpack_from('<H',b,t-2)[0]
                        if not 0x8000<tag0<0xffff:continue
                        q=body(b,t)
                        if q is None:continue
                        marker=b[t:t+10]+b[t+14:t+20]
                        if any(ref[0]<t for ref in template_tags.get(marker,())):
                            alternatives.append((t-2,t,q))
                    if len(alternatives)!=1:
                        C['nonunique']+=1;continue
                    p,t,body0=alternatives[0];use='shortHead'
                C['accepted']+=1;C[use]+=1
                C['bodyShiftPass']+=sum(body(b,t+d)==body0 for d in SHIFTS)
                froms=[m0.start()for m0 in re.compile(re.escape(FROM)).finditer(b,v+8,end)]
                cfrom=None
                if len(froms)==1:
                    k0=froms[0]+len(FROM)
                    cfrom=bool(b[k0:k0+32]==bytes(28)+b'\xff'*4)
                    C['literalFrom']+=1;C['plainFrom']+=cfrom
                side,fl,reverse,condition,companion,view=body0
                forms[c,use,side,fl,reverse,condition,companion,view,at-t]+=1
                out.append([h,i,c,p,t,at,v,own,kind,use,body0,cfrom])
    assert not W
    print(json.dumps(dict(counts=C,forms=[[*k,v]for k,v in sorted(forms.items())],rows=sorted(out)),
                     indent=1,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
