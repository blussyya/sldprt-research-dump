"""Bind verified compact CMgr lists to their preceding configuration rows."""
from collections import defaultdict
import json
from pathlib import Path
import struct
import sys

root,maps,S,report=map(Path,sys.argv[1:])
S=S.resolve()
sys.path[:0]=[str(S/'EXP183'),str(S/'EXP191')]
from arrays import inputs
from manager import manager

W=defaultdict(list)
for r in json.load(report.open())['rows']:
    if 'start'in r:
        W[r['file'],r['stream']].append(r)
out=[]
for f in inputs(root,maps):
    for s in f['streams']:
        group=W.pop((f['sha'],s['id']),None)
        if not group:
            continue
        try:configs=manager(s['data'])
        except(AssertionError,ValueError,UnicodeError,struct.error,IndexError):configs=[]
        for r in group:
            owner=[v for v in configs if v[0]<r['start']]
            cfg=owner[-1][3] if owner else None
            out.append(dict(file=r['file'],stream=r['stream'],code=r['code'],at=r['start'],graph=r['graph'],
                            config=cfg,allKeys=[p for p,q in r['rows']],extraKeys=r['extraKeys'],
                            secondKeys=[q for p,q in r['rows']if q]))
assert not W
print(json.dumps(out,indent=1))
