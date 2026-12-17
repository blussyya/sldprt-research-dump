"""EXP-378. Locate CAMWorks settings, names and object indices."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 339)]
from extend import checked, merge, plan, read, write
from version_coverage import DELTAS


def annotations():
    out = defaultdict(list)

    def add(d, i, a, z, name, source):
        assert a <= z
        if a != z:
            out[d[:8], i, None].append((a, z, name, source, ('outside',)))

    for d, i, _, (a, p, end), tables in checked(376):
        def settings(x, z, name):
            add(d, i, x, z, 'camSettings.' + name, 376)
        def item(j, q, r, z, kind):
            settings(j, q, 'valueClass')
            settings(q, q + 2, 'baseClass')
            settings(q + 2, r, 'settingKeyCString')
            settings(r, z, kind)
        settings(a, p, 'documentClass')
        settings(p, p + 2, 'baseClass')
        settings(p + 2, end, 'tableCount')
        for _, a, p, x, z, end, rows in tables:
            settings(a, p, 'tableClass')
            settings(p, x - 2, 'baseClass')
            settings(x - 2, x, 'itemCount')
            for j, q, r, e, kind, child in rows:
                if kind != 'child':
                    item(j, q, r, e, kind)
                else:
                    settings(j, q, 'childTableClass')
                    settings(q, r - 2, 'baseClass')
                    settings(r - 2, r, 'childItemCount')
                    for y, v, g, h, t in child:
                        item(y, v, g, h, t)
            settings(z, end, 'sectionTailUnknown')

    for d, i, _, manager, cfg, index, idx, helper in checked(377):
        def meta(x, z, name):
            add(d, i, x, z, 'camMetadata.' + name, 377)
        if cfg:
            a, p = manager
            mr, mkey, tag, body, cr, ckey, first, second, end = cfg
            meta(a, p, 'managerClass')
            meta(tag, body, 'configurationClass')
            for start, rows in ((p, mr), (body, cr)):
                cur = start
                for x, z in rows:
                    meta(cur, x, 'fieldWordsUnknown')
                    meta(x, z, 'CString')
                    cur = z
            meta(mr[-1][1], mkey[0], 'oneWord')
            meta(*mkey, 'configurationKey')
            meta(mkey[1], tag, 'oneWord')
            meta(*ckey, 'configurationKeyCopy')
            meta(ckey[1], first[0], 'zero')
            meta(*first, 'displayNameCString')
            meta(*second, 'displayNameCStringCopy')
            meta(second[1], end, 'one')
        if idx:
            def indices(x, z, name):
                add(d, i, x, z, 'camIndex.' + name, 377)
            indices(*helper, 'helperClass')
            indices(helper[1], helper[1] + 2, 'baseClass')
            indices(helper[1] + 2, index[0], 'listCount')
            indices(*index, 'indexClass')
            for p, u, q, a, z, end in idx:
                indices(p, u, 'classTags')
                indices(u, q, 'classNameCString')
                indices(q, a, 'idCount')
                indices(a, z, 'objectNumbers')
                indices(z, end, 'repeatedOrZeroCount')
    return out


def main(out):
    atlas = read(186, 'atlas')
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    deltas = [{(d, i, j): rows for d, i, j, rows in checked(x, 'delta')}
              for x in (*DELTAS, 341, 345, 348, 351, 354, 356, 360, 363, 365, 369, 372, 375)]
    remaining = json.loads((BASE / 'EXP375/counts.json').read_text())['remainingBytes']
    requested = annotations()
    result = []
    added = defaultdict(Counter)
    refined = Counter()
    left = defaultdict(Counter)
    overlap = defaultdict(Counter)

    def join(d, i, j, kind, n, old):
        k = (d[:8], i, j)
        for patch in deltas:
            old = merge(old, patch.pop(k, []), n)
        edit = plan(old, requested.pop(k, []), overlap)
        if edit:
            result.append([*k, edit])
        scale = 'extracted' if j is None else 'expanded'
        for a, z, _, exp, prior in edit:
            if prior == 'outside':
                added[scale][exp] += z - a
            else:
                refined[exp] += z - a
        for a, z, name, *_ in merge(old, edit, n):
            if name == 'outside':
                left[scale][kind] += z - a

    for d, (_, _, _, _, streams) in atlas.items():
        for i, (kind, n, parts) in enumerate(streams):
            join(d, i, None, kind, n, ledger.pop((d[:8], i)))
            for j, p in enumerate(parts):
                join(d, i, j, kind, p[4], p[-1])
    assert not requested and not ledger and not any(deltas)
    current = {k: sum(c.values()) for k, c in left.items()}
    assert all(remaining[k] == current[k] + sum(added[k].values()) for k in remaining)
    result.sort(key=lambda r: (r[0], r[1], -1 if r[2] is None else r[2]))
    print(json.dumps(dict(deltaSHA256=write(out, result), newBytes=added, refinedBytes=refined,
                          overlap=overlap, remaining=left, remainingBytes=current),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
