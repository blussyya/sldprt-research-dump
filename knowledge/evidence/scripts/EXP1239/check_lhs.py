"""Check compiled left-side operand values against saved dimensions."""
from collections import Counter
from pathlib import Path
import json
import math
import struct
import sys

E = Path(sys.argv[1]).resolve() / "knowledge/evidence/scripts"
sys.path.insert(0, str(E / "EXP1219"))
from read_compiled_reference_operands import (
    LHS, declare, label_comparison, net, original, short, string, u16, witness,
)

DIM = declare("moRelDimension_c")
DIM_WRAP = declare("moDimRefWrapper_c")
GLOBAL = declare("moRelGlobalVar_c")
GLOBAL_WRAP = declare("moGlobalVarRefWrapper_c")
GLOBAL_COMP = declare("moCompGlobalVar_c")


def check(fixtures, known, witnesses):
    totals = Counter()
    rows_out = []
    for h, code, stream, b, rows, _ in fixtures:
        words, cfg, active, pmi = witnesses.get(h, ({}, {}, None, {}))
        for relation, expr_at, _, _ in rows:
            row = known.get((h, stream, relation))
            if row is None:
                continue
            start = row["sideCount"] + 2
            stop = row["firstText"][0]
            _, expr = string(b, expr_at)
            name = LHS.match(expr)[1]
            assert [string(b, row[k][0])[1] for k in ("firstText", "secondText")] == [
                '"' + name + '"'
            ] * 2
            literal = b[start:start + 2] == bytes.fromhex("ffff")
            layout = "literal" if literal else "short"
            tag = DIM if "@" in name else GLOBAL
            assert (b.startswith(tag, start) if literal else short(b, start))
            body = start + (len(tag) if literal else 2)
            result = dict(file=h, code=code, stream=stream, relation=relation,
                          tag=start, text=stop, layout=layout)
            if tag == DIM:
                def check_prefix(p):
                    at = p + 4 + (len(DIM_WRAP) if literal else 2)
                    return (b[p:p+4] == bytes(4)
                            and (b.startswith(DIM_WRAP, p + 4) if literal else short(b, p + 4))
                            and math.isfinite(struct.unpack_from("<d", b, at)[0]))
                assert check_prefix(body)
                value_pos = body + 4 + (len(DIM_WRAP) if literal else 2)
                value = struct.unpack_from("<d", b, value_pos)[0]
                shifts = sum(check_prefix(body + d) for d in (-4, -2, 2, 4))
                totals["shiftedDimensionPass"] += shifts
                totals["dimension_" + layout] += 1
                result.update(kind="long", valuePos=value_pos, shifted=shifts)
                comp = label_comparison(value, words.get(name, ()))
                if comp is not None:
                    result["keywordMatch"], result["keywordUnit"] = comp
                    totals["keywordMatch" if comp[0] else "keywordMiss"] += 1
                if cfg.get(stream) == active and len(pmi.get(name, ())) == 1:
                    _, nv = next(iter(pmi[name]))
                    exact = b[value_pos:value_pos+8] == struct.pack("<d", nv)
                    result["pmiBits"] = exact
                    totals["pmiMatch" if exact else "pmiMiss"] += 1
            else:
                wrap = body + 2
                comp = wrap + (len(GLOBAL_WRAP) if literal else 2)
                following = comp + (len(GLOBAL_COMP) if literal else 2)
                assert b[body:wrap] == bytes(2)
                assert ((b.startswith(GLOBAL_WRAP, wrap) and b.startswith(GLOBAL_COMP, comp))
                        if literal else (short(b, wrap) and short(b, comp)
                                         and u16(b, comp) == u16(b, wrap) + 2))
                assert short(b, following)
                assert struct.unpack_from("<I", b, following + 2)[0] == 2
                result.update(kind="global", wrapper=wrap, component=comp, following=following)
                totals["global_" + layout] += 1
            rows_out.append(result)
    return dict(counts=totals, rows=rows_out)


def config():
    _, _, mode, root, maps, *net_path = sys.argv
    k = json.loads((E / "EXP1040/checked.json").read_text())[mode]
    known = {(r["file"], r["stream"], r["relation"]): r for r in k["rows"]
             if r["layout"] == "paired"}
    w = witness(Path(root), Path(maps), {h for h, _, _ in known})
    return mode, Path(root), Path(maps), net_path, known, w


if __name__ == "__main__":
    mode, root, maps, net_path, known, w = config()
    if mode == "original":
        out = check(original(root, maps), known, w)
    else:
        with open(net_path[0]) as input_stream:
            out = check(net(input_stream), known, w)
    print(json.dumps(out, sort_keys=True, separators=(",", ":")))
