import base64
from collections import Counter,defaultdict
from hashlib import sha256
import json,lzma,re,struct,sys
from pathlib import Path

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP1197'))
import read_drafting_unit_labels as U
sys.path.insert(0,str(S/'EXP210'))
from header_logs import count
mode=sys.argv[2]
rows=json.load(lzma.open(sys.argv[3]))['rows']
widths={r[4]-r[3] for r in rows}
orig=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
net={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
assert len(net)==1000 and not orig&net
W=defaultdict(list)
if mode=='original':
    for h,i,c,a,z,_,_,n,*_ in rows:W[h,i].append((c,a,z,n))
C=Counter();cases=[]; seen=set();parts=set();codes=set()
src=(S/'EXP1593/check_config_drafting_standard.py').read_text()
ns=dict(struct=struct,re=re)
a0=src.index("V=b'")
b0=src.index('counts=Counter()',a0)
a1=src.index('def parse(b')
b1=src.index('for line in sys.stdin:',a1)
exec(compile(src[a0:b0]+src[a1:b1],str(S/'EXP1593/check_config_drafting_standard.py'),'exec'),ns)
marker=re.compile(rb'\xff\xfe\xff')
decl=re.compile(rb'\xff\xff[\x00\x01]\x00([\x04-\x40])\x00')
fmt=re.compile(r'(?:ANSI|ISO|DIN|JIS|BSI|BS|GOST|GB)(?:-(?:MODIFIED|MODIFIZIERT|MODIFIÉ|修改))?',re.I)
def wide(b,p,z):
    if p+4<=z and b[p:p+4]==U.WIDE+b'\0':return p+4,''
    return U.atom(b,p,z)
def eq(b,p):
    return b.startswith(U.REL,p) and count(b,p+len(U.REL))==(p+len(U.REL)+2,0)
def classes(b,a,z):
    for m in decl.finditer(b,a,z):
        p=m.end();q=p+m[1][0]
        if q<=z and re.fullmatch(rb'[A-Za-z_][A-Za-z_0-9]*',b[p:q]):yield b[p:q]
for h,c,R in map(json.loads,sys.stdin):
    assert h not in seen and h in (orig if mode=='original' else net)
    seen.add(h)
    for i,n,v in R:
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I):continue
        X=W.pop((h,i),[])
        if mode=='original' and not X:continue
        b=base64.b64decode(v,validate=True)
        m=b.find(U.REL);e=b.find(U.ENV)
        if not (0<=m<e and b.count(U.REL)==b.count(U.ENV)==1):
            assert not X
            continue
        end=U.first_font(b,m+len(U.REL),e)
        if end is None:
            assert not X
            continue
        a0=m+len(U.REL)+2
        Z=[p.start()-12 for p in re.compile(re.escape(U.ANCHOR)).finditer(b,a0,end) if U.parse(b,a0,end,p.start())]
        if mode=='net' and len(Z)==1 and eq(b,m) and Z[0]-a0 in widths:X.append((c,a0,Z[0],len(b)))
        for cc,a,z,n in X:
            assert c==cc and n==len(b) and Z==[z] and a==a0 and eq(b,m)
            out=Counter()
            skips=[]
            typed=U.parse(b,a,end,z+12)
            units={b[x:y] for x,y in typed[3]}
            for k in (-4,-2,2,4):
                out['displacedManager']+=eq(b,m+k)
                out['displacedUnitList']+=U.parse(b,a,end,z+12+k)is not None
            for p in marker.finditer(b,a,z):
                q=p.start(); t=wide(b,q,z)
                if not t:continue
                x,s=t
                out['countedEmpty']+=not s
                out['countedNonempty']+=bool(s)
                out['standardText']+=bool(fmt.fullmatch(s))
                out['unitCStringCopy']+=b[q:x] in units
                out['shiftedCString']+=sum(wide(b,q+d,z)is not None for d in (-4,-2,2,4) if a<=q+d)
                if s:skips.append([q-a,x-a])
            names=list(classes(b,a,z))
            out['literalClass']+=len(names)
            out['relationClass']+=sum(t in (b'moRelation_c',b'moRelEquationSide_c',b'moRelValue_c',b'moRelOperator_c') for t in names)
            out['printedExpression']+=sum(bool(re.match(r'^\s*"[^"\r\n]+"\s*=',wide(b,p.start(),z)[1]))for p in marker.finditer(b,a,z) if wide(b,p.start(),z))
            typed=ns['parse'](b,a,z,c)
            selected=None
            if typed:
                p,q,word,s=typed
                out['typedDraftingStandardFrame']+=1
                out['typedStandardEmpty']+=not s
                out['typedStandardLocalized']+=bool(fmt.fullmatch(s))
                out['typedStandardModified']+=bool(ns['regex'].fullmatch(s))
                out['typedStandardShiftedFrame']+=sum(ns['parse'](b,a+d,z,c)is not None for d in (-4,-2,2,4))
                out['typedStandardShiftedLength']+=sum(wide(b,p+d,z)is not None for d in (-4,-2,2,4))
                assert wide(b,p,z)==(q,s)
                selected=[p,q,word, bool(s), bool(fmt.fullmatch(s))]
            C.update(out);parts.add(h);codes.add(c);cases.append([h,i,c,a,z,sha256(b[a:z]).hexdigest(),skips,dict(out),selected])
assert not W and (mode=='original' or seen==net)
print(json.dumps(dict(counts=C,files=len(parts),saveCodes=len(codes),windows=len(cases),
    bytes=sum(r[4]-r[3] for r in cases),rows=sorted(cases)),sort_keys=True,separators=(',',':')))
