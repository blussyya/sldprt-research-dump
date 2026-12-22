import base64,json,lzma,re,struct,sys,zlib
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

S,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
R=[r for r in json.loads(rank.read_bytes())['rows'] if r[-1]=='Config-N-ResolvedFeatures'
   and r[5:7]==['topologyReference.namingSavedSecond','directNameCopyFrame.classTag']]
assert len(R)==826 and sum(r[4]-r[3] for r in R)==26114
R=[r for r in R if r[4]-r[3]==32]
assert len(R)==187
known=defaultdict(list)
for h,i,j,rr in json.loads((S/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h,i].extend((a,z) for a,z,*_ in rr)
for exp in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in json.loads((S/f'EXP{exp}'/'proposal.json').read_bytes()):
        known[h,i].append((a,z))
assert all(z<=p or q<=a for h,i,c,a,z,*_ in R for p,q in known[h,i])
if mode=='scope':
    print(json.dumps(dict(rows=sorted({(r[0],r[1]) for r in R})),separators=(',',':')))
    raise SystemExit
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
N={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
sys.path[:0]=[str(S/'EXP562'),str(S/'EXP604'),str(S/'EXP1281')]
from naming_frames import anchor_links,copied_links
from direct_name_copy_frames import right
import check_config_light_children as L
x=(S/'EXP2149/check.py').read_text()
exec(compile(x[x.index('def keywords'):x.index('hist=')],str(S/'EXP2149/check.py'),'exec'))
W=defaultdict(list)
if mode=='original':
    for h,i,c,a,z,l,r,n,k in R:W[h,i].append((c,a,z,n))
C=Counter()
out=[]
for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in O:continue
    assert h in (N if mode=='net' else O)
    K=set()
    for i,n,v in ss:
        if re.fullmatch(r'(?:(?:Contents|swXmlContents)/)?KeyWords(?:__ZLB)?',n,re.I):
            try:K.update(keywords(base64.b64decode(v),n) or ())
            except (ET.ParseError,ValueError,zlib.error):pass
    ids={x[0] for x in K}
    for i,n,v in ss:
        cfg=re.fullmatch(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures',n,re.I)
        if not cfg:continue
        Y=W.pop((h,i),[])
        if mode=='original' and not Y:continue
        b=base64.b64decode(v,validate=True)
        roots,exact=anchor_links(b,ids)
        copies=copied_links(b,roots,exact)
        P=sorted(exact|copies.keys())
        transitions={(a+12,z-4) for a,z in zip(P,P[1:]) if a in exact and z in copies and z-a==48 and right(b,z-4)}
        if mode=='net':Y=[(c,a,z,len(b)) for a,z in sorted(transitions)]
        for cc,a,z,n0 in Y:
            assert len(b)==n0 and cc==c
            C['windows']+=1
            if (a,z) not in transitions:
                C['independentBoundaryRefusal']+=1
                continue
            shifted=sum(right(b,z+j) and z+4+j in copies for j in (-4,-2,2,4))
            C['shiftedTypedCopy']+=shifted
            if shifted:continue
            out.append(dict(h=h,c=c,i=i,cfg=int(cfg[1]),a=a,z=z,digest=sha256(b).hexdigest()))
assert not W
if mode=='net':
    sel=defaultdict(lambda:defaultdict(list))
    for x in out:sel[x['c']][x['h']].append(x)
    out=[r for c,F in sorted(sel.items()) for h,Q in sorted(F.items())[:24] for r in sorted(Q,key=lambda v:(v['i'],v['a']))[:2]]
print(json.dumps(dict(counts=dict(C),rows=sorted(out,key=lambda r:(r['h'],r['i'],r['a']))),separators=(',',':'),sort_keys=True))
