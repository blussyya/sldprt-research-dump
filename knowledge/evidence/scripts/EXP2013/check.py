from collections import Counter,defaultdict
from pathlib import Path
from struct import pack,unpack_from
import base64,json,re,sys,hashlib
sys.dont_write_bytecode=True
S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP211'))
from definition import LINE,MGR,line_table,font_table
sys.path.insert(0,str(S/'EXP550'))
from dimension_style_tails import read as tails,REL,ENV,fonts,units_start,string
mode=sys.argv[2]
W=defaultdict(list)
for h,i,c,a,z,l,r,n,*_ in json.load(open(sys.argv[3]))['rows']:
    W[h,i].append((c,a,z,r,n))
C=Counter(); rows=[]
def words(b,q):
    tag=b[q:q+8]
    f=unpack_from('<d',tag)[0]
    return tag if 1e-12<=abs(f)<=1000 and abs(f)!=1 else None
for l in sys.stdin:
    h,c,ss=json.loads(l)
    streams={i:(n,base64.b64decode(v)) for i,n,v in ss}
    choices=[b for n,b in streams.values() if n.lower().endswith('definition')]
    assert len(choices)<=1
    known=set(); linevals=set()
    if choices:
        d=choices[0]; a,m=d.find(LINE),d.find(MGR); spans=[]
        if m>=0 and d.count(MGR)==1 and d.count(LINE)<=1:
            try:
                if a>=0:
                    L=line_table(d,a,m,spans)
                    for k,v in L.items():linevals.update(pack('<d',x)for x in v if 1e-12<=abs(x)<=1000 and abs(x)!=1)
                font_table(d,m,c,spans)
                known={d[x:y]for x,y,k in spans if k in ('styleKey','localizedStyleName','fontUseKey','fontStyleKey')}
                C['typedDefinition']+=1
            except (AssertionError,ValueError,IndexError,UnicodeError):C['refusedDefinition']+=1
    for i,(name,b) in streams.items():
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',name,re.I):continue
        batch=W.pop((h,i),[])
        lo,hi=b.find(REL),b.rfind(ENV)
        if not 0<=lo<hi:
            assert not batch
            continue
        F=list(fonts(b,lo+len(REL),hi,68 if c>=17000 else 64))
        edges={y:x for x,y in F}
        if mode!="original" or batch:
            tailStarts={fields[0][0] for fields in tails(b,c,Counter(),Counter(),Counter())}
        if mode=="net":
            for z in sorted(tailStarts):
                lead=[e for e in sorted(edges) if e<z]
                if lead and z-lead[-1] in (196,200,204,212,216):
                    batch.append((c,lead[-1],z,"dimensionStyleTail.firstF64Unknown",len(b)))
        if not batch:continue
        fv=set()
        fontPairs=[]
        U=set()
        for p,e in F:
            q=string(b,p,e)[0]
            fv.update(x for off in (0,24) if (x:=words(b,q+off)))
            fontPairs.append((b[q:q+8],b[q+24:q+32]))
        for t,(p,e) in enumerate(F[1:10 if c==4700 else 11]):
            wid=50 if c<8000 else 64
            q=units_start(b,p,wid)
            if q is not None:
                while q+wid<=p:
                    U.update(x for off in (8,24) if (x:=words(b,q+off)))
                    q+=wid+2
        for code,a,z,k,n in batch:
            assert c==code and len(b)==n and lo<a<z<hi
            assert a in edges
            local=Counter();shape=[]
            if k=="dimensionStyleTail.firstF64Unknown":assert z in tailStarts
            for mat in re.finditer(rb'\xff\xfe\xff',b[a:z]):
                p=a+mat.start()
                q=string(b,p,z)
                if not q or not q[1]:continue
                local['gapNonemptyStrings']+=1
                if known:
                    local['typedStringScope']+=1
                    local['typedStringMatch']+=b[p:q[0]] in known
                    local['typedStringShiftMatch']+=sum(b[p+j:q[0]+j] in known for j in (-4,-2,2,4))
                if choices:
                    local['untypedDefinitionStringMatch']+=b[p:q[0]] in choices[0]
            if k=='dimensionStyleTail.firstF64Unknown':
                for off in (4,12):
                    x=words(b,a+off)
                    if not x:continue
                    local['guardedF64']+=1
                    flags=[x in group for group in (linevals,U,fv)]
                    e=string(b,edges[a],a)[0]
                    for off1 in (0,24):
                        if x==b[e+off1:e+off1+8]:
                            local[f"previousFontExact+{off},{off1}"]+=1
                    shape.append(flags)
                    for nm,g,hit in zip(('typedLineValues','typedUnitValues','typedFontValues'),(linevals,U,fv),flags,strict=True):
                        local[nm+'Scope']+=bool(g)
                        local[nm+'Exact']+=hit
                        local[nm+'Shifted']+=sum(b[a+off+j:a+off+j+8] in g for j in (-2,2,-4,4))
                local['exactTypedPairs']+=len(shape)==2 and any(x and y for x,y in zip(*shape,strict=True))
                pair=(b[a+4:a+12],b[a+12:a+20])
                local["oneFontRecordPair"]=pair in fontPairs
                local["oneFontRecordReversePair"]=pair[::-1] in fontPairs
            C.update(local)
            rows.append([h,i,c,a,z,k,dict(sorted(local.items()))])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(rows)),separators=(',',':'),sort_keys=True))
