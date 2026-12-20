"""Compare release-list word differences with immediately preceding wrappers."""
from base64 import b64decode
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json,re,struct,sys

scope=defaultdict(list)
for r in json.loads(Path(sys.argv[1]).read_text())['rows']:
    scope[r['file'],r['stream']].append(r)
END=bytes.fromhex('7dc39425ad49b254')*2
LIT=bytes.fromhex("ffff01001700")+b"moFromSktEntSurfIdRep_c"
P=bytes.fromhex('01000000000000000400000000020000')
out=[]
for l in sys.stdin:
    h,i,c,data,_=json.loads(l)
    rows=scope.pop((h,i),[])
    if not rows:continue
    b=b64decode(data);assert sha256(b).hexdigest()==rows[0]['sha']
    u=lambda p:struct.unpack_from('<H',b,p)[0]
    short=lambda x:0x8000<=x<0xffff

    def literal_frame(s,e,short_refs):
        a=s+40
        if b[a:a+len(LIT)]!=LIT:return None
        assert b.find(LIT)==a
        v=a+len(LIT)
        k=v+18
        assert k<e and short_refs[0]==k and short(u(k))
        assert u(v)==0 and u(k+2)==0
        f=struct.unpack_from('<2H3I',b,v+2)
        q=struct.unpack_from('<2H3I',b,k+4)
        assert short(f[0]) and 0<f[1]<0x8000 and f[:4]==q[:4]
        assert 0<f[-1]<100000 and 0<q[-1]<100000 and f[-1]!=q[-1]
        return [a,k,u(k)]
    for r in rows:
        p=r['listAt'];a=max(0,p-4500)
        near=defaultdict(list)
        for m in re.finditer(re.escape(END),b[a:p]):
            at=a+m.start()
            k=at-22
            if k<0 or not short(u(k)):continue
            near[b[k+2:k+18].hex()].append(k)
        same=near[P.hex()]
        h0=same[-4:] if len(same)>=4 else []
        pre=[];literals=[]
        for s,e in zip(h0,h0[1:]+[p]):
            refs=[]
            for q in range(s+38,e-19):
                t,x,rr,doc,f,stamp,k=struct.unpack_from('<4H3I',b,q)
                if not (short(t) and x==0 and short(rr) and 0<doc<0x7fff and 0<f<10000 and 940000000<stamp<2200000000 and k<100000):continue
                refs.append(q)
            pre.append(refs)
            lit=literal_frame(s,e,refs)
            if lit:literals.append([len(pre)-1,*lit])
        raw=[n for _,n in r['rows']]
        diffs=[a-b for a,b in zip(raw,raw[1:])]
        short_only=[1+2*len(t) for t in pre]
        local=short_only.copy()
        for j,*_ in literals:
            local[j]+=3
        shift={}
        for d in (-4,-2,0,2,4):
            ds=[u(a+r['width']-64+d) for a,_ in r['rows']]
            shift[d]=[b-a for a,b in zip(reversed(ds),list(reversed(ds))[1:])]
        pre_count=u(h0[0]-2) if h0 and h0[0]>2 else None
        head_gaps=[e-s for s,e in zip(h0,h0[1:]+[p])]
        out.append(dict(file=h,stream=i,code=c,start=p,rowStarts=[a for a,_ in r['rows']],width=r['width'],differences=diffs,wrappers=h0,allocation=local,
                        guardCount=pre_count,shifts=shift,gaps=head_gaps,matches=bool(pre_count==4 and local and shift[0]==local[:-1]),
                        shortOnly=short_only,literalDeclarations=literals,refs=pre))
assert not scope
print(json.dumps(sorted(out,key=lambda r:(r['file'],r['stream'],r['start'])),separators=(',',':')))
