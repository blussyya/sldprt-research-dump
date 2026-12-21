import base64
from collections import Counter,defaultdict
from hashlib import sha256
import json,lzma,re,struct,sys
from pathlib import Path

S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
sys.path.insert(0,str(S/'EXP550'))
import dimension_style_tails as T
ref=S/'EXP1217/check_font_gap_packets.py'
src=ref.read_text()
env=dict(re=re,struct=struct)
exec(compile(src[src.index('REL='):src.index('\ndef main(')],str(ref),'exec'),env)

scope=[r for r in json.load(open(S/'EXP2013/scope.json'))['rows'] if r[6]=='dimensionStyleTail.firstF64Unknown']
old=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
net={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
assert len(net)==1000 and not old&net
W=defaultdict(list)
if mode=='original':
    for h,i,c,a,z,_,_,n,*_ in scope: W[h,i].append((c,a,z,n))
C=Counter(); by=Counter(); rows=[]; seen=set(); files=set()
for h,c,data in map(json.loads,sys.stdin):
    assert h not in seen and h in (old if mode=='original' else net)
    seen.add(h)
    for i,n,v in data:
        if not re.fullmatch(r'(?:Contents/)?Config-\d+',n,re.I):continue
        X=W.pop((h,i),[])
        if mode=='original' and not X:continue
        b=base64.b64decode(v,validate=True)
        lo,hi=b.find(T.REL),b.rfind(T.ENV)
        if not 0<=lo<hi:
            assert not X
            continue
        F=list(T.fonts(b,lo+len(T.REL),hi,68 if c>=17000 else 64))
        right={p[0][0] for p in T.read(b,c,Counter(),Counter(),Counter())}
        ends={e for _,e in F}
        strict={e for _,e,*_ in env['fonts'](b,c)}
        if mode=='net':
            for z in sorted(right):
                a=max((e for e in ends if e<z),default=-1)
                if a>=0 and z-a in (196,200,204,212,216):X.append((c,a,z,len(b)))
        for cc,a,z,n in X:
            assert cc==c and len(b)==n and a in ends and z in right
            g=b[a:z]
            results=dict(strictFontEnd=a in strict,
                fixed=sum(g[x:x+17]==env['FLAG'] for x in range(len(g)-16)),
                pair=sum(env['pair'](g,x,len(g)) is not None for x in range(len(g)-11)),
                inlineLinePrefix=T.lines_end(b,a,z,c) is not None)
            for k,v in results.items():C[k]+=v
            by[c,z-a]+=1;files.add(h)
            rows.append([h,i,c,a,z,n,results])
assert not W and (mode=='original' or seen==net)
print(json.dumps(dict(counts=C,files=len(files),windows=len(rows),bytes=sum(r[4]-r[3] for r in rows),
    versions=[[*k,v] for k,v in sorted(by.items())],rows=sorted(rows)),sort_keys=True,separators=(',',':')))
