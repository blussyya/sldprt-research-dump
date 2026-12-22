import base64
from collections import Counter,defaultdict
from hashlib import sha256
import json,lzma,re,struct,sys
from pathlib import Path

S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
rank=Path(sys.argv[3]).read_bytes()
assert sha256(rank).hexdigest()==json.loads((S/'EXP2289/ledger.json').read_bytes())['rankSHA256']
sys.path.insert(0,str(S/'EXP550'))
import dimension_style_tails as T
ref=S/'EXP1217/check_font_gap_packets.py'
src=ref.read_text()
env=dict(re=re,struct=struct)
exec(compile(src[src.index('REL='):src.index('\ndef main(')],str(ref),'exec'),env)

scope=[r for r in json.loads(rank)['rows'] if r[5:7]==['style.fontData','dimensionStyleTail.firstF64Unknown'] and r[8]=='Config-N']
assert len(scope)==248 and sum(r[4]-r[3] for r in scope)==51584
known=defaultdict(list)
for h,i,j,W0 in json.loads((S/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
    assert j is None
    known[h[:8],i].extend((a,z) for a,z,*_ in W0)
for exp in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2280,2286):
    for h,i,a,z,*_ in json.loads((S/f'EXP{exp}/proposal.json').read_bytes()):
        known[h[:8],i].append((a,z))
assert all(z<=p or q<=a for h,i,c,a,z,*_ in scope for p,q in known[h[:8],i])
if mode=='scope':
    print(json.dumps(dict(rows=scope),separators=(',',':')))
    sys.exit()
old=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
net={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
assert len(net)==1000 and not old&net
W=defaultdict(list)
if mode=='original':
    for h,i,c,a,z,_,_,n,*_ in scope: W[h,i].append((c,a,z,n))
D={r['file']:r for r in json.load(lzma.open(S/'EXP1580'/f'drafting-{mode}.json.xz'))['rows']}
E=dict(ANSI=0,ISO=1,DIN=2,JIS=3,BSI=4,GOST=5,GB=6)
C=Counter(); by=Counter(); rows=[]; seen=set(); files=set()
pairs=Counter(); widths=Counter()

for h,c,data in map(json.loads,sys.stdin):
    assert h not in seen and h in (old if mode=='original' else net)
    seen.add(h)
    definition=D.get(h); expect=None
    if definition:
        for i,n,v in data:
            if not n.lower().endswith('definition'):continue
            d=base64.b64decode(v,validate=True)
            assert i==definition['stream'] and c==definition['code']
            p,z=definition['at'],definition['end']
            assert d[p:p+6]==struct.pack('<3H',0xffff,1,z-p-6)
            assert d[p+6:z].decode()==definition['standardClass']
            expect=E[definition['standardClass'][2:-2]]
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
            C['windows']+=1
            files.add(h)
            if a not in strict:
                C['withheldStrictFontEnd']+=1;continue
            if expect is None:
                C['definitionMissing']+=1;continue
            C['defined']+=1
            C['definedNonzero']+=bool(expect)
            p=[a,z-12]
            assert a+4<=p[1]<p[1]+4<=z
            if mode=='original':
                assert all(y<=x or x+4<=q for x in p for q,y in known[h[:8],i])
            words=[int.from_bytes(b[x:x+4],'little') for x in p]
            shifts=[[d for d in (-4,-2,2,4) if int.from_bytes(b[x+d:x+d+4],'little')==expect] for x in p]
            hit=[v==expect for v in words]
            C['bothExact']+=all(hit)
            C['sameWord']+=words[0]==words[1]
            C['oneOrBothRefused']+=not all(hit)
            C['leftShifted']+=len(shifts[0]);C['rightShifted']+=len(shifts[1])
            if expect:
                C['nonzeroBothExact']+=all(hit)
                C['nonzeroLeftShifted']+=len(shifts[0]);C['nonzeroRightShifted']+=len(shifts[1])
                C['wrongAlternativeStandard']+=sum(v in (set(E.values())-{expect}) for v in words)
            if expect and hit[0]:
                assert b[a+1:a+4]==bytes(3)
                C['nonzeroLowByteWithThreeFollowingZeroes']+=1
                C['nonzeroLowByteAtPlusOneOrTwo']+=sum(b[a+j]==expect for j in (1,2))
                C['nextByteAtPlusFourZero']+=b[a+4]==0
                C['fourBytesAtPlusFourAllZero']+=b[a+4:a+8]==bytes(4)
            pairs[expect,hit[0],hit[1]]+=1
            widths[z-a]+=1
            rows.append([h,i,c,a,z,expect,hit,shifts,sha256(b).hexdigest()])
assert not W and (mode=='original' or seen==net)
print(json.dumps(dict(counts=C,files=len(files),widths=widths,byStandard=[[*k,v] for k,v in sorted(pairs.items())],
    rows=sorted(rows)),sort_keys=True,separators=(',',':')))
