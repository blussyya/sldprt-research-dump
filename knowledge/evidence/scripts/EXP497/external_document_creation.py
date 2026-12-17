"""EXP-497. Compare external-document heading words with Features XML."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
import lzma
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 188, 203, 330)]
from arrays import inputs, u32
from external_document_spans import EXTERNAL, read
from feature_nodes import xml
from references import tag


def normalize(value):
    return value.replace('\\', '/').casefold()


def dataset(indexed, alternate):
    selected = defaultdict(list)
    for d, i, code, family, a, z, h, _, _, donor, _, _, _ in indexed:
        selected[d, i].append((a, z, h, donor, 'indexed'))
    for d, i, code, family, (donor, _), a, z, h, *_ in alternate:
        selected[d[:8], i].append((a, z, h, donor, 'alternate'))
    return selected


def heading(b, at, code):
    handles, strings, h, _, conf, z, _ = read(b, at, code)
    x = handles[0][0]
    _, ref = tag(b, x, len(b))
    first = strings[0] if len(handles[0]) == 3 else None
    return h, z, first, ref


def main(root, maps, indexed_path, alternate_path):
    indexed = json.loads(lzma.decompress(indexed_path.read_bytes()))['ranges']
    alternate = json.loads(lzma.decompress(alternate_path.read_bytes()))['ranges']
    selected = dataset(indexed, alternate)
    nsri = {}
    for d, i, code, a, p, z, *tail in json.loads(gzip.decompress(
            (BASE/'EXP292/ranges.json.gz').read_bytes())):
        nsri[d[:8], i, a] = (p, z)
    checks = defaultdict(Counter)
    match_offsets, nsri_rows = [], []
    files_with_matchers = defaultdict(set)
    for f in inputs(root, maps):
        d, code = f['sha'][:8], f['version']
        streams = {s['type']: s for s in f['streams']}
        features = streams.get('Features', streams.get('Features__ZLB'))
        by_path, by_basename = defaultdict(set), defaultdict(set)
        all_times = set()
        for e in xml(features):
            if e.tag.rsplit('}',1)[-1] != 'swFile' or not e.get('swCreationTime'):
                continue
            val = int(e.get('swCreationTime'))
            all_times.add(val)
            for name in ('swPath','swImportedPath'):
                raw = e.get(name)
                if raw:
                    norm = normalize(raw)
                    by_path[norm].add(val)
                    by_basename[norm.rsplit('/',1)[-1]].add(val)
        for s in f['streams']:
            if s['type'] not in ('Config-N','Config-N-ResolvedFeatures'):
                continue
            b, i = s['data'], s['id']
            if code < 4400:
                continue
            declarations = {}
            inferred_path_ref = {}
            for m in re.finditer(re.escape(EXTERNAL), b):
                a, p = m.span()
                try:
                    h, z, path, ref = heading(b, p, code)
                    handles, *_ = read(b, p, code)
                    _, next_ref = tag(b, handles[1][0], len(b))
                except (AssertionError, ValueError, IndexError, UnicodeError, struct.error):
                    continue
                declarations[a] = (a, z, h, a, 'declaration', path)
                if ref[2]=='declaration' and next_ref[2]=='class':
                    inferred_path_ref[a] = next_ref[3]+1
            events = list(declarations.values())
            for a, z, h, donor, source in selected.get((d,i), []):
                h0, z0, path, ref = heading(b, a+2, code)
                assert h==h0 and z==z0
                if path is None and ref[2]=='reference' and inferred_path_ref.get(donor)==ref[3]:
                    path = declarations[donor][-1]
                events.append((a,z,h,donor,source,path))
            if not events:
                continue
            for a,z,h,donor,source,path in events:
                g=checks[source]
                g['records'] += 1
                loc = h+3
                word = u32(b, loc)
                match = word in all_times
                if all_times:
                    g['withXmlFileTimes'] += 1
                    g['matchAnyFileTime'] += match
                    g['shiftedWordMatches'] += sum(u32(b, loc+off) in all_times for off in (-2,-1,1,2))
                if path:
                    g['withPathHandle'] += 1
                    p = normalize(path)
                    exact = by_path.get(p)
                    same_name = by_basename.get(p.rsplit('/',1)[-1])
                    g['pathInXml'] += bool(exact)
                    g['pathAndTimeMatch'] += bool(exact and word in exact)
                    g['basenameInXml'] += bool(same_name)
                    g['basenameAndTimeMatch'] += bool(same_name and word in same_name)
                if match:
                    files_with_matchers[source].add(d)
                    match_offsets.append([d, i, code, loc, loc+4, s['type'], source])
                if (values := nsri.get((d,i,loc))):
                    key_start, key_stop = values
                    assert z == key_stop
                    nsri_rows.append([d,i,code,loc,z,key_start,source,match])
    print(json.dumps(dict(counts=checks,
                          filesWithMatch={k:len(v) for k,v in files_with_matchers.items()},
                          nsriMatches=sorted(nsri_rows), matches=sorted(match_offsets)),
                     indent=2, sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:5]))
