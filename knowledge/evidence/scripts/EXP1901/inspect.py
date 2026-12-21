from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,re,struct,sys,zlib
p,ROOT,SCOPE,OUT=map(Path,sys.argv[1:])
A=json.load(lzma.open(p/'EXP186/atlas.json.xz'))
source=json.load(SCOPE.open())['rows']
wanted=defaultdict(lambda:defaultdict(list))
for h,i,code,a,b,l,r,n in source:
    if (l,r)==('parameterDisplayTail.emptyCString','feature.name'):
        wanted[h][i].append((code,a,b,n))
assert len(wanted)==51 and sum(b-a for x in wanted.values() for s in x.values() for _,a,b,_ in s)==45657
res=[]; c=defaultdict(Counter); bywidth={170:(130,36),194:(158,32),162:(126,32)}
sentinel=re.compile(rb'\xff\xff\x01\x00(.)(\0)([A-Za-z0-9_]{4,48})')
literal=b'\xff\xff\x01\x00\x0f\x00moFromEndSpec_c'
def short(x,at):
    v=struct.unpack_from('<H',x,at)[0]
    return 0x8000<=v<65535
for f in ROOT.rglob('*'):
    if f.suffix.lower()!='.sldprt' or {'not-a-part','.git'} & set(f.parts):continue
    raw=f.read_bytes(); h=sha256(raw).hexdigest()
    if h not in wanted:continue
    pending=wanted.pop(h)
    for i,gaps in pending.items():
      chunks=[]
      for a,b,k,*ctx in A[h][3]:
        if ctx and ctx[0]==i and k in ('deflate','stream','miniStream'):
            chunks.append((0 if k=='deflate' else ctx[1],zlib.decompress(raw[a:b],-15) if k=='deflate' else raw[a:b]))
      v=b''.join(q for _,q in sorted(chunks)); digest=sha256(v).hexdigest()
      T={}
      for rm in re.finditer(re.escape(b'\xff\xff\x01\x00'),v):
        at=rm.start()
        if at+6>len(v):continue
        k=struct.unpack_from('<H',v,at+4)[0]; start=at+6+k
        if not 4<=k<=64 or start>len(v) or not re.fullmatch(rb'(?:mo|uo|sg|su|dm)[A-Za-z0-9_]+',v[at+6:start]):continue
        label=v[at+6:start].decode('ascii')
        for width in (32,36):
            after=start+width
            if after+7<=len(v) and short(v,after) and short(v,after+2) and v[after+4:after+7]==b'\xff\xfe\xff':
                T.setdefault(v[start:after],[]).append((at,start,after,label))
      for code,a,b,n in gaps:
        assert len(v)==n==A[h][4][i][1]
        shape=v[a-4:a]==b'\xff\xfe\xff\0' and v[b+2:b+5]==b'\xff\xfe\xff' and short(v,b)
        if not shape:
            c[b-a]['anchor mismatch']+=1
            continue
        c[b-a]['bounded']+=1
        vals=[]
        # Read the declared class bytes by count, not by the regular expression's longest match.
        for found in re.finditer(re.escape(b'\xff\xff\x01\x00'),v[a:b]):
            at=a+found.start(); z=at+6
            if z>b:continue
            k=struct.unpack_from('<H',v,at+4)[0]
            s=v[z:z+k]
            if not (3<=k<=64 and z+k<=b and re.fullmatch(rb'(?:mo|uo|sg|su|dm)[A-Za-z0-9_]+',s)):continue
            label=s.decode('ascii'); vals.append([at-a,label,b-z-k])
            c[b-a][f'{label}@{at-a}/{b-z-k}']+=1
        hint=[k for k in (122,126,128,130,134,146,150,154,158) if a+k+2<b and short(v,a+k)]
        for pos in hint:c[b-a][f'shortTagCandidate@{pos}']+=1
        pre=v.rfind(literal,0,a); same=[]
        if b-a in (162,170,194):
            for q in hint:
                q+=a
                for t in range(20,35):
                    if q+2+t<=b and pre>=0 and any(v[q+2:q+2+t]) and v[q+2:q+2+t]==v[pre+len(literal):pre+len(literal)+t]:
                        same.append([q-a,t,pre])
        select=[]
        w=bywidth.get(b-a)
        if w:
            pos,width=w;start=a+pos+2
            assert start+width==b-2
            selected=v[start:start+width]
            assert short(v,start-2) and short(v,b-2)
            matches=[j for j in T.get(selected,[]) if j[2]<=start-2]
            wrong=[(q,len([j for j in T.get(v[start+q:start+q+width],[]) if j[2]<=start-2])) for q in (-4,-2,2,4)]
            c[b-a]['earlier literal ranges considered']+=sum(j[2]<=start-2 for js in T.values() for j in js)
            c[b-a]['candidate bodies with nonzero bytes']+=any(selected)
            c[b-a]['any exact earlier bounded literal body']+=bool(matches)
            c[b-a]['number of exact earlier bounded literal bodies']+=len(matches)
            c[b-a]['wrong slot copy hits']+=sum(n for _,n in wrong)
            for l in sorted({k for *_,k in matches}):c[b-a]['literal body match '+l]+=1
            select=[start,width,matches,wrong]
        res.append([h,i,code,a,b,digest,vals,hint,same,select])
assert not wanted
OUT.write_text(json.dumps(dict(stats=c,scopes=sorted(res)),sort_keys=True,separators=(',',':'))+'\n')
for n,g in sorted(c.items(),key=lambda kv:-(kv[1]['bounded']+kv[1]['anchor mismatch']))[:18]:
 print(n,g.most_common(14))
