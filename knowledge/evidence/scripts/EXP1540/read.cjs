const targets=new Map();
for(const l of fs.readFileSync(process.env.OLD,'utf8').trim().split('\n')){
 const x=JSON.parse(l);
 if(x.pair==='blendBound/cylinder') {
    if(!targets.has(x.h))targets.set(x.h,[]);
    targets.get(x.h).push(x);
 }
}
const resolve=(N,v)=>v.map(i=>N.get(i));
const words=x=>Array.isArray(x)?x.map(words):(()=>{const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');})();
const cv=(n)=>{const x=n.values;return {p:words(x.pvec),a:words(x.axis),w:words(x.x_axis),r:words(x.radius),sense:x.sense,node:x.node_id,index:n.index};};
const lim=(n)=>n?.values.hvec?{type:n.values.type,vec:words(n.values.hvec)}:null;
const maybe=x=>typeof x==='number'?words(x):null;
for(const [group,root] of [['original',ORI],['net',NET]])for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,n)),h=hash(raw),q=proof.get(h),t=targets.get(h);
 if(!q||q.group!==group||!t)continue;
 targets.delete(h);
 const M=graph(raw,q),N=new Map(M.sourceParsed.nodes.map(z=>[z.index,z]));
 for(const z of t){
  const e=M.edges.get(z.edge),ir=M.sourceParsed.nodes.filter(a=>a.name==='INTERSECTION'&&a.values.node_id===z.curve);
  assert.equal(ir.length,1);
  const v=ir[0],b=N.get(v.values.surface[z.boundPos]),c=N.get(v.values.surface[1-z.boundPos]),o=N.get(b?.values.blend);
  const r={h,group,code:q.code,config:q.sel.selected,edge:z.edge,curve:z.curve};
  const end=x=>console.log(JSON.stringify(x));
  const es=M.sourceParsed.nodes.filter(a=>a.name==='EDGE'&&a.values.node_id===e.id&&a.values.curve===v.index);
  if(es.length!==1){end({...r,status:'no direct raw EDGE intersection'});continue;}
  const edge=es[0],p=N.get(edge.values.fin),f=N.get(p?.values.other),v0=N.get(f?.values.vertex),v1=N.get(p?.values.vertex);
  const ff=resolve(N,[p?.values.loop,f?.values.loop]).map(k=>N.get(k?.values.face));
  const body=edge.values.owner;
  const topology=p?.name==='FIN'&&f?.name==='FIN'&&p.values.sense==='+'&&f.values.sense==='-'&&f.values.other===p.index&&
      p.values.edge===edge.index&&f.values.edge===edge.index&&N.get(body)?.name==='BODY'&&ff.every(g=>g?.name==='FACE'&&[g.values.shell,g.values.front_shell].some(k=>N.get(k)?.values.body===body));
  const slots=ff.map(k=>k?.values.surface??null);
  if(!topology||!slots.includes(c.index)||!slots.includes(o.index)){end({...r,status:'opposed FIN ownership mismatch'});continue;}
  if(![0,1].includes(b.values.boundary)||o.values.surface[1-b.values.boundary]!==c.index){end({...r,status:'co-support is not opposite operand'});continue;}
  const j=1-b.values.boundary,range=o.values.range;
  if(o.values.blend_type!=='R'||!(Math.abs(range[0])===Math.abs(range[1])&&Math.abs(range[0])>0)){end({...r,status:'not constant round range'});continue;}
  const spine=N.get(o.values.spine);
  if(spine?.name!=='INTERSECTION'){end({...r,status:'not direct spine'});continue;}
  const ss=resolve(N,spine.values.surface),types=ss.map(k=>k.name);
  if(types.some(k=>k!=='CYLINDER')){end({...r,status:'not two literal spine cylinders',types:types.sort()});continue;}
  if(v0?.name!=='VERTEX'||v1?.name!=='VERTEX'||v0.index===v1.index){end({...r,status:'finite raw vertex pair missing'});continue;}
  const points=[v0,v1].map(k=>N.get(k.values.point));assert(points.every(k=>k?.name==='POINT'));
  assert(JSON.stringify(points.map(x=>x.values.pvec))===JSON.stringify(e.v.map(k=>M.vertices.get(k).p)));
  const l=(a,k)=>lim(N.get(a.values[k]));
  end({...r,status:'two literal spine cylinders',c:cv(c),s:ss.map(cv),range:words(range),selector:b.values.boundary,
    orientation:[v.values.sense,spine.values.sense],bEnds:[l(v,'start'),l(v,'end')],sEnds:[l(spine,'start'),l(spine,'end')],
    edgeEnds:points.map(k=>words(k.values.pvec)),tol:[maybe(edge.values.tolerance),maybe(v0.values.tolerance),maybe(v1.values.tolerance),maybe(N.get(body).values.res_linear)],
    attributes:[edge,p,f,v,spine].map(k=>({group:k.values.attributes_groups??null,fields:M.sourceParsed.nodes.filter(z=>z.type===81&&z.values.owner===k.index).map(z=>N.get(N.get(z.values.definition)?.values.identifier)?.values.string??null)})),
    spinOrder:spine.values.surface.map(k=>N.get(k).values.sense),
    boundarySurfaces:v.values.surface.map(k=>[N.get(k).name,N.get(k).values.sense]),
    adjacent:[p,f].map(k=>[k.values.backward,k.values.forward].map(j=>{const a=N.get(j),b=N.get(a?.values.edge),c=N.get(b?.values.curve),o=N.get(a?.values.other);
      assert(a?.name==='FIN'&&b?.name==='EDGE'&&o?.name==='FIN'&&o.values.other===a.index&&o.values.edge===b.index);
      const adjface=N.get(N.get(o.values.loop)?.values.face),adj=N.get(adjface?.values.surface);
      const sv=adj?.name==='PLANE'?{p:words(adj.values.pvec),a:words(adj.values.normal)}:adj?.name==='CYLINDER'?cv(adj):null;
      return {edge:b.values.node_id,curve:c?.name??null,support:adj?.name??null,supportNode:adj?.values.node_id??null,
         vertex:[o.values.vertex,a.values.vertex],v0:v0.index,v1:v1.index,surfaceWords:sv,
         line:c?.name==='LINE'?{p:words(c.values.pvec),d:words(c.values.direction),sense:c.values.sense}:null,
         finSense:a.values.sense, faceSense:adjface?.values.sense??null,surfaceSense:adj?.values.sense??null,
         ownerFace:[ff[0].values.sense,ff[1].values.sense],
         sameLoop:a.values.loop===k.values.loop,
         rawIndex:a.index,reciprocity:j===k.values.backward?a.values.forward===k.index:a.values.backward===k.index};
    })),
    chart:words(N.get(v.values.chart).values.hvec),spineChart:words(N.get(spine.values.chart).values.hvec)});
 }
}
assert.equal(targets.size,0);
