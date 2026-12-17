"""EXP-564. Read named dimension scalars and the counted handles that follow."""
import hashlib
import json
import lzma
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,195)]
from parameters import CONFIG, ID, NUMBER, candidates, database, features_tag, headers, inputs, keyword, short

D = struct.Struct('<d')
I = struct.Struct('<I')
H = struct.Struct('<H')
HANDLE = struct.Struct('<HHiI')
ERROR = (AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)


def h(b,p):
    return H.unpack_from(b,p)[0]


def i(b,p):
    return I.unpack_from(b,p)[0]


def d(b,p):
    return D.unpack_from(b,p)[0]


def short_tag(x):
    return 0x8000<x<65535


def handle(b,p):
    tag,slot,signed,zero = HANDLE.unpack_from(b,p)
    if short_tag(tag) and signed==-1 and zero==0:
        return tag,slot


def pmi(s):
    rows = defaultdict(set)
    if s is None:
        return rows
    try:
        for p in database(s,Counter())[0].values():
            if b'cadText' in p and len(p[b'dimItems'])==1 and p[b'dimItems'][0].get(b'value') is not None:
                ident = ID.fullmatch(p[b'iDString'])
                rows[p[b'cadText'].decode()].add((p[b'dimItems'][0][b'value'], int(ident[1]) if ident else 0))
    except ERROR:
        return defaultdict(set)
    return rows


def body(b,start,stop):
    candidates = []
    for shift in (0,4,8):
        a = start+shift
        if shift and any(b[start:a]):
            continue
        val = d(b,a)
        if not math.isfinite(val) or val!=0 and not 1e-9<=abs(val)<=1e4:
            continue
        if b[a+8:a+11]!=bytes(3):
            continue
        for width in (43,44,47,48):
            pos = a+width
            if pos+18>stop or handle(b,pos) is None:
                continue
            end = pos
            entries = []
            while end+12<=stop and len(entries)<32 and (v:=handle(b,end)) is not None:
                entries.append(v)
                end += 12
            n = len(entries)
            if end+6>stop or b[end:end+6]!=b'\x01\x00'*3:
                continue
            count_places = [q for q in (pos-8,pos-10) if h(b,q)==n and h(b,q+2)<=1 and not any(b[q+6:pos])]
            if len(count_places)==1:
                candidates.append((a,pos,end,count_places[0],val,entries))
    if len(candidates)==1:
        return candidates[0]


def suffix(b,start,z):
    if z+5>len(b) or z-start not in (12,14,16,32,34,36,37,40,42):
        return
    if short_tag(h(b,z-8)) and i(b,z-6)==0 and short_tag(h(b,z-2)) and b[z+2:z+5]==b'\xff\xfe\xff':
        return z-8,z-6,z-2,z


def check() -> None:
    root,maps,target = map(Path,sys.argv[1:])
    counts,codes,layouts,counts_from,suffix_width = Counter(),Counter(),Counter(),Counter(),Counter()
    rows = []
    for f in inputs(root,maps):
        sha,c = f['sha'][:8],f['version']
        pool = {s['type']:s for s in f['streams']}
        keys = pool.get('KeyWords') or pool.get('KeyWords__ZLB')
        config = pool.get('CMgrHdr2')
        if not keys or not config:
            continue
        names,labels = keyword(keys)
        selected, = [r[4] for r in headers(config['data'],3400 if c==3800 else c)[0] if r[3]]
        annotations = pmi(pool.get('PMISemanticDataDB'))
        for s in f['streams']:
            pattern = CONFIG.fullmatch(s['name'])
            if pattern is None:
                continue
            active = int(pattern[1])==selected
            b = s['data']
            try:
                tag = features_tag(b)
            except ERROR:
                continue
            params = list(short(b,tag,c))
            if not params:
                continue
            features = [(a,name) for a,_,k,name in candidates(b,tag) if (k,name) in names]
            k = 0
            scope = ''
            for j,(p,q,a,name) in enumerate(params):
                z = params[j+1][0] if j+1<len(params) else len(b)
                if a+73>z:
                    continue
                result = body(b,a,z)
                if result is None:
                    continue
                x,y,end,count,value,entries = result
                codes[c] += 1
                layouts[str(x-a)+'/'+str(y-x)+'/'+str(len(entries))] += 1
                counts_from[y-count] += 1
                counts['bodies'] += 1
                for shift in (-2,2):
                    counts['sameFirstHandleAtShift'+str(shift)] += handle(b,y+shift)==entries[0]
                counts['twoSameClassTags'] += len(entries)==2 and entries[0][0]==entries[1][0]
                counts['twoDistinctSlots'] += len(entries)==2 and entries[0][1]!=entries[1][1]
                while k<len(features) and features[k][0]<p:
                    scope = features[k][1]
                    k += 1
                key = name+'@'+scope
                evidence = annotations.get(key,()) if active else ()
                if evidence:
                    counts['pmiCandidates'] += 1
                    counts['pmiExactF64'] += any(q==value for q,_ in evidence)
                    for shift in (-2,2):
                        counts['pmiExactF64AtShift'+str(shift)] += any(q==d(b,x+shift) for q,_ in evidence)
                    if any(j for _,j in evidence):
                        counts['pmiIdCandidates'] += 1
                        unknown = i(b,x+11)
                        counts['pmiIdAtFirstU32'] += any(j==unknown for _,j in evidence if j)
                        counts['pmiF64AndIdTogether'] += any(j and j==unknown and q==value for q,j in evidence)
                text_values = labels.get(key,()) if active else ()
                if text_values:
                    counts['roundedLabelCandidates'] += 1
                    scales = set()
                    for text in text_values:
                        _,s0,deg = NUMBER.fullmatch(text).groups()
                        s0 = s0.replace(',','.')
                        digits = len(s0.partition('.')[2])
                        val = float(s0)
                        for factor in ([math.pi/180] if deg else [.001,.0254,.01,1.]):
                            if abs(value-val*factor)<=(.5*10**-digits+1e-10)*factor:
                                scales.add(factor)
                    counts['roundedLabelsFit'] += bool(scales)
                fields = []
                if a<x:
                    fields.append([a,x,'prefixZerosUnknown'])
                fields.extend([[x,x+8,'storedF64'],[x+8,x+11,'threeZeroBytes'],[x+11,x+15,'firstWordUnknown'],
                               [x+15,count,'prefixFieldsUnknown'],[count,count+2,'handleCount'],
                               [count+2,y,'handlePrefixUnknown']])
                for h0 in range(y,end,12):
                    fields.extend([[h0,h0+2,'handleClassTag'],[h0+2,h0+4,'handleSlot'],
                                   [h0+4,h0+8,'handleMinusOne'],[h0+8,h0+12,'handleZeroWord']])
                fields.append([end,end+6,'threeOneWords'])
                tail = suffix(b,end+6,z)
                if tail:
                    x0,x1,x2,x3 = tail
                    counts['boundedTail'] += 1
                    counts['tailUnknownBytesAllZero'] += not any(b[end+6:x0])
                    suffix_width[z-end-6] += 1
                    fields.extend([[end+6,x0,'tailBytesUnknown'],[x0,x1,'tailFirstClassTag'],
                                   [x1,x2,'tailZeroWord'],[x2,x3,'tailLastClassTag']])
                assert all(a<b==c for (a,b,_),(c,_,_) in zip(fields,fields[1:]))
                rows.append([sha,s['id'],fields])
    raw = json.dumps(sorted(rows),separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byCode=codes, layoutByFloatHandleCount=layouts,
                          countBytesBeforeHandle=counts_from, suffixWidths=suffix_width,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    check()
