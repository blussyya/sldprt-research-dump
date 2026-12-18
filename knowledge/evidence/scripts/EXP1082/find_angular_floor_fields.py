"""Look for encoded angular-floor values in feature-archive metadata."""
from collections import Counter,defaultdict
import json,math,re,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

root,maps,report=map(Path,sys.argv[1:])
F={}
for r in json.loads(report.read_text())['rows']:
    floors={b['floor'] for b in r['bodies'] if b['lo']>=b['hi']}
    if len(floors)==1:
        F[r['file']]=(r['code'],next(iter(floors)))
D={}
ALLOWED={'Header2','Config-N','CMgr','Config-N-ModelHeader','Config-N-LWDATA','Config-N-ResolvedFeatures',
         'CnfgObjs','ConfigList','Config-Flags','DocDef','ModelDef','ModelParameters','DocumentSummaryInformation'}
CLASS=re.compile(rb'\xff\xff(.{4})([A-Za-z_][A-Za-z_0-9]{2,60}_c)',re.S)
for f in inputs(root,maps):
    h=f['sha']
    if h not in F:continue
    packs=defaultdict(list)
    for s in f['streams']:
        if s['type'] in ALLOWED:packs[s['type']].append(s['data'])
    D[h]={k:r[0] for k,r in packs.items() if len(r)==1}
C=defaultdict(list)
for h,v in D.items():C[F[h][0]].append(h)
C['all']=list(D)
variants={}
for n in (12,24,315):
    m=2*math.pi/n
    variants[n]={
        'sectors':n,'degrees':360/n,'halfDegrees':180/n,'angleRad':m,'halfAngleRad':m/2,
        'angleCos':math.cos(m),'halfAngleCos':math.cos(m/2),'turnFraction':1/n}
def read(b,idx,code):
    size=struct.calcsize('<'+code)
    if idx<0 or idx+size>len(b):return None
    return struct.unpack_from('<'+code,b,idx)[0]
def agrees(w,n,kind,code):
    if w is None or not math.isfinite(w):return False
    d=variants[n][kind]
    if code in 'BHI':return d==w
    if kind=='angleRad':return 2*math.pi/n<=w<2*math.pi/(n-1) or abs(w-d)<=1e-8
    if kind=='degrees':return 360/n<=w<360/(n-1) or abs(w-d)<=1e-6
    return abs(w-d)<=max(1e-9,abs(d)*1e-7)
def sigs(b):
    seen=defaultdict(list)
    for m in CLASS.finditer(b):
        v=struct.unpack_from('<H',m[1],2)[0]
        if v==len(m[2]):seen[(m[2],m[1][:2])].append(m.end())
    return {n:a[0] for n,a in seen.items() if len(a)==1}
S=[]
for code,H in C.items():
    A=[h for h in H if F[h][1] in (12,24)]
    counts=Counter(F[h][1]for h in A)
    if counts[12]<2 or counts[24]<3:continue
    A.sort(key=lambda h:(counts[F[h][1]],h))
    families=set.intersection(*(set(D[h])for h in A))
    for kind in sorted(families):
        streams=[D[h][kind] for h in A]
        codes=[F[h][1] for h in A]
        refs=[sigs(b) for b in streams]
        common=set.intersection(*(set(r)for r in refs))
        checks=Counter()
        hits=[]
        def probe(tag, offsets, start):
            first=streams[0]
            for idx in offsets:
                at=start+idx
                for style in 'BHIfd':
                    w=read(first,at,style)
                    for encoding in variants[codes[0]]:
                        if not agrees(w,codes[0],encoding,style):continue
                        checks['firstPass']+=1
                        if all(agrees(read(b,(r[tag] if tag is not None else 0)+idx,style),n,encoding,style)
                               for b,r,n in zip(streams[1:],refs[1:],codes[1:])):
                            hits.append([tag[0].decode() if tag else None,idx,style,encoding])
        width=min(32768,*map(len,streams))
        probe(None,range(width),0)
        for tag in common:probe(tag,range(-64,129),refs[0][tag])
        S.append(dict(code=code,kind=kind,counts=counts,anchors=len(common),compared=checks,hits=sorted(hits,key=str)))
print(json.dumps(dict(used=len(D), checked=S),indent=1))
