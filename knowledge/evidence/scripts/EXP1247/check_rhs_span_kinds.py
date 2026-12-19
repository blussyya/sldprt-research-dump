"""Classify compiled RHS reference span kinds without using reference spelling."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import struct
import sys

E = Path(sys.argv[1]).resolve() / "knowledge/evidence/scripts"
sys.path.insert(0,str(E / "EXP1219"))
from read_compiled_reference_operands import candidates, declare, net, original, short, string, u16

G = declare("moRelGlobalVar_c")
GW = declare("moGlobalVarRefWrapper_c")
GC = declare("moCompGlobalVar_c")
P = declare("moRelFileProperty_c")
PW = declare("moCustomPropRefWrapper_c")
PC = declare("moCompCustomProperty_c")


def index(number, name, mode):
    result = defaultdict(list)
    with lzma.open(E / f"EXP{number}" / f"{mode}-{name}.json.xz", "rt") as f:
        for row in json.load(f)["rows"]:
            result[row["file"], row["stream"]].append(row)
    return result


def check(mode, fixtures):
    A = index(1225, "bounded-equations", mode)
    Q = index(1219, "compiled-refs", mode)
    L = index(1239, "lhs", mode)
    C = Counter()
    output = []
    for h, version, stream, b, _, _ in fixtures:
        names = defaultdict(list)
        global_heads = set()
        for l in L[h, stream]:
            if l["kind"] != "global":
                continue
            name = string(b, l["text"])[1].strip('"')
            names[name].append(l)
            if l["layout"] == "short":
                global_heads.add(struct.unpack_from("<H", b, l["tag"])[0])
        found = {}
        for r in A[h, stream]:
            found[r["tag"]] = r["text"], r["end"], "reference"
            found.update({a: (x,z,k) for _,a,x,z,k in r["followingTokens"]})
        for r in Q[h, stream]:
            found.update({q["tag"]: (q["text"],q["end"],"reference")
                          for q in r["spans"] if q["kind"] in ("dimension","property")})
        for a, (x,z,k) in sorted(found.items()):
            bridge, lo, hi, kind = struct.unpack_from("<4I", b, z)
            if k != "reference":
                C[k, bridge, kind] += 1
                continue
            if kind not in (0,1,7):
                C["unclassified", bridge, kind] += 1
                continue
            label = ("literalGlobal" if b.startswith(G,a) else
                     "literalProperty" if b.startswith(P,a) else
                     "sameStreamGlobalTag" if u16(b,a) in global_heads else "otherShort")
            hits = [p for p in candidates(b,a,len(b),version) if p[2] == x and p[3] == z]
            if len(hits) != 1:
                C["noDirectBody", bridge, kind, label] += 1
                continue
            _, body, _, _, _, _, _, scope_at, scope_end = hits[0]
            if scope_at is None:
                C["directDimension", bridge, kind] += 1
                continue
            token = string(b,x)[1].strip('"')
            scope = string(b,scope_at)[1].strip('"')
            ty = ("same" if scope == token else
                  "filePath" if any(v in scope.lower() for v in ("\\","/",".sldprt")) else
                  "containsAt" if "@" in scope else "some" if scope else "empty")
            C["directGlobalOrProperty", bridge, kind, label, ty, bool(names[token])] += 1
            result = dict(file=h[:8], code=version, stream=stream, tag=a, end=z,
                          bridge=bridge, kind=kind, sourceClass=label, firstText=scope_at,
                          firstEnd=scope_end, finalText=x, firstTextRole=ty,
                          localLhsWitnesses=len(names[token]))
            if kind == 1:
                joined = [u for u in L[h,stream] if u["kind"]=="global" and u["layout"]=="short"
                          and struct.unpack_from("<3H", b, u["tag"])[:2]
                          == struct.unpack_from("<3H", b, a)[:2]
                          and b[u["wrapper"]:u["following"]] == b[body+2:body+6]]
                C["sameStreamGlobalAllThreeTags", bool(joined)] += 1
                same_bodies = [u for u in names[token] if b[u["following"]:u["text"]] == b[body+6:scope_at]]
                C["sameLocalGlobalBodyBeforeFirstText", bool(same_bodies)] += 1
                result.update(exactGlobalTagTriple=len(joined), exactGlobalPreTextBody=len(same_bodies))
            if label == "literalProperty":
                result["literalWrapperAndComponent"] = (
                    b.startswith(PW, body+2) and b.startswith(PC, body+2+len(PW)))
                C["literalPropertyWrapperAndComponent",bool(result["literalWrapperAndComponent"])] += 1
            output.append(result)
    return dict(counts=[[list(k),v] for k,v in sorted(C.items(),key=lambda kv:repr(kv[0]))],
                rows=sorted(output,key=lambda r:(r["file"],r["stream"],r["tag"])))


if __name__ == "__main__":
    mode = sys.argv[2]
    if mode == "original":
        result = check(mode, original(*map(Path,sys.argv[3:5])))
    else:
        with open(sys.argv[3]) as fp:
            result = check(mode, net(fp))
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
