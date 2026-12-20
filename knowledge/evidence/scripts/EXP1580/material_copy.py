"""Check journal-tail appearance values against a typed Config-0 record."""
from collections import Counter
from pathlib import Path
import base64
import json
import math
import re
import struct
import sys

scripts, scope = map(Path, sys.argv[1:3])
mode = sys.argv[3]
sys.path.insert(0,str(scripts/"EXP191"))
from manager import string

def decl(name, schema=1):
    return struct.pack("<3H",65535,schema,len(name))+name.encode("ascii")

JOURNAL = decl("uoJournal_c",0)
MATERIAL = decl("PWMaterialProperties_c")
VISUAL = decl("moVisualProperties_c")
EMPTY = bytes.fromhex("fffeff00")
ONE = struct.pack("<I",1)
F64 = struct.Struct("<6d")
SHIFTS = (-4,-2,2,4)
BAD = (AssertionError,IndexError,UnicodeError,ValueError,struct.error)
gaps = {(h,i):(a,z) for g in json.loads(scope.read_text())
        if (g["left"],g["right"])==("definition.journalName","EOF")
        for h,i,c,a,z in g["rows"]}
C = Counter()
R = []
for line in sys.stdin:
    h,i,c,x,configs = json.loads(line)
    b = base64.b64decode(x)
    C["definitionStreams"] += 1
    if b.count(MATERIAL)!=1 or b.count(JOURNAL)!=1:
        continue
    C["literalMaterialsWithJournal"] += 1
    p = b.index(MATERIAL)
    m = p+len(MATERIAL)
    try:
        a,_ = string(b,b.index(JOURNAL)+len(JOURNAL))
    except BAD:
        C["journalRefused"] += 1
        continue
    if p<a or b[m:m+4]!=ONE:
        C["classShapeRefused"] += 1
        continue
    if mode=="original":
        assert gaps[h,i] == (a,len(b))
    named = [item for item in configs if item[1]==0 and item[2] is not None]
    if len(named)!=1:
        C["ordinaryConfigZeroRefused"] += 1
        continue
    j,_,y = named[0]
    cfg = base64.b64decode(y)
    if cfg.count(VISUAL)!=1:
        C["visualLiteralRefused"] += 1
        continue
    v = cfg.index(VISUAL)
    try:
        s,_ = string(cfg,v+len(VISUAL)+12)
        q,_ = string(cfg,s)
        values = F64.unpack_from(cfg,q)
    except BAD:
        C["visualPrefixRefused"] += 1
        continue
    if not all(math.isfinite(t) and 0<=t<=1 for t in values) or len(set(values))<3:
        C["visualNontrivialRefused"] += 1
        continue
    source = cfg[q:q+48]
    anchors = []
    copies = []
    for f in re.finditer(re.escape(EMPTY),b[m:]):
        k = m+f.start()+8
        if k+52>len(b) or b[k+48:k+52]!=bytes.fromhex("ffffff00") or b[k-4:k] not in (bytes(4),struct.pack("<I",3)):
            continue
        anchors.append(k)
        if b[k:k+48]==source:
            copies.append(k)
    C["comparable"] += 1
    C["framedCandidates"] += len(anchors)
    C["exactCopies"] += len(copies)
    hits = []
    for k in copies:
        h0 = sum(cfg[q+d:q+d+48]==b[k:k+48] for d in SHIFTS)
        h1 = sum(cfg[q:q+48]==b[k+d:k+d+48] for d in SHIFTS)
        C["shiftedSourceCopies"] += h0
        C["shiftedTargetCopies"] += h1
        hits.append(dict(at=k, end=k+48, shiftedSource=h0, shiftedTarget=h1))
    R.append(dict(file=h,stream=i,code=c,journalEnd=a,materialClass=[p,m],
                  sourceConfig=0,sourceStream=j,sourceVisualClass=v,
                  sourceValues=[q,q+48],candidateOffsets=anchors,copies=hits))
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda z:(z["file"],z["stream"]))),
                 sort_keys=True,separators=(",",":")))
