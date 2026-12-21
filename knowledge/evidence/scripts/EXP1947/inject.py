from pathlib import Path
import subprocess,sys
s,p=map(Path,sys.argv[1:])
q=s/'EXP1943'
t=subprocess.check_output(['python3','-B',str(q/'inject.py'),str(s/'EXP1589/read.cjs'),str(q/'cells.inc')],text=True)
at='const records=[];'
assert t.count(at)==1
t=t.replace(at,(p/'witness.inc').read_text()+'\n'+at)
mark='   for(const [i,p] of pts.entries()){'
assert t.count(mark)==1
x="""   const literal=pts.map(p=>diff(vec(p.values.pvec),d,origin));
   let result;
   if(pair||masks.some(Boolean))result='cell exclusion even with variable direction';
   else if(!literal.some(k=>k!==0n))result='both endpoints literally exact';
   else result=fitLiteralDirection(pts[0].values.pvec,pts[1].values.pvec,c.values.pvec,c.values.direction);
   add(cellCounts,result);
   if(!cellWitness[result])cellWitness[result]=[a.index,vertices.map(n=>n.index),masks,pair];
"""
t=t.replace(mark,x+mark)
mark="const records=[];"
assert t.count(mark)==1
t=t.replace(mark,mark+"\nconst fixedChecks=[];")
mark="   if(!cellWitness[result])cellWitness[result]=[a.index,vertices.map(n=>n.index),masks,pair];"
assert t.count(mark)==1
t=t.replace(mark,mark.replace(")cellWitness","){cellWitness")+"\n      fixedChecks.push([q.h??h,result,pts[0].values.pvec,pts[1].values.pvec,c.values.pvec,c.values.direction]);}  ")
mark="console.log(JSON.stringify(records.sort((a,b)=>a.h.localeCompare(b.h))));"
assert t.count(mark)==1
t=t.replace(mark,"console.log(JSON.stringify([records.sort((a,b)=>a.h.localeCompare(b.h)),fixedChecks]));")
print(t,end='')
