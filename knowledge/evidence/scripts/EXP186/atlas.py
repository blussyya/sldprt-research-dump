"""EXP-186. Join the file, stream and expanded maps without adding their byte counts."""
import gzip
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
physical = Counter()
expanded = Counter()
extracted = Counter()
outside = Counter()
inner_open = Counter()
codes = defaultdict(Counter)
summary = Counter()


def prior(number, name='ranges'):
    folder = BASE/f'EXP{number}'
    xz = name == 'ledger'
    digest = json.loads((folder/('totals.json' if xz else 'counts.json')).read_text())[name+'SHA256']
    path = folder/(name+('.json.xz' if xz else '.json.gz'))
    data = (lzma if xz else gzip).decompress(path.read_bytes())
    assert hashlib.sha256(data).hexdigest() == digest
    return json.loads(data)


def write(path, rows):
    raw = json.dumps(rows, separators=(',', ':')).encode()
    path.write_bytes(lzma.compress(raw, preset=5))
    return hashlib.sha256(raw).hexdigest()


def replace(old, add, n, gap, totals):
    spans = []
    items = iter(sorted(add))
    item = next(items, None)
    cursor = 0
    for row in old:
        a, z, label = row[:3]
        assert cursor == a < z <= n
        if label == gap:
            while item and item[0] < z:
                start, stop = item[:2]
                assert a <= start < stop <= z
                if a < start:
                    spans.append([a, start, gap])
                spans.append(item)
                a = stop
                item = next(items, None)
            if a < z:
                spans.append([a, z, gap])
        else:
            spans.append(row)
        cursor = z
    assert cursor == n and not item
    cursor = 0
    for a, z, kind, *_ in spans:
        assert cursor == a < z <= n
        totals[kind] += z-a
        cursor = z
    assert cursor == n
    return spans


def blocks(items):
    for a, z, kind, h, suffix in items:
        yield [a, h+4, 'literal']
        yield [h+4, suffix, 'filler.'+kind]
        yield [suffix, z, 'literal']


def sketch(add, start, end, tail, data, kind):
    tag = start+(45 if kind == 'point' else 43)
    assert start < tag < tail < data < end
    name = 'sketch.null' if tail-tag == 2 else 'sketch.object'
    add.extend([[start, tag, 'sketch.'+kind], [tag, tail, name],
                [tail, data, 'sketch.tail'], [data, end, 'sketch.'+kind+'Data']])


def additions():
    result = defaultdict(list)
    for d, i, rows in prior(183):
        add = result[d, i]
        for a, z, np, nl, na, fields in rows:
            assert len(fields) == np+nl+na
            add.append([a, a+4, 'sketch.points'])
            p = a+4
            for count, kind in ((np, 'point'), (nl, 'line'), (na, 'arc')):
                if kind != 'point':
                    end = p+(6 if kind == 'line' else 12)
                    add.append([p, end, 'sketch.'+kind+'s'])
                    p = end
                for j, (start, tail, data) in enumerate(fields[:count]):
                    assert start == p
                    if kind == 'point':
                        p = fields[j+1][0] if j+1 < count else (
                            fields[count][0]-6 if nl else fields[count][0]-18 if na else z-18)
                    else:
                        p = data+(20 if kind == 'line' else 40)
                    sketch(add, start, p, tail, data, kind)
                fields = fields[count:]
            assert p == z
    for d, i, _, _, _, rows in prior(184):
        for a, tail, data, z in rows:
            sketch(result[d, i], a, z, tail, data, 'later')
    return result


def section(part, kind, keys, code):
    n = part['n']
    tag = part['kind']
    if n == 0:
        spans = []
    elif tag == 'display':
        spans = part['spans']
    elif tag == 'opaque':
        spans = [[0, n, 'xml' if kind in ('KeyWords__ZLB', 'Features__ZLB') else 'outside']]
    else:
        assert tag in ('plain', 'partition', 'deltas') and part['covered'] == n
        spans = [[0, n, tag]]
    result = replace(spans, keys, n, 'outside', expanded)
    codes[code]['expanded'] += n
    for a, z, label in result:
        if label == 'outside':
            inner_open[kind] += z-a
            codes[code]['expandedOpen'] += z-a
    summary['sections'] += 1
    return [part['start'], part['end'], part['mode'], part.get('chunks', []), n, part.get('schema'), result]


def main(maps, atlas, ledger):
    keys = {(d, i): [[a, z, 'key.'+k] for a, z, k in rows]
            for d, i, inner, rows in prior(177) if inner}
    filler = prior(181)
    add = additions()
    old = {(d, i): rows for d, i, rows in prior(180, 'ledger')}
    digest = hashlib.sha256()
    files = {}
    rows = []
    prefixes = set()
    for path in sorted(maps.glob('*.json.gz')):
        raw = gzip.decompress(path.read_bytes())
        digest.update(raw)
        f = json.loads(raw)
        sha = f['sha']
        code = int(f['version'])
        d = sha[:8]
        assert d not in prefixes
        prefixes.add(d)
        codes[code]['files'] += 1
        codes[code]['physical'] += f['size']
        spans = replace(f['spans'], blocks(filler.pop(sha, [])), f['size'], 'modernGap', physical)
        streams = []
        for i, s in enumerate(f['streams']):
            assert i == s['id']
            kind, n = s['type'], s['n']
            joined = replace(old.pop((d, i)), add.pop((d, i), []), n, 'outside', extracted)
            rows.append([d, i, joined])
            codes[code]['extracted'] += n
            codes[code]['streams'] += 1
            gaps = [(a, z) for a, z, k in joined if k == 'outside']
            if gaps:
                summary['streamsWithGaps'] += 1
            summary['gaps'] += len(gaps)
            for a, z in gaps:
                outside[kind] += z-a
                codes[code]['outside'] += z-a
            if (d, i) in keys:
                assert len(s['parts']) == 1
            parts = [section(part, kind, keys.pop((d, i), []), code) for part in s['parts']]
            streams.append([kind, n, parts])
        files[sha] = [code, f['container'], f['size'], spans, streams]
    assert not keys and not filler and not add and not old and not physical['modernGap']
    assert digest.hexdigest() == json.loads((BASE/'EXP169/counts.json').read_text())['mapsSha256']
    assert sum(physical.values()) == sum(r['physical'] for r in codes.values())
    assert sum(extracted.values()) == sum(r['extracted'] for r in codes.values())
    assert sum(expanded.values()) == sum(r['expanded'] for r in codes.values())
    summary.update(files=len(files), streams=len(rows), physical=sum(physical.values()),
                   extracted=sum(extracted.values()), expanded=sum(expanded.values()),
                   outside=sum(outside.values()), expandedOpen=sum(inner_open.values()))
    result = dict(summary=summary, byCode=codes, physical=physical, extracted=extracted,
                  expanded=expanded, gapsByFamily=outside, expandedGapsByFamily=inner_open,
                  atlasSHA256=write(atlas, files), ledgerSHA256=write(ledger, rows))
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
