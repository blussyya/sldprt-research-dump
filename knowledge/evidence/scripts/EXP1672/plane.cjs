function distanceBin(a,b){
 assert(a>0n&&b>0n);
 const below=k=>k>=0?a<(b<<BigInt(2*k)):(a<<BigInt(-2*k))<b;
 let k=Math.floor((a.toString(2).length-b.toString(2).length)/2);
 while(below(k))k--;
 while(!below(k+1))k++;
 return k;
}
const out=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw);
 if(h!=='0376487174fb6de90bc45d284800ecb425a989f5621f84fcff42ad8c406f87f9')continue;
 const q=proof.get(h);assert(q?.sel?.selected===0);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(r=>[r.index,r])),[F,E,V]=maps(P,N);
 for(const b of [5480,5865,8310,8695,9080]){
  const B=N.get(b);
  const local=M.faces.filter(f=>f.body===b),lit=local.filter(f=>N.get(F.get(f.id)?.values.surface)?.name==='PLANE');
  const own=P.nodes.filter(n=>n.name==='FACE'&&[n.values.shell,n.values.front_shell].some(s=>N.get(s)?.values.body===b));
  assert(B?.name==='BODY'&&B.values.body_type===3&&lit.length===own.length&&
         own.every(a=>lit.some(f=>F.get(f.id)?.index===a.index)));
  const faceRows=[];
  for(const f of lit){
   const a=F.get(f.id),p=N.get(a.values.surface),O=vec(p.values.pvec),A=vec(p.values.normal);
   const g=check(f,M,N,F,E,V),fail=new Map(),edges=new Map();
   for(const l of f.loops)for(const c of l.coedges){
    const e=E.get(c.edge),t=N.get(e?.values.curve);
    assert(t?.name==='LINE'&&e.values.owner===b);
    const x=N.get(e.values.fin),y=N.get(x.values.other);
    assert(x?.name==='FIN'&&y?.name==='FIN'&&x.values.edge===e.index&&y.values.edge===e.index&&
           x.values.sense==='+'&&y.values.sense==='-'&&y.values.other===x.index&&
           [x,y].some(fin=>N.get(fin.values.loop)?.values.face===a.index));
    const base=vec(t.values.pvec),D=vec(t.values.direction),planeNorm=dot(A,A),lineNorm=dot(D,D);
    assert(planeNorm>0n&&lineNorm>0n);
    for(const z of [x,y]){
      const v=N.get(z.values.vertex),pt=N.get(v?.values.point);
      assert(v.values.owner===b&&pt?.name==='POINT');
      const d=vec(pt.values.pvec).map((x,i)=>x-O[i]);
      const plane=dot(d,A);
      if(plane!==0n)fail.set(v.index,distanceBin(plane*plane,planeNorm<<2148n));
      const w=vec(pt.values.pvec).map((x,i)=>x-base[i]);
      const line=cross(w,D),square=dot(line,line);
      if(square!==0n)edges.set(e.values.node_id+':'+v.index,[e.values.node_id,v.index,distanceBin(square,lineNorm<<2148n)]);
    }
   }
   faceRows.push({face:f.id,planeNonzeroVertices:[...fail].sort((a,b)=>a[0]-b[0]),offLineEndpointUses:[...edges.values()].sort((a,b)=>a[0]-b[0]||a[1]-b[1]),geometry:g.extended?.status??g.contain?.status??g.status});
  }
  out.push({h,code:q.code,config:q.sel.selected,body:b,faces:faceRows});
 }
 break;
}
assert.equal(out.length,5);
console.log(JSON.stringify(out));
