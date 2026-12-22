from pathlib import Path
import sys
S=Path(sys.argv[1])
a=(S/'EXP1941/native.cjs').read_text()
x=(S/'EXP2034/native.cjs').read_text()
a=a[:a.index('function names')]
owner=x[x.index('function whichBody'):x.index('function names')]
a=a.replace('const W=new Map(),out=[];', 'const W=new Map(),out=[];')
a=a[:a.index('for(const q of JSON.parse')]+'''for(const q of JSON.parse(fs.readFileSync(IN)).rows){
 (W.get(q.h)??W.set(q.h,[]).get(q.h)).push(q);
}
'''+a[a.index('function readStates'):]
a=a.replace('const W=new Map(),out=[];','const W=new Map(),out=[];\nconst types=new Map([["moEndFace3IntSurfIdRep_c",81],["moFromSktEnt3IntSurfIdRep_c",83]]);')
names=(S/'EXP1941/native.cjs').read_text()
names=names[names.index('function names'):names.index('for(const rel')]
names=names.replace("if(!o||o.type!==(face?14:16)||d?.type!==82||!Array.isArray(w)||w.length<5)continue;","if(!o||!face||o.type!==14||d?.type!==82||!Array.isArray(w)||w.length!==5||w[3]!==0)continue;\n  const body=whichBody(o,N); if(body===null)continue;")
names=names.replace('w.slice(4),o.index]','w.slice(4),o.index,body]')
tail=x[x.index('for(const rel'):x.index(' for(const i of new Set')]
tail=tail.replace('Config-\\d+-(?:ResolvedFeatures|Partition)','Config-\\d+(?:-(?:ResolvedFeatures|Partition))?')
print(a+owner+names+tail)
