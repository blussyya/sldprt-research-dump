import base64
import bisect
import gzip
import json
import lzma
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

S = Path(sys.argv[1])
mode = sys.argv[2]
raw = sys.argv[3]
W = json.loads(raw if raw.startswith('{') else Path(raw).read_text())['rows']
sys.path[:0] = [str(S / f'EXP{n}') for n in (1238, 195, 271, 336, 1243, 305)]
from check_display_to_legacy import layouts, history_versions
from parameters import short as named, features_tag
from display_handle_repeats import strings, WIDTH, bounds, short, u16
from post_favourite_settings import IDENTITY, WIDE_EMPTY, literal_class
from check_favourite_cstring_bridges import anchor, extract
from display_favourite_spans import WORDS

def xz(p):
    return json.loads(lzma.decompress(p.read_bytes()))

D = (-4, -2, 2, 4)
F = bytes.fromhex('00000000ffffffff000000000000')
OLD = set(xz(S / 'EXP186/atlas.json.xz'))
widths = {r[4] - r[3] for r in W}
codes = {r[2] for r in W}
assert len(W) == 18 and sum(r[4] - r[3] for r in W) == 25026 and codes == {10000, 12000}
I = {(h, i, p): (a, q, n) for h, i, rs in json.load(gzip.open(S / 'EXP195/ranges.json.gz')) for a, q, p, n in rs}
P = {(h, i, a): tuple(row) for h, i, c, a, *row in xz(S / f'EXP1179/{mode}-parameter-lead-ins.json.xz')['rows']}
G = defaultdict(list)
if mode == 'original':
    for h, i, c, a, z, _, _, size, _ in W:
        G[h[:8], i].append((c, a, z, size, None))
else:
    for r in xz(S / 'EXP1238/legacy-display-net.json.xz')['rows']:
        if r['code'] in codes:
            G[r['file'], r['stream']].append((r['code'], None, r['z'], None, r))

E = defaultdict(set)
for d, i, c, p, a, z, own, q, end, t, x, empty, tag, copied, same, seeds in xz(S / 'EXP707/original-witnesses.json.xz')['rows']:
    if tag:
        E[d, i].add(t)
for n in (336, 358):
    for r in json.load(gzip.open(S / f'EXP{n}/ranges.json.gz')):
        E[r[0][:8], r[1]].add(r[3] if n == 358 else r[3] - 10)

def rawright(b, z):
    if z < 0 or z + 22 > len(b) or b[z:z+14] != F:
        return
    o, u, v = struct.unpack_from('<HIH', b, z+14)
    return (o,u,v) if 0x8000 < o < 65535 and 0x8000 < v < 65535 and u in (1,2) else None

def literal_seeds(b, code):
    R = defaultdict(list)
    decls = re.compile(rb'\xff\xff\x01\x00[\x05-\x5f]\x00moDisplay[A-Za-z]{1,50}Dim_c')
    for m in decls.finditer(b):
        if m.end() - m.start() - 6 != u16(b, m.start()+4):
            continue
        h0 = bounds(b, m.end(), code)
        if h0 is None:
            continue
        a, _ = h0
        raw = u16(b, a)
        if raw == 65535:
            if b[a+2:a+4] != b'\x01\x00':
                continue
            q = u16(b, a+4)
            if not 4 <= q <= 76 or not re.fullmatch(rb'mo[A-Za-z0-9_]+', b[a+6:a+6+q]):
                continue
            e = a+6+q
        elif short(b, a):
            e = a+2
        else:
            continue
        for width in {WIDTH[code], WIDTH[code]-4, WIDTH[code]+4, WIDTH[code]+8, WIDTH[code]+10}:
            v = strings(b, e+width)
            if not v:
                continue
            for gap in (282, 310):
                t = v[-1]+gap
                x = t+10
                if anchor(b, x, code) and (not literal_class(b,a,t) or raw == 65535):
                    R[u16(b,t)].append((m.start(),t,width))
    return R

def favourite(b,a,z,code,starts):
    hits = []
    offsets = [198,202,206,210,306,310,326] + ([370] if code >= 11000 else [])
    for m in re.finditer(re.escape(IDENTITY),b[a:z]):
        x=a+m.start()-70
        t=x-10
        if t < a or x+offsets[-1]+4 > z or not anchor(b,x,code):
            continue
        matches=[]
        for end in (x-292,x-320):
            for q in starts[bisect.bisect_left(starts,max(a,end-2048)):bisect.bisect_left(starts,end-3)]:
                v=strings(b,q)
                if v and v[-1]==end:
                    matches.append(v)
        if len(matches)!=1:
            continue
        b1=extract(b,x,x+314,x+326,code,starts)
        b2=extract(b,x,x+330,x+370,code,starts) if code>=11000 else None
        if not b1 or not b1[1] or (code>=11000 and (not b2 or not b2[1])):
            continue
        hits.append((x,matches[0],offsets))
    return hits

C=Counter()
R=[]
for h,c,ss in map(json.loads,sys.stdin):
    if mode=='net' and h in OLD or c not in codes:
        continue
    want=[key for key in G if key[0]==h[:8]]
    if not want:
        continue
    H=[base64.b64decode(v,validate=True) for i,n,v in ss if n.split('/')[-1]=='History']
    if len(H)!=1:
        C['historyRefused']+=sum(len(G.pop(k))for k in want)
        continue
    versions={x for x in history_versions(H[0]) if 0<x<=c}
    for i,n,data in ss:
        m=re.fullmatch(r'(?:Contents/)?Config-([0-9]+)-ResolvedFeatures',n,re.I)
        if not m:
            continue
        J=G.pop((h[:8],i),[])
        if not J:
            continue
        b=base64.b64decode(data,validate=True)
        try:
            N={p:(u,v)for u,v,p,name in named(b,features_tag(b),c)}
        except (AssertionError,IndexError,struct.error,UnicodeError):
            C['namedParserRefused']+=len(J)
            continue
        sites=sorted(N)
        starts=[m.start()for m in re.finditer(rb'\xff\xfe\xff',b)]
        seeds=literal_seeds(b,c)
        previous=defaultdict(list)
        for t in sorted(E[h[:8],i]):
            if 0<=t and t+10<=len(b) and short(b,t) and b[t+2:t+10]==WORDS:
                previous[u16(b,t)].append(t)
        for code,a,z,size,prior in J:
            C['scope']+=1
            assert code==c and (size is None or size==len(b))
            v=rawright(b,z);rr=P.get((h[:8],i,z+22))
            if not v or not rr or v!=rr[:3]:
                C['rightRefused']+=1
                continue
            if mode=='net':
                v=layouts(b,prior['gapStart'],z,c,versions)
                if len(v)!=1 or (v[0][0],v[0][1],v[0][5])!=(prior['a'],prior['p'],prior['release']):
                    C['priorLegacyRefused']+=1
                    continue
                k=bisect.bisect_left(sites,z)-1
                if k<0:
                    C['noPreviousName']+=1
                    continue
                a=sites[k]
                if not min(widths)<=z-a<=max(widths):
                    C['noPreviousNameAtObservedWidthRange']+=1
                    continue
            else:
                assert a in N and I[h,i,a][:2]==N[a] and I[h,i,a][2]==0
                assert sites[bisect.bisect_left(sites,z)-1]==a
            C['bounded']+=1
            C['exactOriginalWidth']+=z-a in widths
            legacy=layouts(b,a,z,c,versions)
            if len(legacy)!=1:
                C['legacyRefused']+=1
                continue
            rel,_,_,_,_,release,_,_=legacy[0]
            fav=favourite(b,a,rel,c,starts)
            if len(fav)!=1:
                C['favouriteRefused']+=1
                continue
            x,ss0,offsets=fav[0]
            t=x-10
            shifts=[]
            for d in D:
                shifts.append([a+d in N,bool(rawright(b,z+d)),bool(layouts(b,a,z+d,c,versions)),
                               int.from_bytes(b[rel+d:rel+d+4],'little')in versions,
                               bool(anchor(b,x+d,c)),bool(strings(b,ss0[0]+d) and strings(b,ss0[0]+d)[-1]==ss0[-1]),
                               b[x+70+d:x+142+d]==IDENTITY])
            if any(any(s)for s in shifts):
                C['displacedRefused']+=1
                continue
            known=[s for s in previous[u16(b,t)] if s<a or s>=z]
            lit=[s for s in seeds[u16(b,t)] if s[1]!=t and (s[1]<a or s[1]>=z)]
            pairs=[b[x+20:x+28]==b[x+36:x+44], math.isfinite(struct.unpack_from('<d',b,x+20)[0])]
            assert all(pairs)
            C['guarded']+=1
            C['olderRelease']+=release<c
            C['independentIndexTag']+=bool(known)
            C['independentLiteralTag']+=bool(lit)
            C['nonemptyCStrings']+=sum(q-p>4 for p,q in zip(ss0,ss0[1:]))
            C['exactOriginalWidthGuarded']+=z-a in widths
            R.append(dict(h=h,i=i,c=c,cfg=int(m[1]),a=a,z=z,n=len(b),rfDigest=sha256(b).hexdigest(),
                          left=list(N[a]),right=list(rr[:3]),releaseAt=rel,release=release,x=x,strings=ss0,
                          offsets=offsets,shifted=shifts,independentIndexedTag=known,independentLiteralTag=lit))
if mode=='original':
    assert not G and C['scope']==18
else:
    C['missingPriorScope']=sum(map(len,G.values()))
print(json.dumps(dict(mode=mode,counts=C,rows=sorted(R,key=lambda r:(r['h'],r['i'],r['a']))),sort_keys=True,separators=(',',':')))
