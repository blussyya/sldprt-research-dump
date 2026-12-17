"""EXP-624. Verify literal class declarations at indexed feature heads."""
import argparse
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP203'))
from feature_nodes import candidates,features_tag,inputs,xml

TAG = re.compile(rb'\xff\xff([\x00-\x04])\x00([\x04-\x65])\x00([A-Za-z][A-Za-z0-9_]*)')
BAD = (AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)


def main(root,maps,out):
    stats = Counter()
    classes = Counter()
    roles = defaultdict(Counter)
    releases = defaultdict(Counter)
    verified_files = set()
    rows = []
    for f in inputs(root,maps):
        d,code = f['sha'][:8],f['version']
        pool = {s['type']:s for s in f['streams']}
        key = pool.get('KeyWords') or pool.get('KeyWords__ZLB')
        if key is None:
            continue
        known = {(int(e.get('id')),e.get('Name')):e.tag
                 for e in xml(key) if e.get('id') and e.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i = s['data'],s['id']
            try:
                nodes = {p:(q,k,known[k,n]) for p,q,k,n in candidates(b,features_tag(b)) if (k,n) in known}
            except BAD:
                continue
            if not nodes:
                continue
            stats['streamsWithIndexedNames'] += 1
            local = Counter()
            for m in TAG.finditer(b):
                a,p = m.span()
                schema, width = m[1][0],m[2][0]
                if width!=len(m[3]):
                    continue
                if p not in nodes:
                    stats['otherLiteralClassDeclarations'] += 1
                    continue
                name = m[3].decode()
                _,_,role = nodes[p]
                stats['literalDeclarationsAtIndexedNames'] += 1
                stats['shiftedIndexedNames'] += sum(p+h in nodes for h in (-2,2))
                classes[name] += 1
                local[name] += 1
                roles[name][role] += 1
                releases[code]['classDeclarations'] += 1
                releases[code]['classSchema'+str(schema)] += 1
                verified_files.add(d)
                ranges = [[a,a+2,'newClassTag'],[a+2,a+4,'classSchema'],
                          [a+4,a+6,'classNameBytes'],[a+6,p,'className']]
                rows.append([d,i,ranges])
            stats['classesDeclaredMoreThanOnceInStream'] += sum(v>1 for v in local.values())
    rows.sort(key=lambda r:(r[0],r[1],r[2][0][0]))
    raw = (json.dumps(rows,separators=(',',':'))+'\n').encode()
    if out:
        out.write_bytes(lzma.compress(raw))
    stats['differentClassNames'] = len(classes)
    stats['filesWithLiteralFeatureClasses'] = len(verified_files)
    print(json.dumps(dict(counts=stats,classCounts=classes,indexedRoles=roles,byRelease=releases,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    for k in ('root','maps'):
        ap.add_argument(k,type=Path)
    ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    main(a.root,a.maps,a.out)
