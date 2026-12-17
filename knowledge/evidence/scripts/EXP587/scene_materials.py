"""EXP-587. Read the scene material slots and compare copies in DisplayLists."""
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
from feature_nodes import inputs
from manager import string

CUBE = declaration('swCubicalScene_c')
SCENE = declaration('pwSceneData_c')
CLASS = re.compile(rb'\xff\xff\x01\x00[\x04-\x50]\x00[a-zA-Z_][a-zA-Z0-9_]{3,80}')
ROLES = ('floor', 'ceiling', 'north', 'south', 'east', 'west')
WRAPPER_TAIL = bytes.fromhex('0100000000000040ffffffff00000000fffeff00000000000000000000000000')
ERRORS = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def wide(b, p):
    if not b.startswith(b'\xff\xfe\xff', p):
        raise ValueError('wide string')
    return string(b, p)


def longest(a, b):
    lo, hi = 0, min(len(a), len(b))+1
    while hi-lo > 1:
        n = (lo+hi)//2
        if a[:n] == b[:n]:
            lo = n
        else:
            hi = n
    return lo


def materials(b, start):
    p, path = wide(b, start)
    q, name = wide(b, p)
    h, short = wide(b, q)
    if not path.lower().endswith('.p2s') or not name:
        raise ValueError('scene resource')
    format_word, u, v, w, count = struct.unpack_from('<5I', b, h)
    if format_word not in (1, 2) or (u, v, w) != (0, 0, 0) or count != len(ROLES):
        raise ValueError('material header')
    spans = [[start, p, 'scenePath'], [p, q, 'sceneLabel'], [q, h, 'sceneOtherLabelUnknown'],
             [h, h+16, 'materialHeaderWordsUnknown'], [h+16, h+20, 'materialCount']]
    p = h+20
    for j, role in enumerate(ROLES):
        token = u32(b, p)
        a, resource = wide(b, p+4)
        z, label = wide(b, a)
        if token != j or label.rstrip('\0').casefold() != role or not resource.lower().endswith('.p2m'):
            raise ValueError('material slot')
        if z+16 > len(b):
            raise ValueError('slot outside stream')
        spans.extend([[p, p+4, 'materialSlot'], [p+4, a, 'materialPath'], [a, z, 'materialRole'],
                      [z, z+16, 'materialWordsUnknown']])
        p = z+16
    return spans, h, p, (path, name, short)


def scenes(b):
    for m in re.finditer(re.escape(SCENE), b):
        a, p = m.span()
        try:
            fields, h, z, identity = materials(b, p)
        except ERRORS:
            yield a, p, None
            continue
        nxt = CLASS.search(b, z)
        end = nxt.start() if nxt else len(b)
        yield a, p, (fields, h, z, identity, end)


def main(root, maps, target):
    totals = Counter()
    codes = defaultdict(Counter)
    out = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        originals = defaultdict(list)
        for s in f['streams']:
            if s['type'] != 'DisplayLists':
                continue
            for a, p, parsed in scenes(s['data']):
                if parsed:
                    originals[parsed[3]].append((s, a, p, parsed))
        for s in f['streams']:
            if s['type'] != 'CMgr':
                continue
            i, b = s['id'], s['data']
            c = Counter()
            for m in re.finditer(re.escape(CUBE), b):
                a, p = m.span()
                c['cubicalDeclarations'] += 1
                try:
                    z, name = wide(b, p+2)
                except ERRORS:
                    continue
                if not name or not b.startswith(WRAPPER_TAIL+SCENE, z):
                    continue
                c['cubicalWrappers'] += 1
                out.append([sha, i, [[a, p, 'cubicalClass'], [p, p+2, 'cubicalTag'],
                                     [p+2, z, 'cubicalName'], [z, z+32, 'cubicalTailUnknown']]])
            for a, p, parsed in scenes(b):
                c['sceneDeclarations'] += 1
                if not parsed:
                    continue
                fields, h, z, identity, end = parsed
                c['sceneMaterialsClosed'] += 1
                c['materialSlots'] += len(ROLES)
                for sh in (-2, 2):
                    try:
                        _, _, end_control, _ = materials(b, p+sh)
                    except ERRORS:
                        continue
                    c[f'materialsAt{sh}'] += end_control == z
                matches = originals.get(identity, ())
                c['sceneWithSameIdentityInDisplay'] += bool(matches)
                if len(matches) == 1:
                    display, a0, p0, (other_fields, h0, z0, _, end0) = matches[0]
                    bb = display['data']
                    size = longest(b[p:end], bb[p0:end0])
                    if p+size >= z and p0+size >= z0:
                        c['exactMaterialBlockCopies'] += 1
                        c['samePrefixBytes'] += size
                        c['commonSuffixAfterMaterials'] += size-(z-p)
                        c['partialCopyEnds'] += p+size < end and p0+size < end0
                        dfields = [[a0, p0, 'sceneClass'], *other_fields]
                        if p+size > z:
                            fields.append([z, p+size, 'copiedSceneTailUnknown'])
                            dfields.append([z0, p0+size, 'copiedSceneTailUnknown'])
                        for sh in (-2, 2):
                            c[f'copiedNumericAt{sh}'] += b[h+sh:z+sh] == bb[h0:z0]
                        out.append([sha, display['id'], dfields])
                out.append([sha, i, [[a, p, 'sceneClass'], *fields]])
            totals.update(c)
            codes[code].update(c)
    raw = json.dumps(sorted(out), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=totals, byCode=codes, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
