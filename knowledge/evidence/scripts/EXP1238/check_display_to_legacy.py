"""Read the older parameter block that follows a checked display tail."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

BASE = Path(__file__).resolve().parent
DUMP = BASE.parent
sys.path.insert(0, str(DUMP / 'EXP1220'))
from check_legacy_release_prefixes import (
    EMPTY, MARK, NEG, ONE, PAIR, SHIFTS, STRING_DISTANCE, history_versions, inputs,
)


def layouts(b, start, stop, code, releases):
    if code not in STRING_DISTANCE:
        return []
    p = stop - STRING_DISTANCE[code]
    if p < start or b[p:p+4] != EMPTY or b[p+62:p+70] != ONE or b[p+120:p+128] != ONE:
        return []
    tail = b[p+176:p+184] == PAIR
    if tail != (code >= 11000):
        return []
    checked = []
    for first in (114, 118, 122, 126):
        q = p - first
        x = q - 95
        if x < start or b[q:q+8] != ONE:
            continue
        leading = (struct.unpack_from('<III', b, x), b[x+12:x+48])
        (release, zero, flag), fixed = leading
        if release not in releases or zero or flag not in (0, 128, 524416) or any(fixed):
            continue
        if first == 114 and code != 7000:
            continue
        for neg in (82, 86, 90):
            for mark in (38, 42, 46):
                if first-neg in (32, 36) and neg-mark in (44, 48):
                    if b[p-neg:p-neg+8] == NEG and b[p-mark:p-mark+12] == MARK:
                        checked.append((x, p, first, neg, mark, release, flag, tail))
    return checked

def load(path):
    return json.loads(lzma.decompress(path.read_bytes()) if path.suffix == '.xz' else path.read_bytes())

def original_bounds(path):
    for h, c, i, kind, a, z, left, right, _ in load(path)['rows']:
        if (kind, left, right) == ('Config-N-ResolvedFeatures', 'parameterDisplayTail.emptyCString',
                                    'parameterLeadIn.prefixWordsUnknown'):
            yield h[:8], i, c, a, z

def independent_bounds(path):
    for h, i, c, node, *_ in load(path)['rows']:
        if c in STRING_DISTANCE:
            yield h, i, c, max(0, node-1100), node-22

def main(root, maps, witness, dest, mode):
    original_files = {h[:8] for h in load(DUMP / 'EXP186' / 'atlas.json.xz')} if mode == 'net' else set()
    selected = defaultdict(list)
    for h, i, c, a, z in (original_bounds(witness) if mode == 'original' else independent_bounds(witness)):
        if h not in original_files:
            selected[h, i].append((c, a, z))
    rows, misses = [], []
    counts, by_code = Counter(), defaultdict(Counter)
    for f in inputs(root, maps):
        h, c = f['sha'][:8], f['version']
        history = next((s['data'] for s in f['streams'] if s['type'] == 'History'), None)
        releases = {v for v in history_versions(history) if 0<v<=c} if history is not None else set()
        for s in f['streams']:
            i, b = s['id'], s['data']
            for code, a, z in selected.pop((h, i), ()):
                assert c == code
                counts['bounds'] += 1
                candidates = layouts(b, a, z, c, releases)
                if len(candidates) != 1:
                    counts['ambiguous'] += len(candidates)>1
                    misses.append([h, i, c, a, z, len(candidates)])
                    continue
                x, p, first, neg, mark, release, flag, tail = candidates[0]
                markers = [(p, EMPTY), (p-first, ONE), (p-neg, NEG), (p-mark, MARK), (p+62, ONE), (p+120, ONE)]
                if tail:
                    markers.append((p+176, PAIR))
                shifted = sum(b[k+d:k+d+len(m)] == m for k,m in markers for d in SHIFTS)
                release_shifted = sum(struct.unpack_from('<I', b, x+d)[0] in releases for d in SHIFTS)
                shifts_to_end = sum(len(layouts(b, a, z+d, c, releases)) for d in SHIFTS)
                for C in (counts, by_code[c]):
                    C['matched'] += 1
                    C['firstFromCString'+str(first)] += 1
                    C['earlierRelease'] += release<c
                    C['markerShiftHits'] += shifted
                    C['releaseShiftHits'] += release_shifted
                    C['shiftedEndMatches'] += shifts_to_end
                rows.append(dict(file=h,stream=i,code=c,gapStart=a,a=x,z=z,p=p,u=first,v=neg,w=mark,
                                 tail=tail,release=release,flag=flag,new=True))
    assert not selected, len(selected)
    rows.sort(key=lambda r: (r['file'],r['stream'],r['a']))
    proof = dict(counts=counts, byCode=by_code, rows=rows, missed=sorted(misses))
    dest.write_text(json.dumps(proof,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))

if __name__ == '__main__':
    main(*map(Path, sys.argv[1:5]), sys.argv[5])
