'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const work=p.resolve(__dirname,'..');
const E=q=>p.join(work,q);
const targets=JSON.parse(execFileSync('python3',['-B',E('EXP918/read_legacy_flat_frames.py'),root,maps],
 {env:{...process.env,NATIVE:'1'}}));
const linked=JSON.parse(execFileSync('node',[E('EXP906/check_sheet_body_atoms.cjs'),root,maps,reader]));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{delta}=require(E('EXP659/delta_with_forks.cjs'));
const G=require(reader+'/src/geom/eval'),{dot,add}=G,T=1e-9;
const output=[],already=new Set();
for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(already.has(sha)||!targets.some(q=>q.file===sha))continue;
 already.add(sha);
 const entries=P.streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 for(const q of linked.filter(x=>x.file===sha)){
  const n=map.streams[q.stream].name;
  const parts=P.sections(entries[n.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
  const sets=targets.filter(x=>x.file===sha&&x.stream===q.stream);
  const rows=sets.flatMap(r=>q.labels.find(x=>x.atom===r.atom&&x.owner===r.owner).matches.map(x=>[r,x]));
  function visit(j,s,M0){
   const check=rows.filter(([,a])=>a[0]===j&&a[1]===s);
   if(!check.length)return;
   const M=build(M0);
   for(const [r,[,,id]]of check){
    const F=M.faces.filter(f=>f.body===id),V=F.filter(f=>f.surface.type==='plane');
    const axes=[0,1,2].map(i=>r.matrix.map(u=>u[i]));
    function test(A,t){
     const normal=A[2];
     const all=V.filter(f=>Math.abs(dot(normal,f.surface.n))>1-1e-12);
     return {planes:all.length,matches:all.filter(f=>Math.abs(dot(normal,f.surface.p)+t[2])<=T).map(f=>f.id),
              minDistanceMetres:all.length?Math.min(...all.map(f=>Math.abs(dot(normal,f.surface.p)+t[2]))):null};
    }
    const ref=test(axes,r.translation),wrong=test(r.matrix,r.translation),omitted=test(axes,[0,0,0]);
    const near=F.flatMap(f=>f.loops.flatMap(l=>l.coedges.flatMap(c=>M.edges.get(c.edge).v??[])));
    const pts=[...new Set(near)].map(i=>add(axes.map(u=>dot(u,M.vertices.get(i).p)),r.translation));
    const B=r.referenceCorners,x=B?[0,1].flatMap(n=>[Math.min(...B.map(v=>v[n])),Math.max(...B.map(v=>v[n]))]):null;
    const Y=[0,1].flatMap(n=>[Math.min(...pts.map(v=>v[n])),Math.max(...pts.map(v=>v[n]))]);
    output.push({file:sha,stream:q.stream,atom:r.atom,state:s,body:id,hasRectangle:r.hasRectangle,planarPose:ref,transposed:wrong,zeroTranslation:omitted,
      boxResidualMetres:x?Math.max(...Y.map((v,i)=>Math.abs(v-x[i]))):null});
   }
  }
  for(const [j,p]of parts.entries()){
   if(p.kind!=='partition')continue;
   const bytes=Buffer.from(p.body),parsed=X.parse(bytes,true);
   visit(j,'final',parsed);
   if(parts[j+1]?.kind==='deltas'){
    const d=delta(Buffer.from(parts[j+1].body),{bytes,parsed},X,(g,L)=>visit(j,g.id,{...parsed,nodes:[...L.values()]}));
    assert(!d.error&&!Object.keys(d.mismatch??{}).length);
   }
  }
 }
}
assert.equal(output.length,20);
assert.equal(output.filter(q=>q.hasRectangle).length,8);
console.log(JSON.stringify(output.sort((a,b)=>a.stream-b.stream||a.atom-b.atom),null,2));
