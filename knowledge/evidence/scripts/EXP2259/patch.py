import sys
s=sys.stdin.read()
a=s.index('function names(nodes)')
b=s.index('for(const rel',a)
s=s[:a]+'''function names(nodes){
 const scope=new Map();

 for(const n of nodes){
  const k=({BODY:'res_linear',FACE:'tolerance',EDGE:'tolerance',VERTEX:'tolerance'})[n.name];
  if(!k)continue;
  const v=n.values[k];
  const x=scope.get(n.name)??{node:0,null:0,missing:0,positive:0,nonpositive:0,other:0,words:new Set()};
  x.node++;
  if(v===null)x.null++;
  else if(v===undefined)x.missing++;
  else if(typeof v==='number'&&Number.isFinite(v)&&v>0){
   const b=Buffer.alloc(8);b.writeDoubleLE(v);x.words.add(b.toString('hex'));x.positive++;
  }else if(typeof v==='number'&&Number.isFinite(v))x.nonpositive++;
  else x.other++;
  scope.set(n.name,x);
 }
 return scope;
}
'''+s[b:]
print(s,end='')
