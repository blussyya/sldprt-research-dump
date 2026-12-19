'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,charts,comparison]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),
 G=require(reader+'/src/geom/eval'),D=require(reader+'/src/display'),{build}=require(reader+'/src/brep/native'),
 {interval}=require(reader+'/src/brep/compare'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const c0=JSON.parse(fs.readFileSync(charts)),cmp=JSON.parse(fs.readFileSync(comparison)),C=new Map();
const key=(h,i,a,e)=>[h,i,a,e].join(':');
for(const q of c0)for(const r of q.checked)if(r.result.chart)C.set(key(q.file,q.stream,q.parent,r.edge),{chart:r.result.chart,face:r.result.face});
const W=new Map(),out=[];
for(const q of cmp)for(const r of q.rows){
 if(r.checks.length!==1)continue;
 const [w]=r.checks;
 if(w.gridError>4e-5||w.endRows!==w.vertices||w.ordered.nativeMeasured?.full||w.ordered.nativeArchived21?.predicted!==w.triangles)continue;
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push({source:C.get(key(q.file,r.stream,r.parent,r.edge)),r,w});
}
const base=c=>c?.type==='trimmed'?base(c.basis):c;
const bits=new DataView(new ArrayBuffer(4));
const f32=x=>{bits.setFloat32(0,x,true);return bits.getUint32(0,true);};
function compare(q,Model,F){
 const M=build(Model),x=q.source.chart,r=q.r,w=q.w,N=w.ordered.nativeArchived21.predicted/2;
 const Q=M.faces.filter(q=>q.displayId===r.displayId&&q.surface.type==='cylinder'&&q.loops.length===1&&q.loops[0].coedges.length===4&&
  G.norm(G.cross(q.surface.a,x.axis))<=1e-9&&G.norm(G.cross(G.sub(q.surface.p,x.origin),x.axis))<=1e-9&&Math.abs(q.surface.r-x.radius)<=1e-9);
 if(Q.length!==1)return {faces:Q.length};
 const [face]=Q;
 const ends=face.loops[0].coedges.map(a=>M.edges.get(a.edge)).filter(e=>base(e.curve)?.type==='circle'||base(e.curve)?.type==='ellipse');
 if(ends.length!==2)return {face:face.id,curves:ends.length};
 const V=[];
 for(const e of ends){
  const I=interval(e,M.vertices),a=G.curvePoint(I.c,I.t0),b=G.curvePoint(I.c,I.t1);
  const z0=G.dot(G.sub(a,x.origin),x.axis),z1=G.dot(G.sub(b,x.origin),x.axis);
  const score=x.cuts.map(S=>[a,b].reduce((acc,v)=>acc+Math.abs(G.dot(S.normal,G.sub(v,G.add(x.origin,G.mul(x.axis,S.height))))),0));
  const j=score[0]<score[1]?0:1;
  const e0=G.dot(G.sub(a,G.add(x.origin,G.mul(x.axis,z0))),x.u),e1=G.dot(G.sub(b,G.add(x.origin,G.mul(x.axis,z1))),x.u);
  if(V[j])return {face:face.id,ambiguousEnd:true};
  const L=I.t1-I.t0;
  V[j]=Array.from({length:N+1},(_,i)=>G.curvePoint(I.c,I.t0+L*(e0>e1?i:N-i)/N));
 }
 const matches=[],diffs={};
 for(let i=0;i<w.chartIndices.length;i++){
  const [j,k]=w.chartIndices[i],p=V[k][j],v=F.triangleIndices[i],a=Array.from(F.vertices.slice(v*3,v*3+3));
  const b=a.map(f32),t=p.map(f32);
  const ok=t.every((x,i)=>x===b[i]);
  matches.push(ok);
  if(!ok){
   const field=diffs[j+':'+k]??{components:[],maxMetres:0};
   for(let u=0;u<3;u++)if(t[u]!==b[u])field.components[u]=t[u]-b[u];
   field.maxMetres=Math.max(field.maxMetres,G.dist(p,a));
   diffs[j+':'+k]=field;
  }
 }
 let n=0;
 for(let i=0;i+2<matches.length;i+=3)n+=matches[i]&&matches[i+1]&&matches[i+2];
 return {face:face.id,orderedPositionTriples:n,expected:w.triangles,differences:diffs};
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(bytes).digest('hex'),Q=W.get(h);
 if(!Q)continue;W.delete(h);
 const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
 const index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),S=P.streams(bytes,codec);
 const display=D.parseSLDPRT(bytes,z.inflateRawSync,z.inflateSync);
 for(const q of Q){
  const name=index.streams.find(s=>s.id===q.r.stream).name;
  const part=name.replace(/-ResolvedFeatures$/,'-Partition'),raw=S[part]??S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  const w=[],sections=P.sections(raw,0,codec).out;
  for(const [i,s]of sections.entries()){
   if(s.kind!=='partition')continue;
   const body=Buffer.from(s.body),parsed=XT.parse(body,true);
   if(parsed.error)continue;
   const tmp=[];
   function check(state,g){
    try{tmp.push({section:i,state:g,...compare(q,state,display.faces[q.w.index])});}
    catch(e){tmp.push({section:i,state:g,unreadable:true});}
   }
   check(parsed,null);
   if(sections[i+1]?.kind==='deltas'){
    const y=delta(Buffer.from(sections[i+1].body),{bytes:body,parsed},XT,(g,nodes)=>{
     if(g.header[4]===0)check({...parsed,nodes:[...nodes.values()]},g.id);
    });
    if(y.error||Object.keys(y.mismatch??{}).length)continue;
   }
   w.push(...tmp);
  }
  out.push({file:h,code:q.r.code,stream:q.r.stream,face:q.r.face,proof:w});
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify(out,null,1));
