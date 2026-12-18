'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(s=>p.resolve(s));
const q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_imported_datums.py'),root,maps],
                                 {env:{...process.env,NATIVE:'1'}}));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs'),G=require(reader+'/src/geom/eval');
const trace=q.rows.map(({name,owner})=>({name,owner,parallel:0,closest:null,matches:0}));
const checked=[];
let states=0;
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name));
 if(createHash('sha256').update(raw).digest('hex')!==q.file)continue;
 const A=P.streams(raw),rf=A['Contents/Config-0-ResolvedFeatures'];
 for(const f of q.checkedOffsetFrames){
  const s=P.sections(rf,f.cacheAt).out[0];assert.equal(s.kind,'plain');
  const X=XT.parse(s.body,true);assert(!X.error&&topology(X).errors.length===0);
  const M=build(X);
  assert.equal(M.faces.length,1);
  assert.equal(M.faces[0].surface.type,'plane');
  checked.push({...f,nativeBytes:s.body.length,loops:M.faces[0].loops.length,
                edges:M.faces[0].loops.reduce((a,l)=>a+l.coedges.length,0)});
 }
 const S=P.sections(A['Contents/Config-0-Partition'],0).out;
 const inspect=(X,state,j)=>{
  assert(!X.error&&topology(X).errors.length===0);
  const M=build(X);states++;
  for(const f of M.faces.filter(f=>f.surface.type==='plane'))for(const [i,r] of trace.entries()){
   const n=q.native.normals[i],t=q.native.translations[i];
   if(Math.abs(Math.abs(G.dot(n,f.surface.n))-1)>1e-12)continue;
   r.parallel++;
   const residual=Math.abs(G.dot(n,f.surface.p)+t);
   if(residual<=1e-9)r.matches++;
   if(!r.closest||r.closest.residual>residual)r.closest={section:j,state,face:f.id,body:f.body,residual};
  }
 };
 for(const [j,s] of S.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
  inspect(parsed,'final',j);
  if(S[j+1]?.kind!=='deltas')continue;
  const d=delta(Buffer.from(S[j+1].body),{bytes,parsed},XT,(g,L)=>inspect({...parsed,nodes:[...L.values()]},g.id,j));
  assert(!d.error&&!Object.keys(d.mismatch??{}).length,d.error);
 }
 break;
}
assert.equal(states,17);
assert.equal(checked.length,14);
assert.deepEqual(trace.map(r=>r.parallel),[50,33,42]);
assert(trace.every(r=>r.matches===0&&r.closest.residual>.02));
const {native,checkedOffsetFrames,...archive}=q;
console.log(JSON.stringify({archive,states,checked,trace},null,2));
