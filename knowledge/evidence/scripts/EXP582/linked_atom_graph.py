"""EXP-582. Read the linked-atom graph in CMgr and check its saved reachability."""
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 191, 203, 330)]
from arrays import u16, u32
from external_document_spans import declaration
from feature_nodes import inputs, xml

CLASS = declaration('moLinkedAtomIdNode_c')
PATTERN = re.compile(re.escape(CLASS))
ERRORS = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)
LINKS = ('incoming', 'outgoing', 'ancestors', 'descendants')


def counted(b, p, count_width, record_width):
    get_count = u16 if count_width == 2 else u32
    n = get_count(b, p)
    first = p + count_width
    end = first + record_width*n
    if n > 4096 or end > len(b):
        raise ValueError('list outside stream')
    return n, first, end


def feature_lists(b, p):
    groups, fields = [], []
    for name in ('first', 'second'):
        n, a, z = counted(b, p, 2, 4)
        groups.append(tuple(x for x, in struct.iter_unpack('<I', b[a:z])))
        fields.append([p, a, name+'FeatureCount'])
        if n:
            fields.append([a, z, name+'FeatureIds'])
        p = z
    return p, groups, fields


def atom_lists(b, p):
    groups, fields = [], []
    for name in LINKS:
        n, a, z = counted(b, p, 4, 6)
        rr = list(struct.iter_unpack('<IH', b[a:z]))
        if any(k == 0 or w != 0 for k, w in rr):
            raise ValueError('atom key or trailing word')
        groups.append(tuple(k for k, _ in rr))
        fields.append([p, a, name+'Count'])
        for q in range(a, z, 6):
            fields.extend([[q, q+4, name+'AtomKey'], [q+4, q+6, 'atomLinkWordUnknown']])
        p = z
    return p, groups, fields


def rows(b, first, limit=None):
    p = first - 8
    n = u32(b, p) if limit is None else limit
    if not 1 <= n <= 4096:
        raise ValueError('atom count')
    fields = [[p, p+4, 'atomGraphCount']]
    p += 4
    tag = None
    out = []
    for j in range(n):
        a = p
        key = u32(b, p)
        p += 4
        if j == 0:
            if b[p:p+len(CLASS)] != CLASS:
                raise ValueError('first atom class')
            p += len(CLASS)
        else:
            word = u16(b, p)
            if not 0x8000 <= word < 65535 or tag is not None and word != tag:
                raise ValueError('short atom class')
            tag = word
            p += 2
        repeat = u32(b, p)
        if not 0 < key <= 65535 or key != repeat or out and key <= out[-1][0]:
            raise ValueError('atom key')
        fields.extend([[a, a+4, 'atomTableKey'],
                       [a+4, p, 'atomClass' if not j else 'atomClassTag'],
                       [p, p+4, 'atomBodyKey']])
        p, features, refs = feature_lists(b, p+4)
        z, adjacency, ind = atom_lists(b, p)
        out.append((key, features, adjacency, p, z))
        fields.extend(refs)
        fields.extend(ind)
        p = z
    return out, fields, p


def closure(graph, key):
    seen, remaining = set(), set(graph[key])
    while remaining:
        k = remaining.pop()
        if k not in seen:
            seen.add(k)
            remaining.update(graph[k] - seen)
    return seen


def verify_graph(rs, counts):
    keys = {k for k, *_ in rs}
    incoming = {k: set(links[0]) for k, _, links, _, _ in rs}
    outgoing = {k: set(links[1]) for k, _, links, _, _ in rs}
    expected = {(k, v) for k in keys for v in outgoing[k]}
    reverse = {(v, k) for k in keys for v in incoming[k]}
    if any(not set(rr) <= keys or len(set(rr)) != len(rr) or tuple(sorted(rr)) != rr
           for _, _, all_links, _, _ in rs for rr in all_links):
        raise ValueError('atom link outside table, duplicate, or out of order')
    counts['directEdges'] += len(expected)
    counts['reversedDirectEdges'] += len(expected & reverse)
    if expected != reverse:
        raise ValueError('direct graph not reciprocal')
    for k, _, (_, _, before, after), _, _ in rs:
        ancestors, descendants = closure(incoming, k), closure(outgoing, k)
        counts['ancestorEntries'] += len(ancestors)
        counts['descendantEntries'] += len(descendants)
        counts['nonemptyClosures'] += bool(ancestors or descendants)
        counts['closureDifferentFromDirect'] += ancestors != incoming[k] or descendants != outgoing[k]
        counts['reverseClosureMatchesNonempty'] += bool(ancestors or descendants) and ancestors == set(after) and descendants == set(before)
        counts['closureMatches'] += ancestors == set(before) and descendants == set(after)
        counts['cyclicAtoms'] += k in ancestors or k in descendants
        if k in ancestors or k in descendants or ancestors != set(before) or descendants != set(after):
            raise ValueError('saved reachability differs')


def main(root, maps, target):
    totals = Counter()
    codes = defaultdict(Counter)
    output = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        kw = next((s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB')), None)
        features = {}
        if kw:
            try:
                features = {int(x.get('id')): x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
            except ERRORS:
                pass
        for s in f['streams']:
            if s['type'] != 'CMgr':
                continue
            b = s['data']
            for m in PATTERN.finditer(b):
                c = Counter(tables=1)
                try:
                    rs, fields, p = rows(b, m.start())
                    verify_graph(rs, c)
                except ERRORS:
                    totals['unclosedTables'] += 1
                    codes[code]['unclosedTables'] += 1
                    continue
                c['closedTables'] += 1
                c['atoms'] += len(rs)
                c['bytes'] += p-(m.start()-8)
                c['leadingWordZero'] += m.start() >= 12 and u32(b, m.start()-12) == 0
                c['terminatingWordZero'] += p+4 <= len(b) and u32(b, p) == 0
                for key, (first, second), _, a, z in rs:
                    c['keyEqualsFeatureId'] += key in features
                    for n, ids in (('first', first), ('second', second)):
                        c[n+'FeatureIds'] += len(ids)
                        c[n+'FeatureIdsInKeywords'] += sum(v in features for v in ids)
                        c[n+'FeatureListsEmpty'] += not ids
                    for sh in (-2, 2):
                        try:
                            end, _, _ = atom_lists(b, a+sh)
                        except ERRORS:
                            continue
                        c[f'linksAt{sh}'] += end == z
                i = s['id']
                output.append([sha, i, fields])
                totals.update(c)
                codes[code].update(c)
    result = json.dumps(sorted(output), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(result))
    print(json.dumps(dict(counts=totals, byCode=codes, rangesSHA256=hashlib.sha256(result).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
