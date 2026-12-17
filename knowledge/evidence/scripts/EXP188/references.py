"""EXP-188. Read the archived tags and name of a sketch external reference."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183, 184)]
from arrays import arrays, inputs, u16, u32
from later import extra

NAME = re.compile(rb'\xff\xfe\xff')
MINUS = re.compile(rb'(?:\xc7\xcf\xff\xff){2,3}')


def tag(b, p, limit):
    begin = p
    word = u16(b, p)
    p += 2
    if word == 0xffff:
        schema, n = struct.unpack_from('<HH', b, p)
        p += 4
        assert schema == 1 and 0 < n < 100 and p+n <= limit
        name = b[p:p+n].decode('ascii')
        assert re.fullmatch('[A-Za-z][a-zA-Z_0-9]*', name)
        return p+n, [begin, p+n, 'declaration', name]
    if word == 0x7fff:
        word = u32(b, p)
        p += 4
        return p, [begin, p, 'wideClass' if word & 0x80000000 else 'wideReference',
                   word & 0x7fffffff]
    return p, [begin, p, 'class' if word & 0x8000 else 'reference', word & 0x7fff]


def archive(b, start, end):
    p = start
    tags = []
    for _ in range(4):
        p, data = tag(b, p, end)
        tags.append(data)
    assert p+2 <= end and u16(b, p) == 2
    if tags[0][2] == 'declaration':
        assert tags[0][3] == 'sgExtEnt_c'
    if tags[1][2] == 'declaration':
        assert tags[1][3] in ('moSketchExtRef_w', 'moTempAxisRef_w')
    name = []
    for hit in NAME.finditer(b, p+2, end):
        offset = hit.end()
        length = b[offset]
        if offset+1+length*2 == end:
            chars = b[offset+1:end].decode('utf-16le')
            name.append((hit.start(), chars))
    assert len(name) == 1
    name_at, chars = name[0]
    mark = list(MINUS.finditer(b, p+2, name_at))
    stamp = None
    if mark:
        m = mark[-1]
        assert m.end()+8 <= name_at and u32(b, m.end()) == 0
        stamp = [m.start(), m.end(), m.end()+4, (m.end()-m.start())//4, u32(b, m.end()+4)]
    return tags, p, name_at, chars, stamp


def report(root, maps):
    stats = Counter()
    by_code = defaultdict(Counter)
    version = Counter()
    types = Counter()
    seen = set()
    raw, fails = [], []
    for f in inputs(root, maps):
        d, code = f['sha'][:8], f['version']
        for stream in f['streams']:
            if stream['type'] != 'Config-N-ResolvedFeatures':
                continue
            b, i = stream['data'], stream['id']
            last = -1
            for a, z, pts, lines, arcs, _ in arrays(b, code):
                more = extra(b, z, code) if b[z:z+30] != bytes(30) else []
                for kind, start, _, _, tail, _ in pts+lines+arcs+more:
                    ptr = start+(45 if kind == 'p' else 43)
                    if not u16(b, ptr):
                        continue
                    assert ptr >= last
                    last = tail
                    stats['sampled'] += 1
                    try:
                        tags, p, name_at, name, stamp = archive(b, ptr, tail)
                    except (AssertionError, IndexError, ValueError, struct.error):
                        fails.append([d, code, i, a, ptr, tail])
                        continue
                    seen.add(d)
                    c = by_code[code]
                    c['references'] += 1
                    c['bytes'] += tail-ptr
                    c['tagBytes'] += p-ptr
                    c['suffixBytes'] += tail-name_at
                    c['nameEmpty'] += not name
                    c['nameNonASCII'] += bool(name) and not name.isascii()
                    c['versionAtSuffixMinus26'] += stamp is not None and stamp[2] == name_at-26
                    c['wrongComponentOffset'] += u16(b, ptr+8) != 2
                    for j, (_, _, status, value) in enumerate(tags):
                        if j == 1 and status == 'declaration':
                            c[value] += 1
                        c[status] += 1
                        if j == 2 and status == 'declaration':
                            types[value] += 1
                    if stamp:
                        m, e, vpos, n, value = stamp
                        c['run'+str(n)] += 1
                        c['trailerBytes'] += e+8-m
                        c['sameSaveCode'] += value == code
                        c['oldSaveCode'] += 0 < value < code
                        c['zeroSaveCode'] += value == 0
                        version[code, value] += 1
                    else:
                        c['withoutMarker'] += 1
                    raw.append([d, i, a, ptr, tail, tags, p, name_at, stamp])
    return dict(files=len(seen), stats=stats, byCode=by_code,
                version=[[c, v, n] for (c, v), n in sorted(version.items())],
                declaredTargets=types, failures=fails), raw


def main(root, maps, dest):
    r, raw = report(root, maps)
    data = json.dumps(raw, separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(data, mtime=0))
    print(json.dumps(dict(**r, rangesSHA256=hashlib.sha256(data).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
