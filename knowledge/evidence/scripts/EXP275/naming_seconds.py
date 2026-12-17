"""EXP-275. Compare stored naming seconds across rows and configurations."""
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (203, 266, 268)]
from feature_nodes import inputs, xml
from short_reference_prefixes import KEY, u16
from topology_naming_rows import indexed_seconds, naming


def main(root, maps):
    counts = Counter()
    codes = defaultdict(Counter)
    exception = []
    lags = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = codes[code]
        streams = {s['type']: s for s in f['streams']}
        keys = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        names = {(int(x.get('id')), x.get('Name')) for x in xml(keys)
                 if x.get('id') and x.get('Name')}
        archives = []
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b, i = s['data'], s['id']
            seconds = indexed_seconds(b, code, names)
            stored = defaultdict(Counter)
            tags = defaultdict(Counter)
            for hit in re.finditer(re.escape(KEY), b):
                h = hit.start()-20
                if h < 2 or h+38 > len(b):
                    continue
                x, y, kind = struct.unpack_from('<III', b, h)
                if (x, y) not in ((1, 0), (0xffffffff, 0xffffffff)):
                    continue
                if not 1 <= kind <= 4096 or u16(b, h+36):
                    continue
                q = h+38
                while (r := naming(b, q)) is not None:
                    q += 20
                    tag, _, ident, sec = r
                    pool = seconds.get(ident)
                    if not pool:
                        continue
                    c['withNode'] += 1
                    if not 700_000_000 <= sec <= 2_000_000_000:
                        c['outsideClockWindow'] += 1
                        continue
                    c['inClockWindow'] += 1
                    stored[ident][sec] += 1
                    tags[ident, tag][sec] += 1
                    c['equalToNodeSecond'] += sec in pool
                    c['earlierThanAllOwnNodes'] += sec < min(pool)
                    c['laterThanAllOwnNodes'] += sec > max(pool)
                    c['laterThanSomeOwnNodes'] += sec > min(pool)
                    if sec < min(pool):
                        lags.append(min(pool)-sec)
                    for delta in (-2, -1, 1, 2):
                        other = seconds.get(ident+delta)
                        if other:
                            c[f'shiftId{delta}Comparable'] += 1
                            c[f'shiftId{delta}LaterThanAll'] += sec > max(other)
            if not stored:
                continue
            c['archives'] += 1
            for ident, ts in stored.items():
                c['archiveFeaturePairs'] += 1
                c['archiveFeaturePairsWithOneNamingSecond'] += len(ts) == 1
                if len(ts) > 1:
                    exception.append([d[:8], i, code, ident, len(ts), sum(ts.values())])
            for (ident, _), ts in tags.items():
                c['olderRowsWithSameTagAndRepeatedSecond'] += sum(
                    n for sec, n in ts.items() if n >= 2 and sec < min(seconds[ident]))
            archives.append(stored)
        if len(archives) > 1:
            for ident in set().union(*(set(a) for a in archives)):
                sets = [set(a[ident]) for a in archives if ident in a]
                if len(sets) > 1:
                    c['fileFeaturesInMultipleArchives'] += 1
                    c['fileFeaturesWithSameNamingSecondsAcrossArchives'] += all(
                        r == sets[0] for r in sets)
    for c in codes.values():
        counts.update(c)
    lags.sort()
    cuts = {p: lags[min(len(lags)-1, int(p*len(lags)))] for p in (0, .25, .5, .75, 1)} if lags else {}
    print(json.dumps(dict(counts=counts, byCode=codes, earlierLagSeconds=cuts,
                          multipleNamedSeconds=sorted(exception)), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
