from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)

replace("assert R['parameterDirections'][0]==R['parameterDirections'][1]",
"""if R['parameterDirections'][0]!=R['parameterDirections'][1]:
    R['status']='native parameter senses do not pass common-fraction guard'
    print(json.dumps(R,sort_keys=True,separators=(',',':')))
    sys.exit()""")
replace("R['orderedRawEndpointExact']=[a==b for a,b in zip(P0,Q0[::-1])]",
"""R['orderedRawEndpointExact']=[a==b for a,b in zip(P0,Q0[::-1])]
R['orderedRawEndpointVsEdge']=[cmp(d2(a,b),edge**2) for a,b in zip(P0,Q0[::-1])]
R['orderedProjectedEndpointVsEdge']=[]
R['orderedNormalizedEndpointVsEdge']=[]
for t,q0 in zip(bp,Q0[::-1]):
    u,v=up(t)
    D=tuple(o+u*j+v*y for o,j,y in zip(O,J,Y))
    R['orderedProjectedEndpointVsEdge'].append(cmp(d2(D,q0),edge**2))
    l,h=normalized_gap(u,v,O,J,Y,q0)
    R['orderedNormalizedEndpointVsEdge'].append(cmp(h,edge**2) if h<edge**2 else cmp(l,edge**2) if l>edge**2 else 0)""")
print(s,end='')
