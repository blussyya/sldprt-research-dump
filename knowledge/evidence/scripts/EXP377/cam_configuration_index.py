"""EXP-377. Read configuration links and object-number lists in CAMWorks."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP376'))
from cam_settings_tables import inputs, literal, wide

DATE = re.compile(r'\d{2}/\d{2}/\d{4}::\d{2}:\d{2}\Z')
INDEX_NAMES = ('MWFeatRecycleBin', 'MWActiveToolSet', 'MWToolStation', 'CWOperationRecycleBin',
               'MWConfigurationManager')
META_TAIL = struct.pack('<IIH', 0, 0xffffffff, 0)


def declaration(b, name, schema=1):
    tag = struct.pack('<3H', 0xffff, schema, len(name)) + name.encode('ascii')
    p = b.find(tag)
    return (p, p + len(tag)) if p >= 0 else None


def text(b, p):
    row = wide(b, p, len(b))
    if row is None:
        raise ValueError
    return row


def common(b, p):
    a = p + 8
    if not 0x8000 <= struct.unpack_from('<H', b, p)[0] < 0xffff:
        return
    if b[p + 2:a] != struct.pack('<3H', 0x8004, 0x8005, 0):
        return
    rows = []
    values = []

    def read(p0):
        q, value = text(b, p0)
        rows.append([p0, q])
        values.append(value)
        return q

    try:
        for _ in range(4):
            a = read(a)
        if any(v and not DATE.fullmatch(v) for v in values[2:4]):
            return
        if b[a + 4:a + 10] != bytes(6):
            return
        a = read(a + 10)
        if b[a:a + 10] != META_TAIL:
            return
        a = read(a + 10)
    except (ValueError, IndexError, struct.error):
        return
    return a, rows, values


def config(b, manager_body):
    m = common(b, manager_body)
    if m is None:
        return
    p, mr, mv = m
    if mv[5] != 'MWConfigurationManager' or b[p:p + 2] != b'\x01\0':
        return
    try:
        q, m_key = text(b, p + 2)
        if not m_key or b[q:q + 2] != b'\x01\0':
            return
        config_tag = q + 2
        cfg = literal(b, config_tag)
        if cfg is None or cfg[1] != 'MWConfiguration':
            return
        a, name = cfg
        current = common(b, a)
        if current is None:
            return
        r, cr, cv = current
        end, key = text(b, r)
        if b[end:end + 4] != bytes(4):
            return
        u, first = text(b, end + 4)
        v, second = text(b, u)
        if b[v:v + 4] != b'\x01\0\0\0':
            return
        next_tag = v + 4
        got = literal(b, next_tag)
        if not got or got[1] != 'MWPersistentId':
            return
    except (ValueError, IndexError, struct.error):
        return
    return [mr, [p + 2, q], config_tag, a, cr, [r, end], [end + 4, u], [u, v], next_tag,
            m_key == key, bool(first) and first == second, mv[1] == cv[1], mv[2:4] == cv[2:4]]


def index(b, body, count):
    p = body
    rows = []
    all_ids = []
    local, = struct.unpack_from('<H', b, body)
    if not 0x8000 <= local < 0xffff:
        return
    for j in range(count):
        width = 4 if j == 0 else 6
        u = p + width
        if b[p:u] != struct.pack('<' + 'H' * (width // 2), *((local,) * (width // 2 - 1)), 0x8005):
            return
        try:
            q, real = text(b, u)
        except ValueError:
            return
        if (j < len(INDEX_NAMES) and real != INDEX_NAMES[j]) or not real:
            return
        n, = struct.unpack_from('<I', b, q)
        a = q + 4
        z = a + 4 * n
        if not 0 <= n < 1024 or z + 4 > len(b):
            return
        footer, = struct.unpack_from('<I', b, z)
        if footer not in (0, n):
            return
        all_ids.extend(v[0] for v in struct.iter_unpack('<I', b[a:z]))
        rows.append([p, u, q, a, z, z + 4])
        p = z + 4
    decl = literal(b, p)
    if not decl or decl[1] != 'MWWorkpiece':
        return
    return rows, len(all_ids), all_ids == list(range(1, len(all_ids) + 1))


def main(fixtures, maps, out):
    c = Counter()
    ranges = []
    for f in inputs(fixtures, maps):
        for s in f['streams']:
            if s['type'] != 'GSSLMachineWorks':
                continue
            c['archives'] += 1
            b = s['data']
            m = declaration(b, 'MWConfigurationManager')
            i = declaration(b, 'MWObjectIndexer', schema=2)
            helper = declaration(b, 'MWObjectIndexerHelper', schema=2)
            m_row = None
            i_row = None
            if m:
                v = config(b, m[1])
                if v:
                    *m_row, same_key, same_pair, same_creator, same_dates = v
                    c['configHeaders'] += 1
                    c['sameKey'] += same_key
                    c['sameLastNamesWithinConfig'] += same_pair
                    c['sameCreator'] += same_creator
                    c['sameDates'] += same_dates
                    c['shiftedConfig'] += sum(config(b, m[1] + d) is not None for d in (-2, 2))
            if i and helper and i[0] - helper[1] == 4:
                h = helper[1]
                base, count = struct.unpack_from('<2H', b, h)
                q = index(b, i[1], count) if base == 0x8005 and 0 < count <= 64 else None
                if q:
                    i_row, n, dense = q
                    c['indexTables'] += 1
                    c['indexLists'] += len(i_row)
                    c['indexEntries'] += n
                    c['indexDenseFromOne'] += dense
                    c['indexExtended'] += len(i_row) > len(INDEX_NAMES)
                    c['indexFooterZeroWithNonempty'] += sum(z > a and b[z:e] == bytes(4) for _, _, _, a, z, e in i_row)
                    c['shiftedIndex'] += sum(index(b, i[1] + d, count) is not None for d in (-2, 2))
            if m_row or i_row:
                ranges.append([f['sha'], s['id'], f['version'], m, m_row, i, i_row, helper])
    raw = json.dumps(sorted(ranges), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=c, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
