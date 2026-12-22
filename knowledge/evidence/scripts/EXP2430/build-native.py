from pathlib import Path
import sys
S,D=map(Path,sys.argv[1:])
a=(S/'EXP2110/atoms.cjs').read_text()
x="const [R,S,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));"
assert a.count(x)==1
a=a.replace(x,"const [R,S,ROOT,PROBE]=process.argv.slice(2).map(x=>path.resolve(x));\nconst candidate=JSON.parse(fs.readFileSync(PROBE));")
a=a.replace('const found=[],states=[];', 'const found=[],states=[],names=[];')
x=' function inspect(id,fork,nodes){\n'
assert a.count(x)==1
a=a.replace(x,x+(D/'name-addon.inc').read_text()+'\n')
x=' out.push({h,cfg,stream:digest(stream),base:digest(B),history:digest(D),main,forks,states});'
assert a.count(x)==1
a=a.replace(x,""" for(const n of names)for(const p of n.both){
   let at,end,buf;
   if(p.deltaNode){
      const r=rawdelta.get(p.a);assert(r&&r[3]===p.node);
      [at,end]=r[5].find(q=>q[2]==='values');buf=D;
   }else{
      const r=baseSpans.get(p.node);assert(r);
      at=r.start;end=r.end;buf=B;
   }
   assert(end-at===4*p.count&&buf.readInt32BE(at+4)===candidate[0]&&buf.readInt32BE(at+8)===candidate[1]);
   p.span=[at+4,at+12];
 }
 out.push({h,cfg,stream:digest(stream),base:digest(B),history:digest(D),main,forks,names});""")
print(a,end='')
