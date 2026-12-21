from pathlib import Path
import sys
p=Path(sys.argv[1])
source=p.read_text()
here=Path(__file__).resolve().parent
def once(s,t):
    global source
    assert source.count(s)==1
    source=source.replace(s,t)
once('function sector(G,r){',(here/'cells.inc').read_text()+'\nfunction sector(G,r){')
once('   const K=vec(C.values.pvec),D=vec(C.values.direction);','''   const K=vec(C.values.pvec),D=vec(C.values.direction);
   r.raw=[pa.values.pvec,pb.values.pvec,C.values.pvec];r.pointA=va.index;r.pointB=vb.index;''')
start=source.index(' return {body:B.index,face:f.index')
stop=source.index('\n}',start)
source=source[:start]+''' assert(frame(A,X1)&&R>0n&&a.frame&&b.frame&&a.axis&&b.axis&&a.radiusExact&&b.radiusExact&&
    a.planeSign.every(x=>!x)&&b.planeSign.every(x=>!x)&&dot(T,A)>0n&&boundary&&lowerUpperDirection);
 const pair=lines.map(l=>cellJoin(A,O,R,l,a,b));
 const separated=pair[0].box.some(([x,y],j)=>y<pair[1].box[j][0]||pair[1].box[j][1]<x);
 return {body:B.index,face:f.index,support:c.index,exact:good, distinctGenerators:separated,
         edges:pair.map(x=>x.summary)};'''+source[stop:]
once("x.wholeGenerator?.side===1","x.literalSide===1")
once("e.kind==='LINE'","e.literalSide!==undefined")
print(source,end='')
