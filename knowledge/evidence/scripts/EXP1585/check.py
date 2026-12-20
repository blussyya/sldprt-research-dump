"""Compare the final journal-tail f64 with independently typed density."""
from collections import Counter, defaultdict
from pathlib import Path
import base64
import json
import lzma
import math
import struct
import sys

S, G = map(Path,sys.argv[1:3])
mode = sys.argv[3]
sys.path.insert(0,str(S/"EXP191"))
from manager import string

def decl(name,schema=1):
    return struct.pack("<3H",65535,schema,len(name))+name.encode("ascii")

M = decl("moMaterial_c")
D = decl("moDensityParameter_c")
J = decl("uoJournal_c",0)
N = decl("uoModelData_c")
A = defaultdict(dict)
for h,i,c,_,_,_,ranges in json.load(lzma.open(S/"EXP1178"/(mode+"-config-material-ranges.json.xz")))["rows"]:
    found = {tag:(a,z) for a,z,tag in ranges}
    assert all(k in found for k in ("densityKgPerCubicMetre","densityClass","materialClass","modelDataClass"))
    if i not in A[h]:
        A[h][i] = (c,found)
    else:
        assert A[h][i] == (c,found)
G = {(h,i):(a,z) for group in json.loads(G.read_text())
     if (group["left"],group["right"])==("definition.journalName","EOF")
     for h,i,c,a,z in group["rows"]}
mass = defaultdict(list)
for row in json.load(lzma.open(S/"EXP1119"/(mode+"-mass-with-density.json.xz"))):
    if row["config"] == 0 and "densityAt" in row and row.get("copy"):
        mass[row["file"]].append(row)
C = Counter()
R = []
nonconstant = set()
code_matches = set()
for line in sys.stdin:
    h,i,c,b,configs = json.loads(line)
    b = base64.b64decode(b)
    C["definitionRead"] += 1
    if b.count(J) != 1:
        C["journalMissingOrRepeated"] += 1
        continue
    try:
        a,_ = string(b,b.index(J)+len(J))
    except (ValueError,AssertionError,IndexError,UnicodeError,struct.error):
        C["journalUnreadable"] += 1
        continue
    if a+8>len(b):
        C["tailTooShort"] += 1
        continue
    if mode=="original" and (h,i) not in G:
        C["outsideScopeRefused"] += 1
        continue
    if mode=="original":
        assert G[h,i] == (a,len(b))
    cfg = [(j,base64.b64decode(raw))for j,n,raw in configs if n==0 and raw is not None and j in A[h[:8]]]
    if len(cfg) != 1:
        C["noUniqueTypedConfigZero"] += 1
        continue
    j,raw = cfg[0]
    code,src=A[h[:8]][j]
    assert code==c
    f,z=src["densityKgPerCubicMetre"]
    ma,md=src["materialClass"]
    dp,de=src["densityClass"]
    ms,mz=src["modelDataClass"]
    assert raw[ma:md]==M and raw[dp:de]==D and raw[ms:mz]==N
    assert dp==md and z==f+8==ms-1 and raw[de:de+2]==bytes(2)
    p = len(b)-8
    q = raw[f:z]
    rho = struct.unpack("<d",q)[0]
    val = struct.unpack_from("<d",b,p)[0]
    assert math.isfinite(rho) and 0<rho<1e6
    exact = q==b[p:]
    nondefault = rho!=1000
    target_shifts = [d for d in (-4,-2,2,4) if a<=p+d<=len(b)-8 and b[p+d:p+d+8]==q]
    source_shifts = [d for d in (-4,-2,2,4) if raw[f+d:z+d]==b[p:]]
    C["compared"] += 1
    C["exactBits"] += exact
    C["nondefaultSources"] += nondefault
    C["exactNondefault"] += exact and nondefault
    C["sourceShiftControls"] += len(source_shifts)
    C["targetShiftControls"] += len(target_shifts)
    native = []
    for t in mass[h]:
        if (t.get("density") != rho or t.get("densityStream") != j or t.get("densityAt") != f
                or max(t.get("centroidResidual",1),t.get("volumeRelative",1),t.get("areaRelative",1),
                       t.get("massRelative",1))>1e-9):
            continue
        native.append([t["at"],t["massRelative"],t["volumeRelative"],t["centroidResidual"]])
    if exact and nondefault:
        assert not target_shifts and not source_shifts
        nonconstant.add(q)
        code_matches.add(c)
        C["nondefaultWithNativeMass"] += bool(native)
    R.append(dict(file=h,definitionStream=i,saveCode=c,journal=[a,len(b)],at=p,config=0,
                  densityStream=j,typedDensityAt=f,exactBits=exact,nondefault=nondefault,
                  terminalClass="1000" if val==1000 else "otherFinite" if math.isfinite(val) else "notFinite",
                  shiftedSourceMatches=source_shifts,shiftedTargetMatches=target_shifts,nativeMassChecks=native))
C["distinctPositiveNondefaultBitPatterns"]=len(nonconstant)
print(json.dumps(dict(counts=C,positiveSaveCodes=sorted(code_matches),
                      rows=sorted(R,key=lambda z:(z["file"],z["definitionStream"]))),
                 sort_keys=True,separators=(",",":")))
