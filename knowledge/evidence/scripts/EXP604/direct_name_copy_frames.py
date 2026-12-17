"""EXP-604. Bound transitions from direct name rows to verified copies."""
import hashlib
import json
import lzma
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 203, 266, 268, 562)]
from arrays import inputs, u16
from feature_nodes import xml
from naming_frames import LINK, anchor_links, copied_links, high
from topology_naming_rows import indexed_seconds, naming

ERRORS = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def right(b, p):
    return high(u16(b, p)) and u16(b, p+2) < 32768


def simple(b, a, z):
    n = z-a
    if n < 0:
        return False
    if n%4 == 2:
        if u16(b, z-2) not in (0xffff, 0xfffe) and u16(b, z-2) > 4096:
            return False
        z -= 2
    if (z-a)%4:
        return False
    return all(v <= 1_000_000 or v in (0xffffffff, 0xfffffffe)
               for v, in struct.iter_unpack('<I', b[a:z]))


def nested_fields(at):
    return [[at, at+2, 'nestedClassTag'], [at+2, at+4, 'nestedContext'],
            [at+4, at+6, 'nestedFeatureTag'], [at+6, at+8, 'nestedDocumentSlotUnknown'],
            [at+8, at+12, 'nestedFeatureId'], [at+12, at+16, 'nestedSavedSecond']]


def main(root, maps, target):
    totals = Counter()
    codes = defaultdict(Counter)
    widths = defaultdict(Counter)
    out = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        ss = {s['type']: s for s in f['streams']}
        keyword_stream = ss.get('KeyWords') or ss.get('KeyWords__ZLB')
        if not keyword_stream:
            continue
        names = {(int(x.get('id')), x.get('Name')) for x in xml(keyword_stream) if x.get('id') and x.get('Name')}
        ids = {k for k, _ in names}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            witnesses, originals = anchor_links(b, ids)
            if not witnesses or not originals:
                continue
            copies = copied_links(b, witnesses, originals)
            try:
                saved = indexed_seconds(b, code, names)
            except ERRORS:
                saved = {}
            checked = {(i, t) for rr in witnesses.values() for i, t in rr}
            ordered = sorted(originals | copies.keys())
            c = Counter()
            for left, end in zip(ordered, ordered[1:]):
                if left not in originals or end not in copies:
                    continue
                a, z = left+12, end-4
                gap = end-a
                if not 4 <= gap <= 132 or gap%2 or not right(b, z):
                    continue
                c['framedTransitions'] += 1
                widths['all'][gap] += 1
                for sh in (-2, 2):
                    c[f'rightPrefixAt{sh}'] += right(b, z+sh)
                fields = [[z, z+2, 'classTag'], [z+2, end, 'contextWordUnknown']]
                if simple(b, a, z):
                    c['simpleNumericSpans'] += 1
                    widths['simple'][gap] += 1
                    if a < z:
                        fields.append([a, z, 'precedingWordsUnknown'])
                else:
                    found = []
                    for p in range(a, z-15, 2):
                        record = naming(b, p)
                        if record is None:
                            continue
                        _, _, key, seconds = record
                        from_name = (key, seconds) in checked
                        from_node = seconds in saved.get(key, ())
                        if from_name or from_node:
                            found.append((p, key, seconds, from_name, from_node))
                    if all(u+16 <= v for (u, *_), (v, *__) in zip(found, found[1:])):
                        c['nestedNameTransitions'] += bool(found)
                        for p, key, seconds, from_name, from_node in found:
                            c['nestedNameRows'] += 1
                            c['nestedNameMatchesNamingLink'] += from_name
                            c['nestedNameMatchesFeatureTime'] += from_node
                            c['nestedEqualsLeftIdentity'] += LINK.unpack_from(b, left)[2:] == (key, seconds)
                            c['nestedEqualsRightIdentity'] += LINK.unpack_from(b, end)[2:] == (key, seconds)
                            for sh in (-2, 2):
                                v = naming(b, p+sh)
                                c[f'nestedAt{sh}'] += bool(v and v[2:] == (key, seconds))
                            fields.extend(nested_fields(p))
                    elif found:
                        c['overlappingNestedCandidates'] += 1
                out.append([sha, s['id'], sorted(fields)])
            totals.update(c)
            codes[code].update(c)
    raw = json.dumps(sorted(out), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=totals, byCode=codes, byWidth=widths,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
