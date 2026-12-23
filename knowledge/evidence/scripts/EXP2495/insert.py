from pathlib import Path
import sys

def once(s,a,b):
    assert s.count(a)==1
    return s.replace(a,b)

d=Path(__file__).parent
mode,source=sys.argv[1:]
text=Path(source).read_text()
if mode=="audit":
    text=once(text,"if(periodic||H?.name==='B_SURFACE'){",
              "if(periodic||H?.name==='B_SURFACE'||H?.name==='PLANE'){")
    text=once(text,"PH.name==='PLANE'?['pvec','normal']","PH.name==='PLANE'?['pvec','normal','x_axis']")
else:
    assert mode=="check"
    h=(d/'helpers.inc').read_text()
    text=once(text,'def run(v,prev):',h+'\ndef run(v,prev,other,edge):')
    text=once(text,"O,N=map(pack,peer['chart']);norm2=dot(N,N);assert norm2>0",
              "O,N,X=map(pack,peer['chart']);norm2=dot(N,N);assert norm2>0\n    peer_pieces=peer_quadratics(other,O,N,X)")
    marker='        coeff=bern_from_power(polynomial)\n'
    text=once(text,marker,marker+''.join(' '*8+x+'\n' for x in (d/'cell.inc').read_text().splitlines()))
    old="            out.append(dict(h=r['h'],code=r['code'],edge=e['edge'],fin=v['fin'],**run(v,prev)))"
    text=once(text,old,
        "            other,=[x for x in e['terms'] if x['fin']==v['other'] and x['other']==v['fin']]\n"
        "            out.append(dict(h=r['h'],code=r['code'],edge=e['edge'],fin=v['fin'],**run(v,prev,other,e['edge'])))")
    marker='assert not prior\n'
    text=once(text,marker,marker+
        'print(json.dumps(sorted(gcd_rows,key=lambda r:(r["edge"],r["cellParameter"],r["peerSpan"])),sort_keys=True),file=sys.stderr)\n')
    compile(text,"EXP2491 with EXP2495 check","exec")
print(text,end="")
