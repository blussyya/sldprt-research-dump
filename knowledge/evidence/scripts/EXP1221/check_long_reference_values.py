"""Read independently witnessed values without assigning the long operand width."""
from collections import Counter
from math import isfinite
from pathlib import Path
import json
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(S/"EXP1219"))
from read_compiled_reference_operands import (
    LHS, NUMBER, OP, OPERATORS, TOKEN, VALUE, candidates, declare, label_comparison,
    net, original, short, string, typed_text, u16, witness,
)

HANDLE=declare("moFeatureDimHandle_c")
SKETCH=declare("moSkDimHandleValG2_c")
PARALLEL=declare("ParallelPlaneDistanceDim_c")
LENGTH=declare("moLengthParameter_c")
DISTANCES={11000:94,12000:102}
SHIFTS=(-4,-2,2,4)


def f64(b,p):
    return struct.unpack_from("<d",b,p)[0]


def value_bits(b, p):
    return b[p:p+8]


def find_inner_parallel(b, p, stop, code, name):
    if not b.startswith(HANDLE,p+14) or code not in DISTANCES:
        return None
    body=p+14+len(HANDLE)
    outer=body+DISTANCES[code]
    if not b.startswith(PARALLEL,outer) or b[outer-3:outer]!=bytes(3):
        return None
    a=outer+len(PARALLEL)
    mode=struct.unpack_from("<I",b,a)[0]
    if mode!=2:
        return None
    k=a+4
    if b.startswith(LENGTH,k):
        k+=len(LENGTH)
    elif short(b,k):
        k+=2
    else:
        return None
    q=typed_text(b,k,stop,b"\x00invalidArchiveTag")
    if not q or q[3]!=name.split("@",1)[0] or q[2]+30>stop:
        return None
    scalar=q[2]+22
    if value_bits(b,scalar)!=value_bits(b,p+6):
        return None
    return dict(handle=p+14,body=body,parallel=outer,mode=a,parameterTag=a+4,
                nameTag=k,name=q[1],nameEnd=q[2],scalar=scalar,width=outer-body,
                scalarShiftHits=sum(value_bits(b,scalar+j)==value_bits(b,p+6) for j in SHIFTS))


def check_long(streams,known,W):
    R={(r["file"],r["stream"],r["relation"]):r for r in known["rows"]}
    counts=Counter()
    rows=[]
    for h,code,i,b,relations,_ in streams:
        words,cfg,active,pmi=W.get(h,({}, {}, None, {}))
        for j,(record,start,end,_) in enumerate(relations):
            r=R.get((h,i,record))
            if r is None:
                continue
            e,expression=string(b,start)
            assert e==end
            tokens=TOKEN.findall(expression[LHS.match(expression).end()-1:])
            prev=r["operator"][-1]
            stop=relations[j+1][0] if j+1<len(relations) else len(b)
            for v in tokens[1:]:
                if prev+16>stop or struct.unpack_from("<I",b,prev)[0]!=8:
                    break
                at=prev+16
                if NUMBER.match(v) or v in OPERATORS:
                    q=typed_text(b,at,stop,VALUE if NUMBER.match(v) else OP)
                    if not q or q[3]!=v:
                        break
                    prev=q[2]
                    continue
                label=v.strip('"')
                opts=[q for q in candidates(b,at,stop,code) if q[4].strip('"')==label]
                if len(opts)==1:
                    prev=opts[0][3]
                    continue
                counts["stoppedReferences"]+=1
                p=at+2
                inner=b""
                for expected in (HANDLE,SKETCH):
                    if b.startswith(expected,p+14):
                        inner=expected[6:]
                        break
                if ("@" not in label or not short(b,at) or b[p:p+4]!=bytes(4)
                    or not short(b,p+4) or not (inner or short(b,p+14))):
                    counts["noLongDimensionHeader"]+=1
                    break
                x=f64(b,p+6)
                if not isfinite(x):
                    counts["nonFinite"]+=1
                    break
                values=pmi.get(label,()) if cfg.get(i)==active and active is not None else ()
                pairs=tuple(values) if len(values)==1 else ()

                def agrees(q):
                    precise=bool(pairs) and struct.pack("<d",pairs[0][1])==value_bits(b,q)
                    rounded=label_comparison(f64(b,q),words.get(label,()))
                    return precise, bool(rounded and rounded[0]), (rounded[1] if rounded else None)

                precise,rounded,units=agrees(p+6)
                if not (precise or rounded):
                    counts["noIndependentValue"]+=1
                    break
                controls=sum(any(agrees(p+6+s)[:2]) for s in SHIFTS)
                nested=find_inner_parallel(b,p,stop,code,label)
                rows.append(dict(file=h,stream=i,code=code,record=record,tag=at,prefix=prev,body=p,
                                 value=p+6,pmiExact=bool(precise),keyword=bool(rounded),unit=units,
                                 literalHandle=inner.decode("ascii") if inner else None,
                                 literalHandleEnd=p+20+len(inner) if inner else None,
                                 scalarShiftHits=controls,nested=nested))
                counts["valueConfirmed"]+=1
                counts["pmi"]+=bool(precise)
                counts["keyword"]+=bool(rounded)
                counts["scalarShiftHits"]+=controls
                counts["typedNestedParallel"]+=nested is not None
                break  # A value witness does not supply the byte offset of the next token.
    return dict(counts=counts,rows=sorted(rows,key=lambda r:(r["file"],r["stream"],r["tag"])))


if __name__=="__main__":
    mode=sys.argv[1]
    prior=json.loads(Path(sys.argv[2]).read_text())[mode]
    dest,root,maps=map(Path,sys.argv[3:6])
    W=witness(root,maps,{r["file"] for r in prior["rows"]})
    if mode=="original":
        result=check_long(original(root,maps),prior,W)
    else:
        with open(sys.argv[6],encoding="utf-8") as f:
            result=check_long(net(f),prior,W)
    dest.write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps(result["counts"],sort_keys=True))
