"""EXP-335. Check the context-chain form of a component vertex reference."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (203, 302, 312, 330)]
from feature_nodes import inputs
from vertex_wrapper_spans import WRAPPER, VERTEX, prefix
from external_document_spans import declaration, read_string

CHAIN_COMPONENT = declaration('moContextChainComponent_c')
REFERENCE_CHAIN = declaration('moReferenceChain_c')
FEATURE_LIST = declaration('moExtFeatureList_c')
EXTERNAL_FEATURE = declaration('moExtFeature_c')


def u16(b, p):
    return struct.unpack_from('<H', b, p)[0]


def initial(b, a, code):
    p = a + len(CHAIN_COMPONENT)
    if u16(b, p) != 2 or not b.startswith(REFERENCE_CHAIN, p + 2):
        return None
    start = p
    p += 2 + len(REFERENCE_CHAIN)
    links = u16(b, p)
    if not b.startswith(FEATURE_LIST, p + 2):
        return None
    p += 2 + len(FEATURE_LIST)
    width = 2 if code < 4700 else 4
    n = int.from_bytes(b[p:p + width], 'little')
    p += width
    if not b.startswith(EXTERNAL_FEATURE, p):
        return None
    return start, p + len(EXTERNAL_FEATURE), links, n


def vertex(b, p):
    at = p
    handles = []
    previous = None
    for _ in range(2):
        t = u16(b, p)
        if not 0x8000 <= t < 0xffff or (previous is not None and t != previous):
            return None
        previous = t
        z, name = read_string(b, p + 2)
        if not name:
            return None
        handles.append([p, p + 2, z])
        p = z
    if struct.unpack_from('<BH', b, p) != (3, 0):
        return None
    p += 7
    strings = []
    for _ in range(3):
        z, v = read_string(b, p)
        if v:
            return None
        strings.append([p, z])
        p = z
    z, v = read_string(b, p + 1)
    if v:
        return None
    strings.append([p + 1, z])
    w, feature = read_string(b, z + 11)
    if not feature:
        return None
    strings.append([z + 11, w])
    q, config = read_string(b, w + 10)
    strings.append([w + 10, q])
    end = q + 95
    if not b.startswith(VERTEX, end) or not prefix(b, end + len(VERTEX)):
        return None
    return at, handles, strings, end, end + len(VERTEX) + 38


def main(root, maps, dest):
    c = defaultdict(Counter)
    rows = []
    signatures = set()
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        counter = c[code]
        for s in f['streams']:
            if s['type'] not in ('Config-N', 'Config-N-ResolvedFeatures'):
                continue
            b = s['data']
            for hit in re.finditer(re.escape(CHAIN_COMPONENT), b):
                a = hit.start()
                counter['literalChains'] += 1
                header = initial(b, a, code)
                if header is None:
                    continue
                counter['readFirstFeature'] += 1
                start, p, count, features = header
                args = [('headers', start, p, count, features)]
                outer = a - len(WRAPPER)
                if outer >= 0 and b[outer:a] == WRAPPER:
                    counter['vertexParents'] += 1
                    if count == features == 1:
                        try:
                            result = vertex(b, p)
                        except (AssertionError, IndexError, UnicodeError, ValueError, struct.error):
                            result = None
                        if result is not None:
                            counter['closedVertexPrefixes'] += 1
                            _, _, _, vtag, end = result
                            counter['shiftedVertexDeclaration'] += sum(b.startswith(VERTEX, vtag + j)
                                                                      for j in (-2, 2))
                            signatures.add(hashlib.sha256(b[a:end]).digest())
                            args.append(('vertex', *result))
                rows.append([d, s['id'], code, a, args])
    total = Counter()
    for n in c.values():
        total.update(n)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=c, distinctClosedChainBodies=len(signatures),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
