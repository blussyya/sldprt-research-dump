"""EXP-598. Locate release footers between naming links and topology references."""
import hashlib
import json
import lzma
import struct
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 203, 266, 268, 562, 567)]
from arrays import inputs, u32
from feature_nodes import candidates, features_tag, history, xml
from naming_frames import LINK, anchor_links
from standalone_topology_prefixes import PAIR, prefix

ERRORS = (AssertionError, IndexError, UnicodeError, ValueError, KeyError, struct.error)


def known_link(b, p, original, witnesses):
    if not 0 <= p <= len(b)-LINK.size:
        return False
    tag, slot, ident, second = LINK.unpack_from(b, p)
    return p in original or (ident, second) in witnesses.get((tag, slot), ())


def main(root, maps, target):
    totals = Counter()
    by_code = defaultdict(Counter)
    widths = Counter()
    out = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        ss = {s['type']: s for s in f['streams']}
        words = ss.get('KeyWords', ss.get('KeyWords__ZLB'))
        if not words:
            continue
        names = {(int(x.get('id')), x.get('Name')) for x in xml(words) if x.get('id') and x.get('Name')}
        ids = {k for k, _ in names}
        try:
            earlier = {v for v, _ in history(ss['History'])[0] if v <= code}
        except ERRORS:
            earlier = set()
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            witnesses, original = anchor_links(b, ids)
            if not witnesses and not original:
                continue
            try:
                owners = {a: k for a, _, k, n in candidates(b, features_tag(b)) if (k, n) in names}
            except ERRORS:
                owners = {}
            offsets = sorted(owners)
            c = Counter()
            for m in PAIR.finditer(b):
                p = m.start()-20
                if p < 30 or not prefix(b, p):
                    continue
                z = p-2
                if b[z-4:z] != bytes(4):
                    continue
                c['nextReferenceWithPriorZero'] += 1
                release = u32(b, z-8)
                if release != code and release not in earlier:
                    continue
                c['releaseBeforeReference'] += 1
                c['releaseMatchesFile'] += release == code
                c['releaseMatchesEarlierSave'] += release < code and release in earlier
                for sh in (-2, 2):
                    c[f'releaseAt{sh}'] += u32(b, z-8+sh) == release
                starts = [z-n-LINK.size for n in range(12, 143, 2)
                          if known_link(b, z-n-LINK.size, original, witnesses)]
                if not starts:
                    continue
                left = starts[0]
                a = left+LINK.size
                c['withCheckedLeftNamingLink'] += 1
                c['anchoredPreviousRelease'] += release < code
                c['oneLeftNamingLink'] += len(starts) == 1
                for sh in (-2, 2):
                    c[f'leftLinkAt{sh}'] += known_link(b, left+sh, original, witnesses)
                fields = [[z-8, z-4, 'releaseCode'], [z-4, z, 'lastZeroWordUnknown']]
                if (z-a) % 4 == 0:
                    seq = [v for v, in struct.iter_unpack('<I', b[a:z-8])]
                    if all(v <= 4096 or v in (0xffffffff, 0xfffffffe) for v in seq):
                        first = seq[0]
                        c['compactWordSpans'] += 1
                        c['compactFirstWordInKeywords'] += first in ids
                        c['compactFirstEqualsLeftLinkId'] += first == LINK.unpack_from(b, left)[2]
                        j = bisect_left(offsets, a)
                        c['compactFirstEqualsPreviousFeature'] += j > 0 and first == owners[offsets[j-1]]
                        c['compactFirstEqualsNextFeature'] += j < len(offsets) and first == owners[offsets[j]]
                        widths[z-a] += 1
                        fields.insert(0, [a, a+4, 'firstWordUnknown'])
                        if a+4 < z-8:
                            fields.insert(1, [a+4, z-8, 'tailWordsUnknown'])
                out.append([sha, s['id'], fields])
            totals.update(c)
            by_code[code].update(c)
    raw = json.dumps(sorted(out), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=totals, byCode=by_code, compactWidths=widths,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
