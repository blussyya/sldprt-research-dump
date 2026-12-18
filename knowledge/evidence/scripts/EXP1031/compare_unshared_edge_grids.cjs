'use strict';
// EXP-1031. Predict each shared ring from the two unshared rings.
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(x=>path.resolve(x));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const P=require(reader+'/src/parasolid/partition'), D=require(reader+'/src/display');
const H=require(reader+'/src/container/history'), G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'), J=require(reader+'/src/brep/display-join');
const tau=2*Math.PI,E=1e-4,T=2e-8,seen=new Set(),rows=[],C={};
const inc=k=>C[k]=(C[k]??0)+1;
const mod=x=>((x%tau)+tau)%tau, gap=(a,b)=>Math.abs(Math.atan2(Math.sin(a-b),Math.cos(a-b)));
const nearest=(list,x)=>Math.min(...list.map(a=>gap(a,x)));
const grid=(n,a)=>Array.from({length:n},(_,i)=>mod(a+i*tau/n));
const eq=(a,b)=>a.length===b.length&&a.every(x=>nearest(b,x)<=E)&&b.every(y=>nearest(a,y)<=E);

function rings(M,f,s) {
 const out=[];
 if(f.loops.length!==2)return;
 for(const L of f.loops){
  if(L.coedges.length!==1)return;
  const edge=M.edges.get(L.coedges[0].edge),curve=edge.curve.type==='trimmed'?edge.curve.basis:edge.curve;
  if(curve.type!=='circle'||edge.v||G.norm(G.cross(curve.n,s.a))>1e-11)return;
  if(G.norm(G.cross(G.sub(curve.c,s.p),s.a))>1e-9)return;
  const phase=mod(Math.atan2(G.dot(curve.x,G.cross(s.a,s.x)),G.dot(curve.x,s.x)));
  out.push({edge,curve,phase});
 }
 return out;
}

function samples(f,r,s) {
 const out=[],y=G.cross(s.a,s.x);
 for(const rec of f.edgeAnnotations??[]){
  if(rec.id!==r.edge.displayId)continue;
  for(const i of rec.vertices){
   const x=Array.from(f.vertices.slice(i*3,i*3+3)),q=G.sub(x,r.curve.c);
   if(Math.abs(G.dot(q,s.a))>T||Math.abs(G.norm(q)-r.curve.r)>T)continue;
   const a=mod(Math.atan2(G.dot(q,y),G.dot(q,s.x)));
   if(nearest(out,a)>E/4)out.push(a);
  }
 }
 return out.sort((a,b)=>a-b);
}

function fit(points,phase,extra) {
 if(points.length<8)return;
 const step=Math.max(...points.map((x,i)=>(points[i+1]??points[0]+tau)-x));
 const n=Math.round(tau/step);
 if(n<8||n>points.length||Math.abs(tau/n-step)>E)return;
 const R=grid(n,phase);
 if(!R.every(x=>nearest(points,x)<=E))return;
 const rest=points.filter(x=>nearest(R,x)>E);
 if(rest.length&&!(extra!==null&&rest.length===1&&gap(rest[0],extra)<=E))return;
 return {n,angles:R,phase,extra:rest.length};
}

for(const root of roots)for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,rel)),file=createHash('sha256').update(raw).digest('hex');
 if(seen.has(file))continue;
 seen.add(file);inc('files');
 try{
  const all=P.streams(raw,codec),info=H.saved(Object.keys(all),n=>all[n]),code=info.version??info.history.at(-1)?.version??0;
  const native=Object.fromEntries(Object.entries(all).filter(([n])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(n)));
  const cfg=P.extractPrimary(raw,native,codec);
  if(cfg.candidates.length!==1&&cfg.chosenBy!=='Header2'){inc('ambiguous');continue;}
  const parsed=P.assemble(native,cfg.name,codec,{}).parsed,M=build(parsed),shapes=[];
  const N=new Map(parsed.nodes.map(n=>[n.index,n])),owners=new Map();
  for(const n of N.values()){
   if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
   const target=N.get(n.values.owner);
   const label=target?.values.section_node_id??target?.values.node_id;
   if(label===undefined)continue;
   const a=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(a.length<2)continue;
   const ids=owners.get(label)??new Set();ids.add(a[1]);owners.set(label,ids);
  }
  for(const A of M.faces){
   if(A.surface.type!=='cylinder')continue;
   const a=rings(M,A,A.surface);if(!a)continue;
   for(const B of M.faces){
    if(B.surface.type!=='torus')continue;
    const b=rings(M,B,A.surface);if(!b)continue;
    for(const r of a)if(b.some(s=>s.edge.id===r.edge.id))shapes.push({A,B,r,a:a.find(x=>x!==r),b:b.find(x=>x.edge.id!==r.edge.id)});
   }
  }
  if(!shapes.length)continue;
  const display=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),join=J.join(display.faces,M);
  const idByNative=new Map();
  for(const [i,j]of join.entries())if(j.face){
   const a=idByNative.get(j.face.id)??[]; a.push(i); idByNative.set(j.face.id,a);
  }
  for(const q of shapes){
   inc('sharedNativePairs');
   const s=q.A.surface;
   function pick(face,other) {
    const named=idByNative.get(face.id)??[];
    if(named.length===1)return [display.faces[named[0]],'named'];
    const found=display.faces.filter(df=>{
     if(samples(df,q.r,s).length<8||samples(df,other,s).length<8)return false;
     for(let i=0;i<df.vertices.length;i+=3){
      const v=J.residual(face.surface,Array.from(df.vertices.slice(i,i+3)));
      if(v===null||!Number.isFinite(v)||Math.abs(v)>T)return false;
     }
     return true;
    });
    return found.length===1?[found[0],'geometry']:null;
   }
   if(!display.faces.length){inc('noDisplayFaces');continue;}
   const Cjoin=pick(q.A,q.a),Tjoin=pick(q.B,q.b);
   if(!Cjoin||!Tjoin){inc('noUniqueDisplayJoin');continue;}
   const [Cface,cHow]=Cjoin,[Tface,tHow]=Tjoin;
   const ca=samples(Cface,q.a,s), tb=samples(Tface,q.b,s);
   const aa=samples(Cface,q.r,s), bb=samples(Tface,q.r,s);
   if(aa.length<8||bb.length<8){inc('noAnnotatedSharedRing');continue;}
   const cFit=fit(ca,0,q.a.phase), tFit=fit(tb,q.b.phase,null);
   if(!cFit||!tFit){inc('noRegularUnsharedGrid');continue;}
   inc('independentGrids');
   const sharedSame=eq(aa,bb);
   const r=grid(cFit.n,0),u=grid(tFit.n,q.r.phase),rad=q.r.curve.r;
   const one=[...r,...u],all=[];
   for(const a of one)if(nearest(all,a)>E)all.push(a);
   const shr=2*rad*Math.sin(Math.PI/(2*cFit.n))**2;
   const sht=2*rad*Math.sin(Math.PI/(2*tFit.n))**2;
   const denser=r.length>u.length?r:u, sparser=denser===r?u:r;
   const clip=[...denser,...sparser.filter(a=>2*rad*Math.sin(nearest(denser,a)/2)>Math.min(shr,sht))];
   const keepC=r.filter(x=>nearest(aa,x)<=E),keepT=u.filter(x=>nearest(aa,x)<=E);
   rows.push({file,code,cylinder:q.A.id,torus:q.B.id,edge:q.r.edge.id,join:[cHow,tHow],counts:[cFit.n,tFit.n,aa.length,bb.length],
              phases:[cFit.phase,tFit.phase,q.r.phase],sharedSame,cylinderOnly:eq(aa,r),torusOnly:eq(aa,u),
              union:eq(aa,all),minimalSagMerge:eq(aa,clip),kept:[keepC.length,keepT.length],
              bodyFaces:M.faces.filter(f=>f.body===q.A.body).length,
              nativeOwners:[...(owners.get(q.A.displayId)??[])].map(x=>[x,owners.get(q.B.displayId)?.has(x)??false]),
              torusOwners:[...(owners.get(q.B.displayId)??[])],
              curveRatio:q.r.curve.r/q.B.surface.r,
              hasOnlyPredicted:aa.every(x=>nearest(all,x)<=E)});
  }
 }catch(e){inc('readError');}
}
console.log(JSON.stringify({counts:C,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.edge-b.edge)},null,1));
