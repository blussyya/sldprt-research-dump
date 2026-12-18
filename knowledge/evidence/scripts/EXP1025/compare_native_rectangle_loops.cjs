'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const [root,maps,reader,report,tablePath]=process.argv.slice(2).map(x=>p.resolve(x));
const {delta}=require('../EXP659/delta_with_forks.cjs'), P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native');
const {execFileSync}=require('node:child_process');
const old=new Map(JSON.parse(execFileSync('xz',['-dc',tablePath])).rows.map(q=>[q.stream,q.closest.differences]));
const expect={23:33,39:50};
const R=JSON.parse(fs.readFileSync(report)).rows,eps=1e-9;
const distP=pts=>pts.flatMap((a,i)=>pts.slice(i+1).map(b=>Math.hypot(...a.map((x,j)=>x-b[j])))).sort((a,b)=>a-b);
function tuple(model,key, face){
 const M=new Map(model.nodes.map(n=>[n.index,n])),out=new Map();
 for(const n of M.values()){
  if(n.type!==81||M.get(M.get(n.values.definition)?.values.identifier)?.values.string!==key)continue;
  const vals=n.values.fields.flatMap(i=>M.get(i)?.type===82?Array.from(M.get(i).values.values):[]);
  const o=M.get(n.values.owner);if(!o)continue;
  const index=face?o.values.section_node_id??o.values.node_id:o.index;
  if(!out.has(index))out.set(index,[]);
  out.get(index).push(vals);
 }
 return out;
}
function check(model,Q, stage){
 const A=tuple(model,'LAST_BODY_MODIFYING_FEATURE_ID',false);
 const named=tuple(model,'FACE_ID_2001',true),M=build(model);
 if(M.faces.length===0)return;
 for(const f of M.faces){
  if(f.surface.type!=='plane')continue;
  const last=new Set((A.get(f.body)??[]).map(v=>v[0])), names=new Set((named.get(f.displayId)??[]).map(v=>v[1]));
  for(const [loop,l]of f.loops.entries()){
   const ids=[...new Set(l.coedges.map(c=>c.edge))];if(ids.length!==4)continue;
   const E=ids.map(id=>M.edges.get(id));if(E.some(e=>(e.curve.type==='trimmed'?e.curve.basis:e.curve).type!=='line'||e.v?.length!==2))continue;
   const pts=[...new Set(E.flatMap(e=>e.v))].map(i=>M.vertices.get(i).p);if(pts.length!==4)continue;
   const V=distP(pts);
   for(const q of Q){
    const err=Math.max(...V.map((v,i)=>Math.abs(v-q.D[i])));
    if(q.alternative && names.has(expect[q.sketch]) &&
       Math.max(...V.map((v,i)=>Math.abs(v-q.alternative[i])))<=eps)q.wrongCurrentWidthHits++;
    if(err>eps)continue;
    const moved=Math.max(...V.map((v,i)=>Math.abs(v-q.neg[i])));
    q.matches.push({stage,face:f.id,loop,body:f.body,errorMetres:err,changedWidthErrorMetres:moved,
                    naming:[...names].sort((a,b)=>a-b),last:[...last].sort((a,b)=>a-b)});
   }
  }
 }
}
const want=R[0].file,done=[];
for(const n of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,n));
 if(createHash('sha256').update(raw).digest('hex')!==want)continue;
 const doc=P.streams(raw,{inflateRaw:z.inflateRawSync,inflate:z.inflateSync});
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,want+'.json.gz'))));
 for(const row of R){
  const name=map.streams[row.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
  const Q=row.rows.map(v=>{
   const L=v.lines.slice(1,5);assert.deepEqual(L,[[0,3],[0,2],[2,1],[3,1]]);
   const pts=v.coords.slice(0,4),a=distP(pts);
   assert(Math.abs(a[0]-v.valueMetres)<eps||Math.abs(a[2]-v.valueMetres)<eps);
   const adj=pts.map(([x,y])=>[x,y+(y>0?0.5e-6:-0.5e-6)]);
   const shift=(old.get(row.stream)??[]).filter(([k])=>k[0]===v.feature);
   assert(shift.length<=1);
   const alternative=shift.length ? distP(pts.map(([x,y])=>[x,y-(y>0 ? .5 : -.5)*shift[0][3]])) : null;
   const verticalErrorMetres=Math.abs(v.valueMetres-v.measured.sgPntPntVertDist);
   return {sketch:v.feature,widthAt:v.valueAt,verticalErrorMetres,D:a,neg:distP(adj),alternative,
           testedCurrentWidth:!!alternative,wrongCurrentWidthHits:0,matches:[]};
  });
  const sections=P.sections(doc[name],0).out;
  for(const [i,s]of sections.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),model=XT.parse(bytes,true);assert(!model.error);
   check(model,Q,i+':head');
   if(sections[i+1]?.kind!=='deltas')continue;
   const t=delta(Buffer.from(sections[i+1].body),{bytes,parsed:model},XT,(g,live)=>
    check({...model,nodes:[...live.values()]},Q,i+':'+g.id));
   assert(!t.error);
  }
  done.push({file:want,stream:row.stream,parameters:Q.map(({D,neg,alternative,...x})=>x)});
 }
 break;
}
assert.equal(done.length,R.length);
console.log(JSON.stringify(done,null,1));
