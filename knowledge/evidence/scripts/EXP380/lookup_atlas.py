"""EXP-380. Inspect the byte atlas at a chosen evidence revision."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 339)]
from extend import checked, merge, read
from version_coverage import DELTAS

ATLAS_DELTAS = tuple(sorted((*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365,
                             369, 372, 375, 378, 383, 385)))


def labelled_unknown(label):
    text = label.casefold()
    return text != 'outside' and ('unknown' in text or 'opaque' in text or text == 'sketch.object')


def digest(args, files):
    if args.file is not None:
        h = hashlib.sha256()
        with args.file.open('rb') as f:
            while block := f.read(1024 * 1024):
                h.update(block)
        short = h.hexdigest()
    else:
        short = args.sha.lower()
        if re.fullmatch(r'[0-9a-f]{8,64}', short) is None:
            raise ValueError('give 8 to 64 hexadecimal SHA-256 digits')
    choices = [d for d in files if d.startswith(short)]
    if len(choices) != 1:
        raise ValueError('SHA-256 does not select exactly one atlas file')
    return choices[0]


def apply(d, i, j, rows, n, cutoff):
    rows = [r[:3] + [186] for r in rows]
    used = []
    for delta in ATLAS_DELTAS:
        if delta > cutoff:
            break
        patch = [r for s, k, t, r in checked(delta, 'delta') if s == d[:8] and k == i and t == j]
        if not patch:
            continue
        assert len(patch) == 1
        source = {(a, z, name): exp for a, z, name, exp, _ in patch[0]}
        rows = merge(rows, patch[0], n)
        rows = [r if len(r) > 3 else r + [source[tuple(r)]] for r in rows]
        used.append(delta)
    return rows, used


def inspect(args):
    files = read(186, 'atlas')
    sha = digest(args, files)
    code, container, length, physical, streams = files[sha]
    meta = dict(sha=sha, saveCode=code, container=container, cutoffDelta=args.through)
    if args.inventory:
        if any(x is not None for x in (args.stream, args.section, args.offset, args.gaps, args.marked_unknown)):
            raise ValueError('inventory cannot be combined with a stream, section or range filter')
        meta['streams'] = [dict(id=i, family=k, extractedBytes=n, expandedSections=[p[4] for p in parts])
                           for i, (k, n, parts) in enumerate(streams)]
        meta['physicalBytes'] = length
        return meta
    i, j = args.stream, args.section
    if i is None:
        if j is not None:
            raise ValueError('choose a stream before its expanded section')
        rows, used = [r[:3] + [186] for r in physical], []
        kind = 'physical'
    else:
        if not 0 <= i < len(streams):
            raise ValueError(f'stream must be 0 through {len(streams) - 1}')
        family, length, parts = streams[i]
        meta.update(stream=i, streamFamily=family)
        if j is None:
            kind = 'extracted'
            rows, = [r for d, k, r in read(186, 'ledger') if d == sha[:8] and k == i]
        else:
            if not 0 <= j < len(parts):
                raise ValueError(f'stream {i} has {len(parts)} expanded sections')
            meta['section'] = j
            kind = 'expanded'
            length, rows = parts[j][4], parts[j][-1]
        rows, used = apply(sha, i, j, rows, length, args.through)
    assert sum(z - a for a, z, _, _ in rows) == length
    meta.update(scale=kind, length=length, appliedDeltas=used,
                outsideBytes=sum(z-a for a, z, label, _ in rows if label == 'outside'),
                labelledUnknownBytes=sum(z-a for a, z, label, _ in rows if labelled_unknown(label)))
    if args.offset is not None:
        if not 0 <= args.offset < length:
            raise ValueError(f'offset must be less than {length} and non-negative')
        rows = [r for r in rows if r[0] <= args.offset < r[1]]
        assert len(rows) == 1
    if args.gaps is not None or args.marked_unknown is not None:
        limit = args.gaps if args.gaps is not None else args.marked_unknown
        if limit < 0:
            raise ValueError('range limit must be non-negative')
        def selected(label):
            return label == 'outside' or args.marked_unknown is not None and labelled_unknown(label)
        rows = sorted((r for r in rows if selected(r[2])), key=lambda r: (r[0] - r[1], r[0]))[:limit]
    meta['ranges'] = [dict(start=a, stop=z, label=k, sourceExperiment=n) for a, z, k, n in rows]
    return meta


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('--sha')
    source.add_argument('--file', type=Path)
    p.add_argument('--inventory', action='store_true')
    p.add_argument('--stream', type=int)
    p.add_argument('--section', type=int)
    p.add_argument('--through', type=int, default=ATLAS_DELTAS[-1])
    view = p.add_mutually_exclusive_group()
    view.add_argument('--offset', type=lambda x: int(x, 0))
    view.add_argument('--gaps', type=int)
    view.add_argument('--marked-unknown', type=int)
    args = p.parse_args(argv)
    if not 186 <= args.through <= ATLAS_DELTAS[-1]:
        p.error(f'revision must be between EXP-186 and EXP-{ATLAS_DELTAS[-1]}')
    try:
        print(json.dumps(inspect(args), indent=2, sort_keys=True))
    except (ValueError, OSError) as e:
        p.error(str(e))


if __name__ == '__main__':
    main(sys.argv[1:])
