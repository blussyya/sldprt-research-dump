"""Read literal drafting-standard classes before separately counted line tables."""
from collections import Counter
from pathlib import Path
import base64
import json
import re
import struct
import sys

scripts, scope = map(Path,sys.argv[1:3])
mode = sys.argv[3]
sys.path.insert(0,str(scripts/"EXP211"))
from definition import image_transform, line_table, font_table, LINE, MGR

BAD = (AssertionError,ValueError,IndexError,UnicodeError,struct.error)
NAME = re.compile(rb"\xff\xff\x01\x00([\x06-\x09])\x00(mo(?:ISO|ANSI|GB|DIN|JIS|BSI|GOST)_c)")
gaps = {(h,i):(a,z) for g in json.loads(scope.read_text())
        if g["left"]=="definition.transformScale" and g["right"] in ("definition.lineStyleCount","definition.classDeclaration")
        for h,i,c,a,z in g["rows"]}
C = Counter()
R = []
refused = []
for line in sys.stdin:
    h,i,c,x = json.loads(line)
    b = base64.b64decode(x)
    C["definitionStreams"] += 1
    if b.count(MGR)!=1 or b.count(LINE)>1:
        C["lineDeclRefused"] += 1
        continue
    manager_at = b.index(MGR)
    line_at = b.find(LINE)
    stop = line_at-4 if line_at >= 0 else manager_at
    choices = [m for m in NAME.finditer(b,0,manager_at)
               if len(m[2])==m[1][0] and m.end()==stop]
    try:
        transform,_,_ = image_transform(b,c,[])
        start = transform[-1] if transform else None
    except BAD:
        start = None
    if start is not None and not choices:
        C["missingLiteralAtTable"] += 1
        continue
    if len(choices)!=1:
        C["ambiguousClass"] += 1
        continue
    m = choices[0]
    if start is not None and not start <= m.start():
        C["literalBeforeRootEnd"] += 1
        continue
    try:
        styles = line_table(b,line_at,manager_at,[]) if line_at>=0 else {}
        font_end,n,fonts = font_table(b,manager_at,c,[])
    except BAD:
        refused.append([h,i,c,m.start(),m.end(),m[2].decode(),line_at,manager_at])
        C["typedLineReaderRefused"] += 1
        continue
    C["typedLineRegion"] += 1
    C["bothTables"] += bool(styles)
    C["withoutStyleTable"] += not styles
    C["unmatchedFontKeys"] += sum(k not in styles for k in fonts) if styles else 0
    shifted = sum(len(b[max(0,m.start()+d):m.end()+d])==len(m[0])
                  and NAME.fullmatch(b[max(0,m.start()+d):m.end()+d]) is not None
                  for d in (-4,-2,2,4))
    C["shiftedLiteralMatches"] += shifted
    outside = False
    if mode=="original" and (h,i) in gaps:
        a,z=gaps[h,i]
        outside = a<=m.start()<m.end()<=z
    name = m[2].decode()
    C["typed."+name] += 1
    C["outside."+name] += outside
    R.append(dict(file=h,stream=i,code=c,standardClass=name,at=m.start(),end=m.end(),
                  styles=len(styles),fontUses=len(fonts),fontEnd=font_end,
                  priorRootEnd=start,shifted=shifted,originalOutside=outside))
print(json.dumps(dict(counts=C,lineReaderRefusals=sorted(refused),rows=sorted(R,key=lambda z:(z["file"],z["stream"]))),
                 separators=(",",":"),sort_keys=True))
