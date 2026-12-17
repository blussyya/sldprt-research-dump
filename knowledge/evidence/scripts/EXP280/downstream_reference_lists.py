"""EXP-280. Locate component and topology-reference fields in DownstreamIdData."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (203, 266)]
from feature_nodes import history, inputs, u32
from short_reference_prefixes import KEY, short, u16


def decl(name):
    body = name.encode('ascii')
    return struct.pack('<HHH', 65535, 1, len(body))+body


UNIT = decl('moUnitComponent_c')
FIRST = decl('moFromSktEntSurfIdRep_c')
FF = bytes([255])*16
ROLES = {'face': (decl('moCompFace_c'), decl('moFaceRef_c')),
         'edge': (decl('moCompEdge_c'), decl('moEdgeRef_c'))}


def match_unit(b, a, z):
    return a >= 0 and z < len(b) and b[a:a+4] == bytes(4) and b[a+43:a+59] == FF and b[z] == 0


def witnesses(b):
    saved = {}
    tag = None
    widths = set()
    for role, (comp, ref) in ROLES.items():
        c = b.index(comp)
        u = c+len(comp)
        if b.startswith(UNIT, u):
            a = u+len(UNIT)
        else:
            tag = u16(b, u)
            assert short(tag)
            a = u+2
        z = b.index(ref, a)-1
        assert match_unit(b,a,z)
        widths.add(z-a)
        h = z+1+len(ref)
        assert struct.unpack_from('<II',b,h) == (1,0)
        assert b[h+20:h+36] == KEY and u16(b,h+36) == 0
        saved[role] = [c,u,a,z,z+1,h,h+38,u32(b,c-4)]
    width, = widths
    assert tag is not None
    return saved, width, tag


def main(root, maps, dest):
    C = Counter()
    out = []
    exceptions = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        histories = [s for s in f['streams'] if s['type'] == 'History']
        for s in f['streams']:
            if s['type'] != 'Config-N-DownstreamIdData':
                continue
            i, b = s['id'], s['data']
            hist, = histories
            pairs, stamp = history(hist)
            n, v0, d0, v1, d1, x, y, time, first_n = struct.unpack_from('<9I', b, 0)
            assert b.startswith(FIRST, 36)
            C['streams'] += 1
            C['laterReleasePairInHistory'] += (v1,d1) in pairs
            C['earlierReleasePairInHistory'] += (v0,d0) in pairs
            C['word28MatchesHistorySave'] += time in stamp
            wits, width, unit_tag = witnesses(b)
            for coll, row in wits.items():
                C[coll+'Declarations'] += 1
            declared = {t[5]: role for role,t in wits.items()}
            repeats = defaultdict(list)
            roles = defaultdict(set)
            all_short = 0
            for match in re.finditer(re.escape(KEY), b):
                h = match.start()-20
                if h < 2 or h+38 > len(b):
                    continue
                pair = struct.unpack_from('<II', b, h)
                if pair != (1,0) or u16(b,h+36):
                    continue
                if h in declared:
                    continue
                all_short += 1
                p = h-3-width
                if p < 8 or not short(u16(b, h-2)):
                    continue
                if not match_unit(b,p,h-3) or u16(b,p-2) != unit_tag or not short(u16(b,p-4)):
                    continue
                wrap = u16(b,p-4)
                ref = u16(b,h-2)
                C['shiftedWidthPlusTwo'] += match_unit(b,p-2,h-3) and u16(b,p-4)==unit_tag
                C['shiftedWidthMinusTwo'] += match_unit(b,p+2,h-3) and u16(b,p)==unit_tag
                roles[wrap].add(ref)
                repeats[wrap,ref].append([p-8,p-4,p-2,p,h-3,h-2,h,h+38,u32(b,p-8)])
            assert len(roles)==2 and all(len(v)==1 for v in roles.values())
            assert len(repeats)==2
            groups = []
            for role, first in sorted(wits.items(),key=lambda r:r[1][0]):
                start = first[0]
                next_witness = min((v[0] for r,v in wits.items() if v[0]>start),default=len(b))
                choices = [(p,k) for p,k in repeats if start<repeats[p,k][0][0]<next_witness]
                # The first repeat after the corresponding literal wrapper anchors the tag pair.
                key = min(choices,key=lambda k:repeats[k][0][0])
                selected = repeats.pop(key)
                matches = [a for a,_,_,_,_,_,_,_,_ in selected]
                assert all(first[6] <= a for a in matches)
                count_claim = first[-1]
                values = [r[-1] for r in selected]
                C[role+'RepeatRows'] += len(values)
                C[role+'ClaimEqualsCount'] += count_claim == 1+len(values)
                C['nonzeroPrefixWord16'] += u32(b,first[5]+16)!=0
                C['nonzeroPrefixWord16'] += sum(u32(b,row[6]+16)!=0 for row in selected)
                # Tag occurrences not led by the verified component would disprove exclusivity.
                occurrences = sum(1 for _ in re.finditer(re.escape(struct.pack('<H',key[1])),b))
                C['extraShortTagOccurrences'] += occurrences-len(values)
                groups.append([role,first,key,selected])
            assert not repeats
            C['recognizedShortPrefixes'] += sum(len(x[3]) for x in groups)
            C['seenShortPrefixes'] += all_short
            summed = sum(1+len(x[3]) for x in groups)
            C['firstWordEqualsBothCountsPlusOne'] += n==summed+1
            floor = 0
            any_gap = False
            for role, first, m, repeated in groups:
                w = 1+len(repeated)
                ids = [r[-1] for r in repeated]
                exact = first[-1] == w and all(id == floor+j+1 for j,id in enumerate(ids))
                C[role+'CountAndRepeatOrdinalsMatch'] += exact
                if exact:
                    C['sequentialOrdinals'] += len(ids)
                any_gap |= not exact
                floor += w
            C['filesWithBothOrdinalRuns'] += not any_gap
            if n!=summed+1 or any(g[1][-1]!=len(g[3])+1 for g in groups):
                exceptions.append([d[:8],i,code,n,summed,
                                   [[role,first[-1],len(rows)+1] for role,first,key,rows in groups]])
            out.append([d,i,code,n,width,groups])
    data = json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=C,exceptions=exceptions,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),indent=2,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
