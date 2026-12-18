'use strict';

// EXP-853. Predict the start profile from archive points before opening either native snapshot.

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(s=>p.resolve(s));
const archive=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_helix_start_frames.py'),root,maps,'--native']));
const variants=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP851/checked-variants.json'),'utf8'));
const basic=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP851/checked-archive.json'),'utf8'));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native'));
const {topology}=require(p.join(reader,'src/parasolid/topology')),{delta}=require('../EXP659/delta_with_forks.cjs');
const {dot,sub,add,cross,mul,unit,dist}=G,flank=Math.sqrt(3)*3/8;
const targets=new Map();

function derive(q,A){
 const r=q.radius,X=q.centre,axis=q.axis,U=unit(sub(q.start,X)),V=cross(axis,U);
 const P=q.save===15000?variants.helices[0].pitch:basic.archive[2];
 const n=q.save===15000?Math.round(variants.helices[0].turns):basic.archive[3];
 function seed(radial,axial){
  return add(add(X,mul(U,radial)),mul(A,axial));
 }
 if(q.save===15000){
  return {pitch:P,turns:n,axis:A,U,V,r,
   seeds:[[25,seed(r,-7*P/8)],[27,seed(r-flank*P,-P/2)],
          [31,seed(r,0)],[37,seed(r-flank*P,-3*P/8)]],centre:X};
 }
 return {pitch:P,turns:n,axis:A,U,V,r,seeds:[[893,seed(r-flank*P,-3*P/8)],[890,seed(r-flank*P,-P/2)]],centre:X};
}
for(const q of archive){
 const H=derive(q,q.axis),bad=derive(q,mul(q.axis,-1));
 targets.set(q.file,{q,H,bad});
}
function compare(c,M){
 const {q,H,bad}=c,r=H.r-flank*H.pitch,result=[],rails=new Map();
 const expected=new Set(H.seeds.map(([k])=>k));
 assert.equal(H.seeds.length,q.save===15000?4:2);
 const knot=[0,0,0];
 for(let j=1;j<8*H.turns;j++)knot.push(j/(8*H.turns),j/(8*H.turns));
 knot.push(1,1,1);
 for(const [id,seed] of H.seeds){
  const e=M.edges.get(id),s=e.curve,v=s.ctrl[0],w=s.ctrl.at(-1);
  assert.equal(s.type,'bspline');
  const same=dist(v,seed),other=bad.seeds.find(t=>t[0]===id)[1],opposite=dist(v,other);
  assert(same<2e-17,JSON.stringify({stage:"seed",save:q.save,id,same,opposite}));
  if(q.save===10000){
   assert(opposite>.0001);
   result.push({edge:id,startError:same,oppositeDirectionError:opposite});
   continue;
  }
  const half=Math.PI/8,sw=Math.cos(half),D=id===25||id===31?H.r:r;
  const axial=dot(sub(seed,H.centre),H.axis);
  const count=16*H.turns+1,weights=Array.from({length:count},(_,i)=>i%2?sw:1);
  const F=weights.map((w,i)=>{
   const g=i*half,R=D/w;
   return add(add(H.centre,mul(H.axis,axial+i*H.pitch/16)),add(mul(H.U,R*Math.cos(g)),mul(H.V,R*Math.sin(g))));
  });
  assert.equal(s.degree,2);assert.deepEqual(s.knots,knot);assert.deepEqual(s.weights,weights);
  assert.equal(s.ctrl.length,F.length);
  const max=Math.max(...s.ctrl.map((v,i)=>dist(v,F[i])));
  const exact=s.ctrl.filter((v,i)=>v.every((x,j)=>Object.is(x,F[i][j]))).length;
  const f32=s.ctrl.filter((v,i)=>v.every((x,j)=>Object.is(Math.fround(x),Math.fround(F[i][j])))).length;
  assert(max<6e-17&&f32===count,JSON.stringify({stage:"profile",save:q.save,id,max,f32,count}));
  rails.set(id,{ctrl:F,weights});
  const endWrong=dist(w,sub(seed,mul(H.axis,H.pitch*H.turns)));
  assert(endWrong>.04,JSON.stringify({stage:"control",id,endWrong}));
  result.push({edge:id,startError:same,archivedEndError:dist(w,F.at(-1)),wrongDirectionEndError:endWrong,
               controls:count,bitExact:exact,float32Exact:f32,maxControlError:max});
 }
 const body=q.save===15000?5547:2;
 const F=M.faces.filter(f=>f.body===body);
 const surfaces=[],caps=[];
 if(q.save===15000){
  assert.equal(F.length,6);
  const sides=[[27,25],[25,31],[31,37],[37,27]];
  for(const pair of sides){
   const f=F.find(f=>f.loops.some(L=>pair.every(id=>L.coedges.some(c=>c.edge===id))));
   assert(f?.surface.type==='bspline');
   const g=f.surface,ctrl=pair.map(id=>rails.get(id).ctrl),weights=pair.map(id=>rails.get(id).weights);
   const C={type:'bspline',du:1,dv:2,ctrl,ku:[0,0,1,1],kv:knot,weights};
   const samples=[];
   for(let u=0;u<=8;u++)for(let v=0;v<=128;v++)samples.push(dist(G.bsplineSurface(g,u/8,v/128).p,G.bsplineSurface(C,u/8,v/128).p));
   const maxSampleError=Math.max(...samples);
   assert(maxSampleError<6e-17);
   surfaces.push({face:f.id,rails:pair,samples:samples.length,maxSampleError});
  }
  for(const f of F.filter(x=>x.surface.type==='plane')){
   const uses=f.loops.flatMap(l=>l.coedges.map(c=>M.edges.get(c.edge)));
   assert.equal(uses.length,4);assert(uses.every(e=>e.curve.type==='line'));
   const v=new Set(uses.flatMap(e=>e.v));
   const out=[];
   for(const [id,C] of rails){
    const N=M.edges.get(id),j=N.v.findIndex(i=>v.has(i));
    assert(j===0||j===1);
    const seed=j?C.ctrl.at(-1):C.ctrl[0];
    out.push([id,j,dist(seed,M.vertices.get(N.v[j]).p),Math.abs(dot(sub(seed,f.surface.p),f.surface.n))]);
   }
   assert(out.every(r=>r[1]===out[0][1]&&r[2]<3e-17&&r[3]<3e-17));
   caps.push({face:f.id,vertices:out});
  }
  assert.equal(surfaces.length,4);assert.equal(caps.length,2);
  assert.equal(F.reduce((n,f)=>n+f.loops.reduce((n,l)=>n+l.coedges.filter(c=>expected.has(c.edge)).length,0),0),8);
 }
 return {file:q.file,save:q.save,state:q.save===15000?6126:7726,rows:result,surfaces,caps};
}

const results=[];
for(const folder of ['test files original','test files new','test files online']){
 const d=p.join(root,folder);
 for(const file of fs.readdirSync(d,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(d,file)),h=createHash('sha256').update(raw).digest('hex'),x=targets.get(h);
  if(!x)continue;
  targets.delete(h);
  const meta=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),A=P.streams(raw);
  const name=meta.streams[x.q.stream].name.replace(/-ResolvedFeatures$/,'-Partition'),S=P.sections(A[name],0).out;
  for(const [i,s] of S.entries()){
   if(s.kind!=='partition'||S[i+1]?.kind!=='deltas')continue;
   const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
   assert(!parsed.error);
   const q=delta(Buffer.from(S[i+1].body),{bytes,parsed},XT,(g,live)=>{
    if(g.id!==(x.q.save===15000?6126:7726))return;
    const N={...parsed,nodes:[...live.values()]};
    assert.deepEqual(topology(N).errors,[]);
    results.push(compare(x,build(N)));
   });
   assert(!q.error&&!Object.keys(q.mismatch??{}).length,JSON.stringify(q.error??q.mismatch));
  }
 }
}
assert.equal(targets.size,0);assert.equal(results.length,2);
console.log(JSON.stringify(results.sort((a,b)=>a.file.localeCompare(b.file))));
