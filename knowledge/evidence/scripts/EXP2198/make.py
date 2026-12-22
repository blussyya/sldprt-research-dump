from pathlib import Path
import sys
S=Path(sys.argv[1])
a=(S/'EXP1941/native.cjs').read_text()
x=(S/'EXP2034/native.cjs').read_text()
a=a[:a.index('function names')]
owner=x[x.index('function whichBody'):x.index('function names')]
a=a.replace('const W=new Map(),out=[];', 'const W=new Map(),out=[];')
a=a[:a.index('for(const q of JSON.parse')]+'''for(const q of JSON.parse(fs.readFileSync(IN)).rows){
 const [h,i,c,cfg,a,y,z,cls,idx,own,sib,shift]=q;
 if (!own || shift || !types.has(cls)) continue;
 (W.get(h)??W.set(h,[]).get(h)).push({h,i,c,cfg,a,y,z,cls});
}
'''+a[a.index('function readStates'):]
a=a.replace('const W=new Map(),out=[];','const W=new Map(),out=[];\nconst types=new Map([["moEndFace3IntSurfIdRep_c",81],["moFromSktEnt3IntSurfIdRep_c",83]]);')
names=(S/'EXP1941/native.cjs').read_text()
names=names[names.index('function names'):names.index('for(const rel')]
names=names.replace("if(!o||o.type!==(face?14:16)||d?.type!==82||!Array.isArray(w)||w.length<5)continue;","if(!o||!face||o.type!==14||d?.type!==82||!Array.isArray(w)||w.length!==7||w[3]!==0||![81,83].includes(w[0]))continue;\n  const body=whichBody(o,N); if(body===null)continue;")
names=names.replace('w.slice(4),o.index]','w.slice(4),o.index,body]')
tail=x[x.index('for(const rel'):x.index(' for(const i of new Set')]
tail=tail.replace('Config-\\d+-(?:ResolvedFeatures|Partition)','Config-\\d+(?:-(?:ResolvedFeatures|Partition))?')
print(a+owner+names+tail)
