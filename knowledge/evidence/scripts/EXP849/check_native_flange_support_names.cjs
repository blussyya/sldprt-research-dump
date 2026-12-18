'use strict';

// EXP-849. Join the saved name copies to the earlier stock, then compare the edge IDs.

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const records=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_flange_support_names.py'),root,maps]));
const known=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP848/checked-native.json'),'utf8'));
const targets=new Map(records.map(q=>[q.file,q]));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const score=[],fields=[];
const key=(a,b,c)=>[a,b,c].join(':');
const same=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);

function check(Q,live,parsed){
 const nodes=[...live.values()],X={...parsed,nodes};
 assert.deepEqual(topology(X).errors,[]);
 const M=build(X),N=new Map(nodes.map(n=>[n.index,n])),body=new Map(),names=new Map();
 for(const n of nodes.filter(v=>v.type===81)){
  const tag=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(tag)){
   const a=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(a.length===1){
    if(!body.has(n.values.owner))body.set(n.values.owner,{});
    body.get(n.values.owner)[tag]=a[0];
   }
  }
 }
 const ids=[...body].filter(([,r])=>r.ATOM_ID_2001===Q.atom&&r.LAST_BODY_MODIFYING_FEATURE_ID===Q.owner);
 assert.equal(ids.length,1);
 const [b]=ids[0],F=M.faces.filter(f=>f.body===b),byFace=new Set(F.map(f=>f.id)),fin=new Map(),at=new Map();
 for(const n of nodes.filter(v=>v.type===81)){
  const tag=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(tag!=='FACE_ID_2001')continue;
  const o=N.get(n.values.owner),a=N.get(n.values.fields[2])?.values?.values;
  if(o?.type!==14||!byFace.has(o.values.node_id)||!a||a.length<5)continue;
  const k=o.values.node_id;
  if(!names.has(k))names.set(k,new Set());
  names.get(k).add(key(a[1],a[2],a[4]));
 }
 for(const f of F)for(const l of f.loops)for(const c of l.coedges){
  if(!fin.has(c.edge))fin.set(c.edge,[]);
  fin.get(c.edge).push([f.id,c.sense]);
  for(const v of M.edges.get(c.edge)?.v??[]){
   if(!v)continue;
   if(!at.has(v))at.set(v,new Set());
   at.get(v).add(f.id);
  }
 }
 const E=[];
 for(const [i,r] of fin){
  const e=M.edges.get(i);
  if(r.length!==2||e.curve.type!=='line'||e.v?.length!==2||e.v.some(v=>!v))continue;
  const P=r.find(q=>q[1]),N=r.find(q=>!q[1]);
  if(P&&N)E.push([i,P[0],N[0],...e.v.map(v=>at.get(v))]);
 }
 const match=(links,stamp=0,shift=0,onlyKey=false)=>{
  const has=(set,w)=>onlyKey?[...set??[]].some(t=>t.endsWith(':'+w)):set?.has(w);
  const use=(set,w)=>[...set].some(i=>has(names.get(i),w));
  const x=links.map(([,j,t,k])=>onlyKey?k+shift:key(j,t+stamp,k+shift)),forward=[],reverse=[],unordered=[],finSwapOnly=[];
  for(const [i,p,n,s,t] of E){
   const a=names.get(p),b=names.get(n);
   if(!a||!b)continue;
   const f=has(a,x[0])&&has(b,x[1]),r=has(b,x[0])&&has(a,x[1]),l=use(s,x[2])&&use(t,x[3]),h=use(t,x[2])&&use(s,x[3]);
   if(f&&l)forward.push(i);
   if(r&&h)reverse.push(i);
   if(r&&l)finSwapOnly.push(i);
   if((f||r)&&(l||h))unordered.push(i);
  }
  const sort=a=>a.sort((x,y)=>x-y);
  return {forward:sort(forward),reverse:sort(reverse),unordered:sort(unordered),finSwapOnly:sort(finSwapOnly)};
 };
 const results=Q.groups.map(group=>group.map(r=>{
  const m=match(r.links),s=match(r.links,1),k=match(r.links,0,1);
  assert.equal(s.unordered.length,0);
  return {start:r.start,native:m,keyShift:k.unordered,keyOnly:match(r.links,0,0,true).unordered};
 }));
 const controls=known.find(q=>q.file===Q.file).rows.map(x=>x.oldEdge);
 assert.equal(controls.length,results.length);
 const d=Q.file.slice(0,8);
 if(Q.save===14000){
  for(const [j,rows] of results.entries())for(const [k,r] of rows.entries()){
   assert(same(r.native.forward,[controls[j]]));
   assert(same(r.native.unordered,[controls[j]]));
   assert.equal(r.native.reverse.length,0);
   assert.equal(r.keyShift.length,0);
   const a=Q.groups[j][k].links;
   assert(a.every((r,i)=>same(r.slice(1,4),Q.groups[j][0].links[i].slice(1,4))));
   for(const [off] of a){
    fields.push([d,Q.stream,off,off+4,'flangeSource.namedFaceOwner'],
                [d,Q.stream,off+4,off+8,'flangeSource.namedFaceStamp'],
                [d,Q.stream,off+8,off+12,'flangeSource.namedFaceKey']);
   }
  }
 }else{
  for(const row of results[0]){
   assert(same(row.native.unordered,[124,125]));
   assert(same(row.keyOnly,[4,123,124,125]));
  }
  const [f,g,h]=results[0].map(x=>x.native);
  assert(same(f.forward,[124])&&f.reverse.length===0&&f.finSwapOnly.includes(controls[0]));
  for(const r of [g,h])assert(same(r.forward,[125])&&r.reverse.length===0);
 }
 return {file:Q.file,earlier:Q.earlier,atom:Q.atom,edgeIds:controls,results};
}

for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,f)),h=createHash('sha256').update(raw).digest('hex'),Q=targets.get(h);
  if(!Q)continue;
  targets.delete(h);
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  const key=M.streams[Q.stream].name.replace(/-ResolvedFeatures$/,'-Partition'),all=P.streams(raw);
  const Z=P.sections(all[key],0).out;
  for(const [i,s] of Z.entries()){
   if(s.kind!=='partition'||Z[i+1]?.kind!=='deltas')continue;
   const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
   assert(!parsed.error);
   const r=delta(Buffer.from(Z[i+1].body),{bytes,parsed},XT,(g,live)=>{
    if(g.id===Q.earlier)score.push(check(Q,live,parsed));
   });
   assert(!r.error&&!Object.keys(r.mismatch??{}).length,JSON.stringify(r.error??r.mismatch));
  }
 }
}
assert.equal(targets.size,0);assert.equal(score.length,2);
console.log(JSON.stringify({score:score.sort((x,y)=>x.file.localeCompare(y.file)),fields:fields.sort((a,b)=>a[2]-b[2])}));
