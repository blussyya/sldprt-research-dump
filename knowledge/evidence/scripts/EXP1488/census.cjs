const pins=JSON.parse(fs.readFileSync(process.env.READINESS_PINS)),pinMap=new Map(),used=new Set(),bad=[];
for(const p of pins){const k=p[0]+':'+p[1];(pinMap.get(k)??(pinMap.set(k,[]),pinMap.get(k))).push(p);}
const out=[];
const leaf=c=>c.type==='trimmed'?leaf(c.basis):c;
const counter=(x,k)=>x[k]=(x[k]??0)+1;
for(const [group,root] of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;
 proof.delete(h);const M=graph(raw,q);
 const edges={},faces={},supportFamilies={},witnessKinds={},flags={};let joined=0;
 for(const e of M.edges.values()){
   const c=leaf(e.curve),k=c.type;
   counter(edges,k);
   const representation=k==='intersection'?'implicit_intersection':
       ['line','circle','ellipse'].includes(k)?'explicit_analytic':
       ['bspline','spcurve'].includes(k)?'explicit_parametric':'other';
   counter(flags,'representation:'+representation);
   if(e.tolerant)counter(flags,'edge_geometry_from_FIN_only');
   if(e.tolerance!=null)counter(flags,'stored_EDGE_tolerance');
   if(e.pcurves.length)counter(flags,'has_FIN_curve');
   if(e.curve!==c)counter(flags,'wrapped_trim');
   if(!e.v?.every(x=>x!==null))counter(flags,'without_two_native_vertices');
   if(e.v?.every(x=>x!==null)&&e.v[0]===e.v[1])counter(flags,'same_native_vertex_both_ends');
   if(k!=='intersection')continue;
   const s=c.surfaces.map(s=>s.type).sort().join('/');
   counter(supportFamilies,s);
   const candidates=pinMap.get(h+':'+e.id)??[];let pass=0;
   for(const p of candidates){
    if(p[2]!==s||(p[4]!=null&&p[4]!==c.node)){bad.push({h,edge:e.id,expected:[p[2],p[4]],found:[s,c.node]});continue;}
    used.add(p);pass++;counter(witnessKinds,p[3]);
   }
   if(pass)joined++;
 }
 for(const f of M.faces){
  const k=f.surface.type;counter(faces,k);
  const rep=['plane','cylinder','cone','sphere','torus'].includes(k)?'explicit_analytic':
    ['bspline','swept','spun'].includes(k)?'explicit_parametric':
    k==='offset'?'procedural_offset':k==='blend'||k==='blendBound'?'procedural_blend':'other';
  counter(flags,'face:'+rep);
  if(f.loops.length>1)counter(flags,'multi_loop_faces');
 }
 out.push({h,group,code:q.code,selected:q.sel.selected,configCount:q.sel.ids?.length??null,
           nativeFaces:M.faces.length,nativeEdges:M.edges.size,edges,faces,supportFamilies,witnessKinds,joined,flags});
}
console.log(JSON.stringify({rows:out.sort((a,b)=>a.h.localeCompare(b.h)),missingGraphs:[...proof.keys()].sort(),witnessMismatches:bad,unjoinedPins:pins.filter(p=>!used.has(p))}));
