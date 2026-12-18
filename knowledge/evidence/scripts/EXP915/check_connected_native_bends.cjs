'use strict';

const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const evidence=p.resolve(__dirname,'..');
const type=q=>p.join(evidence,q);
const old=JSON.parse(execFileSync('node',[type('EXP906/check_sheet_body_atoms.cjs'),root,maps,reader])).find(q=>q.file.startsWith('49282cec'));
const boxes=JSON.parse(execFileSync('python3',['-B',type('EXP911/read_owned_flat_rectangles.py'),root,maps],
 {env:{...process.env,NATIVE:'1'}})).find(q=>q.file===old.file);
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{edgePath}=require(reader+'/src/brep/volume');
const {delta}=require(type('EXP659/delta_with_forks.cjs'));
const G=require(reader+'/src/geom/eval'),{dot,cross,norm,sub,unit,add,mul,dist}=G;
const T=1e-9,watchedBase=1;
const parameters=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_connected_bend_factors.py'),root,maps]));
const want=new Set(old.labels.flatMap(q=>q.matches.map(x=>x[1]))),states=new Map();
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file))continue;
 const raw=fs.readFileSync(p.join(root,file)),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(sha!==old.file)continue;
 const S=P.sections(P.streams(raw)['Contents/Config-0-Partition'],0).out;
 assert.equal(S[0].kind,'partition');
 assert.equal(S[1].kind,'deltas');
 const bytes=Buffer.from(S[0].body),parsed=X.parse(bytes,true);
 const D=delta(Buffer.from(S[1].body),{bytes,parsed},X,(g,L)=>{
  if(want.has(g.id))states.set(g.id,build({...parsed,nodes:[...L.values()]}));
 });
 assert(!D.error&&!Object.keys(D.mismatch??{}).length);
 break;
}
assert.equal(states.size,want.size);
const first=old.labels.find(q=>!q.parents.length);
const [[,firstState,firstBody]]=first.matches;
const stock=states.get(firstState).faces.filter(f=>f.body===firstBody);
const seed=stock.find(f=>f.id===watchedBase).surface;
const opposite=stock.find(f=>f.id===48).surface;
const thickness=Math.abs(dot(seed.n,sub(seed.p,opposite.p)));
assert(opposite.type==='plane'&&Math.abs(dot(seed.n,opposite.n))>1-1e-12);
assert(Math.abs(thickness-.0015)<T);
assert(seed.type==='plane'&&Math.abs(seed.n[2])>1-1e-12);
function range(M,f){
 const E=new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
 return {E,V:[...new Set([...E].flatMap(i=>M.edges.get(i).v??[]))].map(i=>M.vertices.get(i).p)};
}
function coax(a,b){return Math.abs(dot(a.a,b.a))>1-1e-12&&norm(cross(sub(a.p,b.p),a.a))<=T;}
function graph(M,b){
 const F=M.faces.filter(f=>f.body===b),C=F.filter(f=>f.surface.type==='cylinder'),Q=F.filter(f=>f.surface.type==='plane');
 const ranges=new Map(F.map(f=>[f.id,range(M,f)])), candidates=[];
 const onSeed=Q.filter(f=>Math.abs(dot(seed.n,f.surface.n))>1-1e-12&&Math.abs(dot(sub(seed.p,f.surface.p),seed.n))<=T);
 onSeed.sort((a,b)=>ranges.get(b.id).V.length-ranges.get(a.id).V.length);
 assert(onSeed.length>0);
 const [seedFace]=onSeed;
 for(const f of C){
  const I=f.surface;
  if(!C.some(g=>Math.abs(g.surface.r-I.r-thickness)<T&&coax(g.surface,I)))continue;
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
    assert(Math.abs(dot(h,from.surface.n))<1e-10&&Math.abs(dot(d,to.surface.n))<1e-10);
    allowed.push({from:from.id,to:to.id,cyl:f.id,edge,len,radius:I.r,u:I.a,h,d,a:pts[i],b:pts[j]});
   }
   if(allowed.length)candidates.push(allowed[0]);
  }
 }
 return {candidates,ranges,F,base:seedFace.id};
}
function unfold(G0,K){
 const fn=new Map([[G0.base,p=>p]]),depth=new Map([[G0.base,0]]),used=[],conflicts=[];
 for(let step=0;step<G0.F.length;step++){
  let progress=false;
  for(const r of G0.candidates){
   if(!fn.has(r.from))continue;
   const A=fn.get(r.from),a=A(r.a),u=sub(A(add(r.a,r.u)),a),v=sub(A(add(r.a,r.h)),a);
   const L=r.len*(r.radius+K*thickness);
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
const out=[];
for(const r of old.labels){
 const [[,state,body]]=r.matches;
 const part=states.get(state),G0=graph(part,body);
 const box=boxes.resolved.find(x=>x.atom===r.atom&&x.modifier===r.owner);
 const setting=parameters.rows.find(x=>x.atom===r.atom&&x.owner===r.owner);
 const extent=q=>[0,1].flatMap(i=>[Math.min(...q.map(v=>v[i])),Math.max(...q.map(v=>v[i]))]);
 const reference=extent(box.referenceCorners);
 function check(k){
  const o=unfold(G0,k);
  const dev=extent(o.vertices).map((x,i)=>x-reference[i]);
  return {residual:Math.max(...dev.map(Math.abs)),axisErrors:dev,used:o.used,conflicts:o.conflicts,
          selected:o.faces.length,depth:o.depth,vertices:o.vertices.length};
 }
 out.push({atom:r.atom,owner:r.owner,state,base:G0.base,setting,candidates:G0.candidates.length,own:check(setting.factor),half:check(setting.D6),wrong:check(setting.factor+.001)});
}
const fits=out.filter(q=>q.own.residual<=T);
assert.equal(fits.length,7);
const bent=fits.filter(q=>q.own.used.length>0);
assert.equal(bent.length,6);
assert(bent.every(q=>q.half.residual>T&&q.wrong.residual>T&&!q.own.conflicts.length));
assert(bent.some(q=>q.own.depth===2));
console.log(JSON.stringify({file:old.file,toleranceMetres:T,stockThicknessMetres:thickness,states:out},null,2));
