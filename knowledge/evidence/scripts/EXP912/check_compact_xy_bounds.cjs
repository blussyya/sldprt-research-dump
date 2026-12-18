'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require(p.join(__dirname,'../EXP659/delta_with_forks.cjs'));
const args=[root,maps],A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP911/read_owned_flat_rectangles.py'),...args],
  {env:{...process.env,NATIVE:'1'}}));
const O=JSON.parse(execFileSync('node',[p.join(__dirname,'../EXP906/check_sheet_body_atoms.cjs'),...args,reader]));
const compact=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_compact_flat_frames.py'),...args])).rows
 .filter(q=>q.version===16000);
const result=[],seen=new Set(),T=1e-9;

for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file))continue;
 const raw=fs.readFileSync(p.join(root,file)),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(seen.has(sha)||!A.some(q=>q.file===sha))continue;
 seen.add(sha);
 const streams=P.streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
 for(const q of A.filter(x=>x.file===sha)){
  const target=O.find(x=>x.file===sha&&x.stream===q.stream);
  const matches=q.resolved.filter(v=>compact.some(x=>x.file===q.file&&x.stream===q.stream&&x.box===v.body)).flatMap(v=>target.labels.find(r=>r.atom===v.atom&&r.owner===v.modifier).matches.map(t=>[t,v]));
  const nkey=map.streams[q.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
  const parts=P.sections(streams[nkey],0).out;
  function visit(j,id,part){
   const scoped=matches.filter(([[k,s]])=>k===j&&s===id);
   if(!scoped.length)return;
   const M=build(part);
   const topologyWarnings=topology(part).errors.length;
   for(const [[,,body],obs] of scoped){
    const F=M.faces.filter(f=>f.body===body),E=new Set(F.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
    const vi=new Set([...E].flatMap(i=>M.edges.get(i)?.v??[]));
    const V=[...vi].map(i=>M.vertices.get(i).p);
    if(!V.length){result.push({file:q.file,stream:q.stream,atom:obs.atom,id,body,hidden:true});continue;}
    const expected=[0,1].map(k=>obs.referenceCorners.map(v=>v[k]));
    function compare(shift){
      const got=[0,1].map(k=>V.map(v=>v[k]+shift[k]));
      return Math.max(...got.map((x,k)=>Math.max(Math.abs(Math.min(...x)-Math.min(...expected[k])),
         Math.abs(Math.max(...x)-Math.max(...expected[k])))));
    }
    const baseline=compare([0,0]),shifted=compare([1e-6,0]);
    const atom=obs.atom,owner=obs.modifier;
    result.push({file:q.file,stream:q.stream,atom,owner,box:obs.body,id,body,
     vertexCount:V.length,topologyWarnings,boundErrorMetres:baseline,shiftedErrorMetres:shifted});
   }
  }
  for(const [j,x] of parts.entries()){
   if(x.kind!=='partition')continue;
   const bytes=Buffer.from(x.body),parsed=X.parse(bytes,true);
   visit(j,'final',parsed);
   if(parts[j+1]?.kind==='deltas'){
    const d=delta(Buffer.from(parts[j+1].body),{bytes,parsed},X,(g,L)=>visit(j,g.id,{...parsed,nodes:[...L.values()]}));
    assert(!d.error&&!Object.keys(d.mismatch??{}).length);
   }
  }
 }
}
if(compact.length){
 assert.equal(compact.length,18);
 assert.equal(result.length,23);
 const passes=result.filter(x=>x.boundErrorMetres<=T);
 assert.equal(passes.length,3);
 assert(passes.every(x=>x.shiftedErrorMetres>T));
}
console.log(JSON.stringify(result.sort((a,b)=>a.file.localeCompare(b.file)||a.box-b.box||String(a.id).localeCompare(String(b.id))),null,2));
