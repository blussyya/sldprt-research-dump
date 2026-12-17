"""EXP-333. Find display-dimension prefixes from their string and handle suffix."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (203, 257, 271, 305)]
from display_handle_repeats import WIDTH, FIXED, bounds, inputs, short, strings, u16, u32
from display_favourite_spans import NAME, WORDS

MARK = bytes.fromhex('fffeff')


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def shape_templates(root, maps):
    locations = defaultdict(list)
    for row in load(BASE / 'EXP257/ranges.json.gz'):
        d, i, code, _, p = row[:5]
        locations[d, i].append((code, p))
    seen = defaultdict(set)
    for f in inputs(root, maps):
        d = f['sha']
        for s in f['streams']:
            for code, p in locations[d, s['id']]:
                seen[code].add(s['data'][p:p + 32])
    return seen


def main(root, maps, template_root, template_maps, previous, more, views, dest):
    templates = shape_templates(template_root, template_maps)
    prior = defaultdict(set)
    for path in (previous, more):
        for row in load(path):
            prior[row[0], row[1]].add(row[3])
    view_ids = {(d, i): {r[7] for r in parts} for d, i, _, _, parts, *_ in load(views)}
    counts = defaultdict(Counter)
    rows = []
    by_stream = Counter()
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        if code not in WIDTH:
            continue
        c = counts[code]
        other = {s['name'].casefold(): s['id'] for s in f['streams'] if s['type'] == 'Config-N'}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b, i = s['data'], s['id']
            old = prior[d, i]
            config = s['name'].casefold().removesuffix('-resolvedfeatures')
            vi = view_ids.get((d, other.get(config)))
            found = {}
            for hit in re.finditer(re.escape(MARK), b):
                q = hit.start()
                handle = q - WIDTH[code] - 2
                if handle < 2 or not short(b, handle):
                    continue
                tail = strings(b, q)
                if tail is None:
                    continue
                last = tail[-1]
                variants = []
                for width in (282, 310):
                    at = last + width
                    if b[at:at + len(NAME) + 8] == NAME + WORDS:
                        variants.append([at, at + len(NAME), 'literal'])
                    elif at + 10 <= len(b) and b[at + 2:at + 10] == WORDS and short(b, at):
                        variants.append([at, at + 2, 'short'])
                if len(variants) != 1:
                    c['twoFavouriteShapes'] += len(variants) > 1
                    continue
                c['matchedSuffixes'] += 1
                frames = []
                for n in range(65):
                    body = handle - 4 * n - FIXED[code]
                    if body < 2 or not short(b, body - 2):
                        continue
                    if u32(b, body + 151) == n and b[body:body + 32] in templates[code]:
                        frames.append((body, n))
                if len(frames) != 1:
                    c['suffixWithoutUniqueFrame'] += 1
                    continue
                body, n = frames[0]
                assert bounds(b, body, code) == (handle, n)
                start = body - 2
                at, payload, tag_type = variants[0]
                if start in old:
                    c['alreadyLocated'] += 1
                    continue
                row = [d, i, code, start, body, body + 151, body + 155 + 4 * n,
                       handle, handle + 2, tail, at, payload, payload + 8, tag_type]
                if start in found:
                    c['multipleSuffixes'] += 1
                    continue
                found[start] = row
                ids = struct.unpack_from(f'<{n}I', b, body + 155)
                c['viewIDs'] += n
                c['viewIDsComparable'] += n if vi is not None else 0
                if vi is not None:
                    c['viewIDsMatch'] += sum(v in vi for v in ids)
                    c['viewIDPlusOneMatches'] += sum(v + 1 in vi for v in ids)
                c['shiftedCStringStart'] += sum(strings(b, q + j) is not None for j in (-2, 2))
                c['shiftedFavouriteWords'] += sum(b[payload + j:payload + j + 8] == WORDS for j in (-2, 2))
            stop = 0
            for start, row in sorted(found.items()):
                if start < stop:
                    c['overlappingRanges'] += 1
                    continue
                stop = row[-2]
                c['newPrefixes'] += 1
                c['prefixThroughFavouriteBytes'] += stop - start
                c[row[-1] + 'Favourites'] += 1
                c['shortWidthBeforeFavourite'] += row[10] - row[9][-1] == 282
                by_stream[d[:8], i, code] += 1
                rows.append(row)
    total = Counter()
    for c in counts.values():
        total.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts, templates={k: len(v) for k, v in templates.items()},
                          streams=sorted([*k, n] for k, n in by_stream.items()),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
