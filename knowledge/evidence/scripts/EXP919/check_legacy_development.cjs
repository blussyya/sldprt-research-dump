'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x)),T=1e-9;
const E=q=>p.join(__dirname,'..',q);
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{edgePath}=require(reader+'/src/brep/volume'),G=require(reader+'/src/geom/eval');
const {delta}=require(E('EXP659/delta_with_forks.cjs'));
const {dot,cross,norm,sub,unit,add,mul,dist}=G;
const poses=JSON.parse(execFileSync('python3',['-B',E('EXP918/read_legacy_flat_frames.py'),root,maps],{env:{...process.env,NATIVE:'1'}}));
const types=JSON.parse(execFileSync('python3',['-B',E('EXP919/read_legacy_template_scalars.py'),root,maps]));
const bodies=JSON.parse(execFileSync('node',[E('EXP906/check_sheet_body_atoms.cjs'),root,maps,reader]));
function range(M,f){
 const E=new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
 return {E,V:[...new Set([...E].flatMap(i=>M.edges.get(i).v??[]))].map(i=>M.vertices.get(i).p)};
}
function coax(a,b){return Math.abs(dot(a.a,b.a))>1-1e-12&&norm(cross(sub(a.p,b.p),a.a))<=T;}
function graph(M,b,seed,t){
 const F=M.faces.filter(f=>f.body===b),C=F.filter(f=>f.surface.type==='cylinder'),Q=F.filter(f=>f.surface.type==='plane');
 const ranges=new Map(F.map(f=>[f.id,range(M,f)])), candidates=[];
 const seedFace=F.find(f=>f.id===seed);
 assert(seedFace?.surface.type==='plane');
 for(const f of C){
  const I=f.surface;
  const pair=C.filter(g=>Math.abs(Math.abs(g.surface.r-I.r)-t)<T&&coax(g.surface,I));
  if(!pair.length)continue;
  const Rinner=Math.min(I.r,...pair.map(g=>g.surface.r));
  const r=ranges.get(f.id);
  const adj=Q.filter(g=>[...ranges.get(g.id).E].some(i=>r.E.has(i)&&M.edges.get(i).curve.type==='line'));
  const arcs=[...r.E].map(id=>M.edges.get(id)).filter(e=>e.curve?.type==='circle')
          .map(e=>({path:edgePath(e,M.vertices),edge:e.id})).filter(x=>x.path);
  for(const from of adj)for(const to of adj){
   if(from===to)continue;
   const allowed=[];
   for(const {path:c,edge} of arcs){
    const t=[c.t0,c.t1],len=Math.abs(t[1]-t[0]);
    if(!(1e-8<len&&len<=Math.PI+1e-12))continue;
    const pts=t.map(t=>G.curvePoint(c.c,t));
    const touches=f=>pts.map(v=>Math.abs(dot(sub(v,f.surface.p),f.surface.n))<=T);
    const base=touches(from),wall=touches(to);
    if(!(base[0]&&wall[1]&&!base[1]&&!wall[0])&&!(base[1]&&wall[0]&&!base[0]&&!wall[1]))continue;
    const i=base[0]?0:1,j=1-i,sign=Math.sign(t[j]-t[i]);
    const h=mul(unit(G.curveTangent(c.c,t[i])),sign),d=mul(unit(G.curveTangent(c.c,t[j])),sign);
    if(Math.abs(dot(h,from.surface.n))>=1e-10||Math.abs(dot(d,to.surface.n))>=1e-10)continue;
    allowed.push({from:from.id,to:to.id,cyl:f.id,edge,len,radius:Rinner,u:I.a,h,d,a:pts[i],b:pts[j]});
   }
   if(allowed.length)candidates.push(allowed[0]);
  }
 }
 return {candidates,ranges,F,base:seedFace.id};
}
function unfold(G0,K,t,basePose){
 const fn=new Map([[G0.base,basePose]]),depth=new Map([[G0.base,0]]),used=[],conflicts=[];
 for(let step=0;step<G0.F.length;step++){
  let progress=false;
  for(const r of G0.candidates){
   if(!fn.has(r.from))continue;
   const A=fn.get(r.from),a=A(r.a),u=sub(A(add(r.a,r.u)),a),v=sub(A(add(r.a,r.h)),a);
   const L=r.len*(r.radius+K*t);
   const B=p=>{
    const q=sub(p,r.b);
    return add(a,add(mul(u,dot(q,r.u)),mul(v,L+dot(q,r.d))));
   };
   if(fn.has(r.to)){
    const e=Math.max(...G0.ranges.get(r.to).V.map(p=>dist(fn.get(r.to)(p),B(p))));
    if(e>T&&!conflicts.some(x=>x[0]===r.from&&x[1]===r.to&&x[2]===r.cyl))conflicts.push([r.from,r.to,r.cyl,e]);
    continue;
   }
   fn.set(r.to,B);
   depth.set(r.to,depth.get(r.from)+1);
   used.push([r.from,r.to,r.cyl,r.edge,L]);
   progress=true;
  }
  if(!progress)break;
 }
 const vertices=[...fn].flatMap(([id,transform])=>G0.ranges.get(id).V.map(transform));
 return {used,conflicts,depth:Math.max(...depth.values()),faces:[...fn.keys()],vertices};
}
const results=[],files=new Set();
for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(!poses.some(q=>q.file===sha)||files.has(sha))continue;
 files.add(sha);
 const entries=P.streams(raw),index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 for(const m of types.filter(q=>q.file===sha)){
  const t=bodies.find(x=>x.file===sha&&x.stream===m.stream);
  const rows=poses.filter(q=>q.file===sha&&q.stream===m.stream&&q.hasRectangle)
    .flatMap(q=>t.labels.find(x=>x.atom===q.atom&&x.owner===q.owner).matches.map(a=>[q,a]));
  const s=index.streams[m.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
  function visit(i,state,raw){
   const choose=rows.filter(([,x])=>x[0]===i&&x[1]===state);
   if(!choose.length)return;
   const M=build(raw);
   for(const [q,[,,body]]of choose){
    const U=[0,1,2].map(k=>q.matrix.map(r=>r[k]));
    const local=p=>add(U.map(u=>dot(u,p)),q.translation);
    const stable=M.faces.filter(f=>f.body===body&&f.surface.type==='plane'&&Math.abs(dot(f.surface.n,U[2]))>1-1e-12);
    const ordered=stable.map(f=>({face:f.id,z:local(f.surface.p)[2]})).sort((a,b)=>Math.abs(a.z)-Math.abs(b.z));
    if(!ordered.length||Math.abs(ordered[0].z)>T){
     results.push({stream:m.stream,atom:q.atom,state,nativeAnchor:null,nearestPlaneMetres:ordered[0]?.z??null});
     continue;
    }
    const [seed,mate]=ordered,t=Math.abs(seed.z-mate.z);
    assert(t>T&&t<.05&&stable.length===2);
    const G0=graph(M,body,seed.face,t);
    const fields=m.rows.find(x=>x.atom===q.atom&&x.owner===q.owner).terms;
    const target=[0,1].flatMap(k=>[Math.min(...q.referenceCorners.map(p=>p[k])),Math.max(...q.referenceCorners.map(p=>p[k]))]);
    function check(K){
      const r=unfold(G0,K,t,local);
      const got=[0,1].flatMap(k=>[Math.min(...r.vertices.map(v=>v[k])),Math.max(...r.vertices.map(v=>v[k]))]);
      const edges=r.used,rms=got.map((v,i)=>v-target[i]);
      return {residual:Math.max(...rms.map(Math.abs)),errors:rms,faces:r.faces.length,edges,conflicts:r.conflicts};
    }
    results.push({stream:m.stream,atom:q.atom,state,nativeAnchor:seed.face,thickness:t,mate:mate.face,
                  defaultThicknessD7:fields.D7.value,graphEdges:G0.candidates.length,
                  stored:check(fields.D2.value),wrong:check(.125)});
   }
  }
  for(const [i,x] of P.sections(entries[s],0).out.entries()){
   if(x.kind!=='partition')continue;
   const blocks=P.sections(entries[s],0).out;
   const bytes=Buffer.from(x.body),raw=X.parse(bytes,true);
   visit(i,'final',raw);
   if(blocks[i+1]?.kind==='deltas'){
    const d=delta(Buffer.from(blocks[i+1].body),{bytes,parsed:raw},X,(g,L)=>
      visit(i,g.id,{...raw,nodes:[...L.values()]}));
    assert(!d.error&&!Object.keys(d.mismatch??{}).length);
   }
  }
 }
}
assert.equal(results.length,8);
const reached=results.filter(q=>q.nativeAnchor!==null);
assert.equal(reached.length,4);
assert(reached.every(q=>Math.abs(q.thickness-q.defaultThicknessD7)<=T));
assert(reached.every(q=>q.stored.residual>.108));
console.log(JSON.stringify(results,null,2));
