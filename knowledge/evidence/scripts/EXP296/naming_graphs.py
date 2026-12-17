"""EXP-296. Read the textual naming trees in DisplayLists."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203)]
from feature_nodes import inputs, xml
from manager import string

MARK = bytes.fromhex('fffeff')
LEAD = 'mo'.encode('utf-16le')
CLASS = r'(?:mo|sg|su)[A-Za-z0-9_]+_c'
ROOT = re.compile(r'^mo[A-Za-z0-9_]+_c,')
VALID = re.compile(CLASS + '$')
TOKENS = re.compile(r'[A-Za-z_][A-Za-z0-9_]*|-?\d+|,|<|>')


def tree(tokens, i=0, depth=0):
    if depth > 100 or i >= len(tokens) or not VALID.fullmatch(tokens[i]):
        raise ValueError('class name expected')
    name = tokens[i]
    values = []
    i += 1
    while i < len(tokens) and tokens[i] == ',':
        i += 1
        if i == len(tokens):
            raise ValueError('field expected')
        if tokens[i] == '<':
            i, child = tree(tokens, i + 1, depth + 1)
            if i == len(tokens) or tokens[i] != '>':
                raise ValueError('closing bracket expected')
            values.append(child)
        else:
            values.append(int(tokens[i]))
        i += 1
    return i, (name, values)


def decode(s):
    lines = s.split(', \n')
    if lines[-1] or len(lines) == 1:
        raise ValueError('missing line terminator')
    records = []
    for line in lines[:-1]:
        t = line.replace('\n<', ',<')
        parts = TOKENS.findall(t)
        if ''.join(parts) != t:
            raise ValueError('unexpected character')
        end, value = tree(parts)
        if end != len(parts):
            raise ValueError('tokens remain')
        records.append(value)
    return records


def cstring_data(b, a):
    p = a + 3
    width = 1
    if b[p:p + 1] == b'\xff':
        p += 1
        width = 2
        if b[p:p + 2] == b'\xff\xff':
            p += 2
            width = 4
    return p + width


def main(root, maps, dest):
    by_code = defaultdict(Counter)
    classes = Counter()
    misses = Counter()
    rows = []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = by_code[code]
        c['parts'] += 1
        keys = next((s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB')), None)
        names = {int(v.get('id')) for v in xml(keys) if v.get('id') and v.get('Name')}
        for s in f['streams']:
            if s['type'] != 'DisplayLists':
                continue
            b = s['data']
            copies = Counter()
            for m in re.finditer(MARK, b):
                a = m.start()
                p = cstring_data(b, a)
                if not b.startswith(LEAD, p):
                    continue
                try:
                    z, text = string(b, a)
                except (ValueError, IndexError, UnicodeError, struct.error, AssertionError):
                    continue
                if not ROOT.match(text):
                    continue
                c['targets'] += 1
                try:
                    graph = decode(text)
                except ValueError:
                    c['rejected'] += 1
                    continue
                c['strings'] += 1
                c['bytes'] += z - a
                c['rows'] += len(graph)
                c['newlineChildSeparators'] += text.count('\n<')
                c['shiftedPrefixMatches'] += sum(b.startswith(MARK, a + x)
                                                for x in (-2, 2) if a + x >= 0)
                try:
                    decode(text.replace(',', ':', 1))
                except ValueError:
                    c['changedFirstSeparatorRejected'] += 1
                flat = [(node, 0) for node in reversed(graph)]
                total = hit = depth_high = 0
                while flat:
                    (name, args), depth = flat.pop()
                    depth_high = max(depth_high, depth)
                    classes[name] += 1
                    total += 1
                    c['nodes'] += 1
                    c['nestedNodes'] += depth > 0
                    if args and type(args[0]) is int:
                        ident = args[0]
                        hit += ident in names
                        c['firstIntegerChecked'] += 1
                        c['firstIntegerInKeywords'] += ident in names
                        c['firstIntegerPlusOneInKeywords'] += ident + 1 in names
                        c['firstIntegerMinusOneInKeywords'] += ident - 1 in names
                        if ident not in names:
                            misses[name] += 1
                            c['missingZeroId'] += ident == 0
                    children = [(x, depth + 1) for x in args if isinstance(x, tuple)]
                    flat.extend(reversed(children))
                copies[text] += 1
                rows.append([d, s['id'], code, a, p, z, len(graph), total, hit, depth_high])
            c['streamsWithTrees'] += bool(copies)
            c['copiesInSameStream'] += sum(n - 1 for n in copies.values())
    totals = Counter()
    for c in by_code.values():
        totals.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=totals, byCode=by_code, classes=classes, unmatchedByClass=misses,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
