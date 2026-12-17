"""EXP-560. Read external-handle tables beside offset and fit-spline relations."""
import gzip
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,193)]
from relations import relation,inputs,u16

U32 = struct.Struct('<I')
SOURCE = struct.Struct('<HHHiI')
TARGET = struct.Struct('<HHiI')
MARK = re.compile(struct.pack('<6I',*range(1,7)))
FACE = b'\xff\xff\x01\x00\x11\x00moSingleFaceRef_w'
TAIL = bytes(10)+U32.pack(1)
ERROR = (AssertionError,IndexError,ValueError,struct.error)


def u32(b,p):
    return U32.unpack_from(b,p)[0]


def source_table(b,start):
    p = start
    while p+4 <= len(b) and u32(b,p) == (p-start)//4+1:
        p += 4
        if p-start > 4*4096:
            return
    n = (p-start)//4
    stop = p+n*14
    if stop+14+len(FACE) > len(b) or b[stop:stop+14] != TAIL or not b.startswith(FACE,stop+14):
        return
    slots = []
    for j in range(p,stop,14):
        one,tag,slot,signed,zero = SOURCE.unpack_from(b,j)
        if one!=1 or not 0x8000 <= tag < 0xffff or signed!=-1 or zero!=0:
            return
        slots.append((tag,slot))
    if len(set(slots)) != n:
        return
    return p,stop,slots


def prior_ranges():
    p = BASE/'EXP265'
    raw = gzip.decompress((p/'ranges.json.gz').read_bytes())
    assert hashlib.sha256(raw).hexdigest() == json.loads((p/'counts.json').read_text())['rangesSHA256']
    old = {(d,i,z):len(rows) for d,i,_,_,z,rows in json.loads(raw)}
    p = BASE/'EXP259'
    raw = lzma.decompress((p/'ranges.json.xz').read_bytes())
    assert hashlib.sha256(raw).hexdigest() == json.loads((p/'counts.json').read_text())['rangesSHA256']
    ranges = {(d,i): (a,z) for d,i,_,_,a,z,_,records,_ in json.loads(raw)
              if len(records)==564 and {r[2] for r in records}=={16,60}}
    return old,ranges


def handles(b,p,stop,code):
    old = []
    new = []
    src = set()
    mapped = []
    while p < stop:
        z,k,off,hs = relation(b,p,code,2)
        assert z > p
        left,right = [tuple(a[:2]) for a in hs]
        if k==16:
            old.append(left)
            new.append(right)
        else:
            assert k==60
            src.add(left)
            mapped.append(right)
        p = z
    assert p==stop and len(src)==1 and len(new)==len(mapped)==len(old)
    assert set(new)==set(mapped) and len(set(old))==len(old)
    return old,new,next(iter(src)),mapped


def target_table(b,s,f):
    norm = b''.join(TARGET.pack(tag,slot,-1,0) for tag,slot in [s]+f)
    anchor = U32.pack(len(f)+1)+norm
    found = [m.start() for m in re.finditer(re.escape(anchor),b)]
    if len(found)!=1:
        return
    p = found[0]
    start = p+4
    stop = start+12*(len(f)+1)
    tail = stop+16+2*len(f)
    if tail>len(b):
        return
    if tuple(struct.unpack_from('<4I',b,stop)) != (2,1,1,len(f)):
        return
    if b[stop+16:tail] != b'\x01\x00'*len(f):
        return
    return p,start,stop,tail


def main():
    root,maps,target = map(Path,sys.argv[1:])
    sources, relations = prior_ranges()
    counts = Counter()
    versions = Counter()
    out = []
    for f in inputs(root,maps):
        code,d = f['version'],f['sha']
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i = s['data'],s['id']
            for hit in MARK.finditer(b):
                a = hit.start()
                counts['ordinalRunCandidates'] += 1
                table = source_table(b,a)
                if table is None:
                    continue
                p,z,slots = table
                counts['boundedSourceTables'] += 1
                counts['sourceRows'] += len(slots)
                versions[code] += 1
                rows = [(a,p,'sourceOrdinalTable')]
                for j in range(p,z,14):
                    rows.extend([(j,j+2,'sourceOneU16'),(j+2,j+4,'sourceClassTag'),(j+4,j+6,'sourceHandleSlot'),
                                 (j+6,j+10,'sourceMinusOne'),(j+10,j+14,'sourceZeroU32')])
                rows.extend([(z,z+10,'sourceZerosUnknown'),(z+10,z+14,'sourceTrailingOne')])
                out.append([d[:8],i,code,rows])
                atlas = sources.get((d,i,a))
                if atlas != len(slots) or (d,i) not in relations:
                    continue
                start,stop = relations[d,i]
                try:
                    old,new,owner,curve = handles(b,start,stop,code)
                except ERROR:
                    continue
                counts['sourceMatchesFirstOffsetHandle'] += sum(a==b for a,b in zip(slots,old))
                counts['sourceMatchesSecondOffsetHandle'] += sum(a==b for a,b in zip(slots,new))
                counts['sourceMatchesOneRowLater'] += sum(a==b for a,b in zip(slots[1:],old))
                counts['sourceSlotsNonSequential'] += sum(x[1]!=slots[0][1]+k for k,x in enumerate(slots))
                counts['sourceOtherClassTag'] += sum(x[0]!=slots[0][0] for x in slots)
                counts['sourceFollowsSameCount'] += 1
                q = target_table(b,owner,curve)
                if q is None:
                    continue
                t0,t1,t2,t3 = q
                counts['dependentTargetTables'] += 1
                counts['ownerHandleMatches'] += TARGET.unpack_from(b,t1)[:2]==owner
                counts['targetRows'] += len(curve)
                counts['targetMatchesOriginalOrder'] += sum(TARGET.unpack_from(b,t1+12*(j+1))[:2]==x for j,x in enumerate(curve))
                counts['targetMatchesSorted'] += sum(TARGET.unpack_from(b,t1+12*(j+1))[:2]==x for j,x in enumerate(sorted(curve)))
                counts['targetOffsetByOne'] += sum(TARGET.unpack_from(b,t1+12*(j+2))[:2]==x for j,x in enumerate(curve[:-1]))
                counts['targetTrailingU16One'] += len(curve)
                rows.append((t0,t1,'targetCount'))
                for j in range(t1,t2,12):
                    label = 'owner' if j==t1 else 'target'
                    rows.extend([(j,j+2,label+'ClassTag'),(j+2,j+4,label+'HandleSlot'),
                                 (j+4,j+8,'targetMinusOne'),(j+8,j+12,'targetZeroU32')])
                rows.extend([(t2,t2+12,'targetTailWordsUnknown'),(t2+12,t2+16,'targetOneWordCount'),
                             (t2+16,t3,'targetOneU16Array')])
                assert all(a < z for a,z,k in rows)
    raw = json.dumps(sorted(out),separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,byCode=versions,rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main()
