'use strict';
// EXP-658. Join tangent supports to the earlier native edge without display data.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,owner]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {sections,streams}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP657/delta_values.cjs');
const {execFileSync}=require('node:child_process');
const sel=JSON.parse(owner.endsWith('.xz')?execFileSync('xz',['-dc',owner],{maxBuffer:5e6}):fs.readFileSync(owner));
const source=new Map(sel.rows?sel.rows.map(r=>[r[0]+':'+r[1],r]):sel.records.filter(r=>r[5].isCentre).map(r=>[r[0]+':'+r[1],r]));
const counters={},cases=[],seen=new Set();
const add=(k,n=1)=>{counters[k]=(counters[k]??0)+n;};
const T=1e-9,U=1e-11;
const dot=(a,b)=>a.reduce((n,x,j)=>n+x*b[j],0), sub=(a,b)=>a.map((x,j)=>x-b[j]), near=(a,b)=>Math.hypot(...sub(a,b))<=T;
const parallel=(a,b)=>Math.abs(Math.abs(dot(a,b))-1)<=U;
function axisDistance(x,c,n){
 const w=sub(x,c),h=dot(w,n);return Math.hypot(...w.map((x,k)=>x-h*n[k]));
}
function matching(a,b){
 if(a.type!==b.type)return false;
 if(a.type==='plane')return parallel(a.n,b.n)&&Math.abs(dot(sub(a.p,b.p),a.n))<=T;
 if(a.type==='cylinder')return parallel(a.a,b.a)&&axisDistance(a.p,b.p,b.a)<=T&&Math.abs(a.r-b.r)<=T;
 return false;
}
function support(round, f){
 const s=f.surface;
 if(round.type==='cylinder'&&s.type==='plane'){
   return Math.abs(dot(round.a,s.n))<=U&&Math.abs(Math.abs(dot(sub(round.p,s.p),s.n))-round.r)<=T;
 }
 if(round.type==='torus'){
   if(s.type==='plane')return parallel(round.a,s.n)&&Math.abs(Math.abs(dot(sub(round.c,s.p),s.n))-round.r)<=T;
   if(s.type==='cylinder')return parallel(round.a,s.a)&&axisDistance(round.c,s.p,s.a)<=T&&
     Math.min(Math.abs(s.r-(round.R-round.r)),Math.abs(s.r-(round.R+round.r)))<=T;
 }
 return false;
}
function edges(f){return new Set(f.loops.flatMap(l=>l.coedges.map(e=>e.edge)));}
function shared(a,b){const u=edges(b);return [...edges(a)].filter(id=>u.has(id));}
function mates(model,round){
 return model.faces.filter(f=>f!==round&&shared(f,round).length&&support(round.surface,f));
}
function sourceEdgeOK(e,m,faces){
 let c=e.curve;while(c.type==='trimmed')c=c.basis;
 if(c.type==='line'&&faces.every(f=>f.surface.type==='plane')){
   const v=e.v?.map(x=>m.vertices.get(x)?.p);
   return v?.length===2&&v.every(x=>x)&&!near(...v)&&faces.every(f=>v.every(x=>Math.abs(dot(sub(x,f.surface.p),f.surface.n))<=T));
 }
 if(c.type==='circle'){
  const P=faces.find(f=>f.surface.type==='plane')?.surface,C=faces.find(f=>f.surface.type==='cylinder')?.surface;
  return P&&C&&parallel(c.n,P.n)&&parallel(c.n,C.a)&&axisDistance(c.c,C.p,C.a)<=T&&
    Math.abs(dot(sub(c.c,P.p),P.n))<=T&&Math.abs(c.r-C.r)<=T;
 }
 return false;
}
for(const dir of ['test files new','test files original','test files online']){
 const a=p.join(root,dir);
 for(const file of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(a,file)),h=createHash('sha256').update(bytes).digest('hex'),d=h.slice(0,8);
  if(seen.has(d)||![...source.keys()].some(k=>k.startsWith(d+':')))continue;seen.add(d);
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))), S=streams(bytes);
  for(const s of ix.streams){
   const q=source.get(d+':'+s.id);
   if(!q)continue;
   const A=S[s.name.replace(/-ResolvedFeatures$/i,'-Partition')];
   if(!A){add('noPartition');continue;}
   const part=sections(A,0).out;
   const [a,b]=part;
   if(!a||!b){add('noDelta');continue;}
   const base={bytes:Buffer.from(a.body),parsed:xt.parse(a.body,true)};
   if(base.parsed.error){add('baseError');continue;}
   let before, transition;
   const now=build(base.parsed);
   const out=delta(Buffer.from(b.body),base,xt,(state,live)=>{
     if(before!==undefined||state.header[4])return;
     const t={...base.parsed,nodes:[...live.values()]};
     if(topology(t).errors.length)throw Error('invalid snapshot');
     before=build(t);transition=state.id;
   });
   if(out.error||Object.keys(out.mismatch??{}).length||!before)continue;
   const lit=Buffer.from(S[s.name]), r=lit.readDoubleLE(q[4]);
   const net=!sel.rows, point=net?[0,8,16].map(j=>lit.readDoubleLE(q[4]+q[5].offset+j)):null;
   function findRounds(r0, pointControl){
     if(!Number.isFinite(r0)||r0<=T)return [];
     return now.faces.filter(f=>
       (f.surface.type==='cylinder'||f.surface.type==='torus')&&Math.abs(f.surface.r-r0)<=T&&
       !before.faces.some(g=>g.id===f.id)&&
       (!pointControl||[...edges(f)].some(id=>{
         let c=now.edges.get(id)?.curve;while(c?.type==='trimmed')c=c.basis;
         return c?.type==='circle'&&Math.abs(c.r-r0)<=T&&near(c.c,point);
       })));
   }
   const introduced=findRounds(r,false);
   const rounds=net?findRounds(r,true):introduced;
   add('archivesChecked');
   add('oneIntroducedRoundAtRadius',Number(introduced.length===1));
   add('oneIntroducedRound',Number(rounds.length===1));
   add('withDoubledRadius',Number(findRounds(2*r,net).length>0));
   add('withByteShiftedRadius',[-2,2].filter(n=>findRounds(lit.readDoubleLE(q[4]+n),net).length>0).length);
   if(rounds.length!==1)continue;
   const [round]=rounds, adjacent=now.faces.filter(f=>f!==round&&shared(f,round).length),pair=mates(now,round);
   add('twoTangentFaces',Number(pair.length===2));
   add('controlBroaderAdjacentSet',Number(adjacent.length>2));
   if(pair.length!==2)continue;
   const old=pair.map(f=>before.faces.filter(g=>matching(f.surface,g.surface)));
   add('twoUniqueHistoricalSupports',Number(old.every(x=>x.length===1)));
   if(!old.every(x=>x.length===1))continue;
   const prior=old.map(x=>x[0]), matches=shared(...prior).map(e=>before.edges.get(e)).filter(e=>e&&sourceEdgeOK(e,before,prior));
   const idMatch=prior.every((f,j)=>f.id===pair[j].id);
   const separation=shared(...pair).length===0;
   add('sameSupportIDs',Number(idMatch));
   add('uniqueHistoricalEdge',Number(matches.length===1));
   add('uniqueHistoricalEdgeAndSeparatedFinalSupports',Number(matches.length===1&&separation));
   if(matches.length!==1)continue;
   const [e]=matches;
   if(!net)add('sourceTagEqualsNativeEdgeID',Number(e.id===q[9]||e.displayId===q[9]));
   cases.push([d,s.id,ix.version,transition,net?null:q[6],net?null:q[12][0][1],round.id,round.surface.type,adjacent.length,
     pair.map(x=>x.id), prior.map(x=>x.id),e.id,e.curve.type,separation,net?null:e.id===q[9]||e.displayId===q[9]]);
  }
 }
}
console.log(JSON.stringify({counters,cases:cases.sort()},null,2));
