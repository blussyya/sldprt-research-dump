"""EXP-600. Read release preludes before topology component objects."""
import hashlib
import json
import lzma
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 203, 266, 268, 562, 567, 598)]
from arrays import u16, u32
from feature_nodes import history, inputs, xml
from naming_frames import LINK, anchor_links
from reference_release_footers import known_link
from short_reference_prefixes import body_width, component
from standalone_topology_prefixes import PAIR, prefix

ERRORS = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def main(root, maps, target):
    counts = Counter()
    codes = defaultdict(Counter)
    spans = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        ss = {s['type']: s for s in f['streams']}
        keywords = ss.get('KeyWords', ss.get('KeyWords__ZLB'))
        if keywords is None:
            continue
        ids = {int(x.get('id')) for x in xml(keywords) if x.get('id') and x.get('Name')}
        try:
            releases = {v for v, _ in history(ss['History'])[0] if v <= code}
        except ERRORS:
            releases = set()
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            c = Counter()
            witnesses, original = anchor_links(b, ids)
            width = body_width(code)
            for m in PAIR.finditer(b):
                p = m.start()-20
                if not prefix(b, p):
                    continue
                a = component(b, p, width)
                if a is None or a < 74:
                    continue
                c['componentCandidates'] += 1
                z = a-2
                start = z-72
                if not 0x8000 <= u16(b, z-2) < 65535 or b[start+4:z-2] != bytes(66):
                    continue
                c['zeroPreludeCandidates'] += 1
                release = u32(b, start)
                known_release = release == code or release in releases
                if not known_release:
                    if release <= 4096 and any(known_link(b, start-k-LINK.size, original, witnesses)
                                               for k in range(0, 129, 2)):
                        c['shortTagWithZeroTailNoRelease'] += 1
                        spans.append([sha, s['id'], [[start+4, z-2, 'zeroWordsUnknown'],
                                                     [z-2, z, 'outerShortTagUnknown']]])
                    continue
                left = next((start-k-LINK.size for k in range(8, 129, 2)
                             if known_link(b, start-k-LINK.size, original, witnesses)), None)
                if left is None:
                    continue
                c['checkedPreludes'] += 1
                c['releaseMatchesFile'] += release == code
                c['releaseMatchesEarlierSave'] += release < code
                for sh in (-2, 2):
                    c[f'releaseAt{sh}'] += u32(b, start+sh) == release
                if width == 83:
                    other = u32(b, a+79)
                    c['hasComponentRelease'] += 1
                    c['sameComponentRelease'] += other == release
                    c['componentReleaseIsCurrentFile'] += other == code
                    c['earlierPreludeCurrentComponent'] += release < code and other == code
                beg = left+LINK.size
                fields = [[start, start+4, 'releaseCode'], [start+4, z-2, 'zeroWordsUnknown'],
                          [z-2, z, 'outerShortTagUnknown']]
                if (start-beg)%4 == 0:
                    words = [v for v, in struct.iter_unpack('<I', b[beg:start])]
                    if all(v <= 4096 or v in (0xffffffff, 0xfffffffe) for v in words):
                        c['compactLeadWords'] += 1
                        fields.insert(0, [beg, start, 'beforeReleaseWordsUnknown'])
                spans.append([sha, s['id'], fields])
            counts.update(c)
            codes[code].update(c)
    raw = json.dumps(sorted(spans), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byCode=codes, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
