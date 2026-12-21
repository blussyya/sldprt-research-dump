import base64,json,lzma,math,re,struct,sys
from collections import Counter,defaultdict
from pathlib import Path

S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
sys.path.insert(0,str(S/'EXP550'))
import dimension_style_tails as T
sys.path.insert(0,str(S/'EXP211'))
from definition import LINE,MGR,line_table

W=defaultdict(list)
scope=json.load(lzma.open(sys.argv[3]))['rows']
widths={r[4]-r[3] for r in scope}
old=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
net={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
assert not old&net and len(net)==1000
if mode=='original':
    for h,i,c,a,z,_,_,n,*_ in scope:W[h,i].append((c,a,z,n))
C=Counter();seen=set();parts=set();codes=set();rows=[]
shift=(-4,-2,2,4)
def exact(s):
    x=struct.unpack('<d',s)[0]
    return 1e-10<=abs(x)<=100 and abs(x)!=1

for h,c,data in map(json.loads,sys.stdin):
    assert h not in seen and h in (old if mode=='original' else net)
    seen.add(h)
    defs=[base64.b64decode(v,validate=True) for i,n,v in data if re.fullmatch(r'(?:Contents/)?Definition',n,re.I)]
    assert len(defs)<=1
    L={}
    if defs:
        d=defs[0];a,m=d.find(LINE),d.find(MGR)
        if 0<=a<m and d.count(LINE)==d.count(MGR)==1:
            try:L=line_table(d,a,m,[])
            except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):pass
    for i,n,v in data:
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I):continue
        X=W.pop((h,i),[])
        if mode=='original' and not X:continue
        b=base64.b64decode(v,validate=True)
        f,g=b.find(T.REL),b.rfind(T.ENV)
        if not 0<=f<g:
            assert not X
            continue
        F=list(T.fonts(b,f+len(T.REL),g,68 if c>=17000 else 64))
        tails={p[0][0]:p for p in T.read(b,c,Counter(),Counter(),Counter())}
        link={}
        sources=[set() for _ in range(3)]
        for j,(p,e) in enumerate(F):
            if j:
                w=50 if c<8000 else 64
                u=T.units_start(b,p,w)
                if u is not None:
                    for x in range(u,p,w+2): sources[1].update(b[x+y:x+y+8] for y in (8,24))
                a=T.lines_end(b,e,g,c)
                if a is not None:
                    k=e; names=[]
                    while k<a:
                        k,key=T.string(b,k,a)
                        names.append(key); k+=8
                    assert k==a
                    link[a]=(j,names)
            q=T.string(b,p,e)[0]
            sources[0].update((b[q:q+8],b[q+24:q+32]))
        for z in sorted(tails):
            prev=[a for a in link if a<=z and (a==z or z-a in widths) and not any(a<e<z for _,e in F)]
            if mode=='net' and prev:X.append((c,max(prev),z,len(b)))
        for code,a,z,size in X:
            assert code==c and len(b)==size and z-a in widths and a in link and z in tails
            j,names=link[a]
            sources[2]={struct.pack('<d',k)for name in names for k in L.get(name,())}
            tail={b[x:y]for x,y,k in tails[z] if k in ('firstF64Unknown','secondF64Unknown')}
            local=Counter(typedDefinition=bool(L),namedDefinition=any(x in L for x in names),
                          literalStartLineEnd=bool(T.lines_end(b,F[j][1],z,c)==a))
            for off in shift:local['shiftedLineEnd']+=T.lines_end(b,F[j][1]+off,z,c)==a
            for x in range(a,z-7):
                raw=b[x:x+8]
                if not exact(raw):continue
                local['finiteCandidate']+=1
                for tag,s in zip(('font','unit','line','rightTail'),(*sources,tail),strict=True):
                    local[tag+'Exact']+=raw in s
                    local[tag+'Shift']+=sum(a<=x+dy<=z-8 and b[x+dy:x+dy+8] in s for dy in shift)
            order=tuple(L)
            if all(name in L for name in names):
                first=struct.unpack_from('<I',b,a)[0]
                local['ordinalComparable']=1
                local['firstWordOne']=first==1
                local['firstWordZero']=first==0
                local['lineNamesNotDistinct']=len(set(names))==1
                for k,name in enumerate(names):
                    local[f'ordinal{k}ZeroBased']+=first==order.index(name)
                    expected=order.index(name)+1
                    local[f'ordinal{k}OneBased']+=first==expected
                    local[f'ordinal{k}DefaultOne']+=expected==1
                    local[f'ordinal{k}NonDefaultHit']+=first==expected!=1
                    local[f'ordinal{k}DisplacedHit']+=sum(a+dy+4<=z and struct.unpack_from('<I',b,a+dy)[0]==expected for dy in shift)
                    rev=len(order)+1-expected
                    local[f'ordinal{k}DistinctReversedProbe']+=rev!=expected
                    local[f'ordinal{k}DistinctReversedHit']+=rev!=expected and first==rev
            C.update(local);parts.add(h);codes.add(c);rows.append([h,i,c,a,z,dict(local)])
assert not W and (mode=='original' or seen==net)
print(json.dumps(dict(counts=C,files=len(parts),saveCodes=len(codes),windows=len(rows),
    bytes=sum(r[4]-r[3] for r in rows),rows=sorted(rows)),sort_keys=True,separators=(',',':')))
