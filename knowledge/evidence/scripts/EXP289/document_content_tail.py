"""EXP-289. Walk the content manager's two parallel ID lists."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203, 286)]
from document_content_tables import attach_group, cstring
from feature_nodes import inputs, xml
from manager import headers, u32

CLOSED = (AssertionError, IndexError, KeyError, struct.error, ValueError, UnicodeError)


def count(b, a):
    n = u32(b, a)
    if n > 4096:
        raise ValueError('count out of range')
    return a + 4, n


def rows(b, a, labels, text):
    a, n = count(b, a)
    if n > len(labels):
        raise ValueError('more lists than configurations')
    groups = []
    for _ in range(n):
        start = a
        a, key = cstring(b, a)
        config = labels[key]
        a, length = count(b, a)
        if length:
            a, repeat = count(b, a)
            if length != repeat:
                raise ValueError('different row counts')
        values = []
        for _ in range(length):
            p = a
            ident = u32(b, a)
            a += 4
            if text:
                a, value = cstring(b, a)
            else:
                value = u32(b, a)
                a += 4
            values.append((p, a, ident, value))
        groups.append((start, a, config, values))
    return a, groups


def tail(b, start, labels):
    a, names = rows(b, start + 12, labels, True)
    middle = a
    a, states = rows(b, a, labels, False)
    word = a
    a += 4
    groups = []
    for width in (4, 8, 4, 4):
        p = a
        a, n = count(b, a)
        a, found = attach_group(b, a, n, labels, width)
        if len(found) != n:
            raise ValueError('short configuration list')
        groups.append([p, a, [r[:-1] for r in found]])
    if a != len(b):
        raise ValueError('tail leaves bytes')
    return middle, word, names, states, groups


def rejects(b, start, labels):
    try:
        tail(b, start, labels)
    except CLOSED:
        return True
    return False


def main(root, maps, prior, dest):
    location = {(r[0], r[1]): (r[10], len(r[-3]) == 6 and r[-2] == r[-1])
                for r in json.loads(gzip.decompress(prior.read_bytes()))}
    by_code = defaultdict(Counter)
    bounds = []
    state_values = Counter()
    for f in inputs(root, maps):
        streams = {s['type']: s for s in f['streams']}
        s = streams.get('SwDocContentMgrInfo')
        if not s:
            continue
        sha, code = f['sha'], f['version']
        sid, b = s['id'], s['data']
        start, was_closed = location[sha, sid]
        entries, _ = headers(streams['CMgrHdr2']['data'], code)
        labels = {r[6]: r[4] for r in entries}
        keywords = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        xml_rows = [(int(x.get('id')), x.get('Name')) for x in xml(keywords)
                    if x.get('id') and x.get('Name')]
        dictionary = set(xml_rows)
        known_names = {n for _, n in xml_rows}
        mid, word, names, states, rest = tail(b, start, labels)
        c = by_code[code]
        c['streams'] += 1
        c['newEndMatches'] += not was_closed
        c['fullStreamBytes'] += len(b)
        c['tailBytes'] += len(b) - start
        c['shiftedStartRejects'] += rejects(b, start + 2, labels)
        c['truncatedEndRejects'] += rejects(b[:-1], start, labels)
        c['configGroups'] += len(names)
        c['zeroLengthNameGroups'] += sum(not r[-1] for r in names)
        c['zeroLengthValueGroups'] += sum(not r[-1] for r in states)
        c['identicalOrderedRows'] += [(r[2], [x[2] for x in r[-1]]) for r in names] == [
            (r[2], [x[2] for x in r[-1]]) for r in states]
        c['nameRows'] += sum(len(r[-1]) for r in names)
        c['valueRows'] += sum(len(r[-1]) for r in states)
        name_bounds = []
        for a, z, config, vals in names:
            w = []
            for p, q, ident, n in vals:
                exact = (ident, n) in dictionary
                c['nameInKeywords'] += n in known_names
                c['idAndNameInKeywords'] += exact
                c['idOneGreaterInKeywords'] += (ident + 1, n) in dictionary
                w.append([p, q, ident, n in known_names, exact])
            name_bounds.append([a, z, config, w])
        for *_, vals in states:
            state_values.update(row[-1] for row in vals)
        bounds.append([sha, sid, code, start, mid, word, name_bounds, states, rest, len(b)])
    total = Counter()
    for c in by_code.values():
        total.update(c)
    raw = json.dumps(sorted(bounds), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=by_code, valueWords=state_values,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
