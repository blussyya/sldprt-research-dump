"""Check the counted parent table after the detailed CMgr atom graph."""
from collections import Counter
import json
import lzma
from pathlib import Path
import struct
import sys

from fixtures import inputs

root, maps, scripts, prior_path, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(scripts.resolve() / 'EXP582'))
from linked_atom_graph import PATTERN, rows, verify_graph, ERRORS


def following_pairs(data, off):
    if off + 4 > len(data):
        return
    count, = struct.unpack_from('<I', data, off)
    end = off + 4 + 8*count
    if not 0 < count <= 4096 or end > len(data):
        return
    pairs = list(struct.iter_unpack('<II', data[off+4:end]))
    if len({child for child, _ in pairs}) != count:
        return
    if not all(0 < child <= 65535 and 0 < parent <= 65535 and child != parent
               for child, parent in pairs):
        return
    return dict(pairs)


def contracted(pairs, detailed):
    edges = set()
    for child in detailed:
        atom = child
        seen = {atom}
        while atom in pairs:
            atom = pairs[atom]
            if atom in seen:
                break
            if atom in detailed:
                edges.add((atom, child))
                break
            seen.add(atom)
    return edges


with lzma.open(prior_path, 'rt') as fh:
    earlier = {(r['file'],r['stream'],r['graph']): set(map(tuple,r['links']))
               for r in json.load(fh)['rows'] if 'links' in r}
proof = []
counts = Counter()
for fixture in inputs(root, maps):
    for stream in fixture['streams']:
        if stream['type'] != 'CMgr':
            continue
        b = stream['data']
        for match in PATTERN.finditer(b):
            try:
                graph, _, end = rows(b, match.start())
                verify_graph(graph, Counter())
            except ERRORS:
                continue
            counts['checkedDetailedTables'] += 1
            start = end+12
            if b[end:start] != bytes(12) or not (pairs := following_pairs(b,start)):
                continue
            keys = {row[0] for row in graph}
            edges = {(parent,child) for parent,_,(_,out,_,_),_,_ in graph for child in out}
            direct = {(parent,child) for child,parent in pairs.items()}
            reduced = contracted(pairs, keys)
            stop = start+4+8*len(pairs)
            checked = bool(edges) and reduced == edges
            result = ('exact' if checked and direct==edges
                      else 'contracted' if checked else 'different' if edges else 'emptyControl')
            raw = set(pairs.items())
            prev = earlier.get((fixture['sha'],stream['id'],match.start()-8))
            relation = None
            if prev is not None:
                relation = ('same' if raw == prev else 'properSubset' if raw < prev
                            else 'properSuperset' if raw > prev else 'different')
                counts[f'earlier{relation}'] += 1
            proof.append(dict(file=fixture['sha'], stream=stream['id'], code=fixture['version'],
                              graphStart=match.start()-8, graphEnd=end,
                              start=start, end=stop, pairs=len(pairs), detailedEdges=len(edges),
                              result=result, missing=sorted(edges-reduced),
                              extra=sorted(reduced-edges), earlierRelation=relation))
            counts['bounded'] += 1
            counts['childSorted'] += sorted(pairs) == list(pairs)
            counts[result] += 1
            counts['checkedBytes'] += (stop-start) if checked else 0
            counts['earlierByteCopy'] += checked and b.find(b[start:stop],0,match.start()-8) >= 0
            for dx in (-4,-2,2,4):
                shifted = following_pairs(b,start+dx)
                counts[f'shift{dx:+}'] += bool(edges) and bool(shifted) and contracted(shifted,keys)==edges
proof.sort(key=lambda row:(row['file'],row['stream'],row['start']))
output.write_text(json.dumps(dict(counts=counts,rows=proof),separators=(',',':'))+'\n')
