'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),ass=require('node:assert/strict'),{createHash}=require('node:crypto');
const [root,maps,reader,report]=process.argv.slice(2).map(s=>p.resolve(s));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native'));
const want=new Map(),out=[];
for(const [a,b] of JSON.parse(fs.readFileSync(report))){
 if(!want.has(a.file))want.set(a.file,[]);
 want.get(a.file).push({file:a.file,stream:a.stream,code:a.code,sourceSketch:a.sketch,extrude:a.extrude,
                       refs:[a.reference,b.reference],keys:[a.segment,b.segment],choices:[a.choices,b.choices]});
}
function names(model,key){
 const M=new Map(model.nodes.map(n=>[n.index,n])),out=new Map();
 for(const n of M.values()){
  if(n.type!==81||M.get(M.get(n.values.definition)?.values.identifier)?.values.string!==key)continue;
  const v=n.values.fields.flatMap(i=>M.get(i)?.type===82?Array.from(M.get(i).values.values):[]);
  const node=M.get(n.values.owner);
  if(!node)continue;
  const id=key==='FACE_ID_2001'?(node.values.section_node_id??node.values.node_id):node.index;
  if(!out.has(id))out.set(id,[]);
  out.get(id).push(v);
 }
 return out;
}
function matrix(q){
 const v=[];
 for(let i=0;i<q.length;i++)for(let j=i+1;j<q.length;j++)v.push(G.dist(q[i],q[j]));
 return v;
}
const maxDiff=(a,b)=>Math.max(...a.map((x,i)=>Math.abs(x-b[i])));
function scan(model,queries,stage){
 const B=names(model,'LAST_BODY_MODIFYING_FEATURE_ID'),matches=new Map();
 for(const q of queries){
  const ids=[...B].filter(([,v])=>v.some(t=>t[0]===q.extrude)).map(([id])=>id);
  if(ids.length)matches.set(q,ids);
 }
 if(!matches.size)return;
 const M=build(model),F=names(model,'FACE_ID_2001');
 for(const [q,ids] of matches){
  const caps=M.faces.filter(f=>ids.includes(f.body)&&f.surface.type==='plane'&&
   (F.get(f.displayId)??[]).some(k=>k[1]===q.extrude));
  const R=[];
  for(const A of q.choices[0])for(const B of q.choices[1]){
   const left=A[3],right=B[3],ends=G.sub(left[1],left[0]),shifted=[left[0],G.add(left[1],G.mul(G.unit(ends),1e-6))];
   function search(L,V){
    const Y=matrix([...L,...V]),l0=Y[0],l1=Y[5],candidates=[];
    for(const f of caps)for(const [loop,L0]of f.loops.entries()){
     const edges=[...new Set(L0.coedges.map(x=>x.edge))].map(id=>M.edges.get(id));
     const Q=edges.filter(e=>(e.curve.type==='trimmed'?e.curve.basis:e.curve).type==='line'&&e.v?.length===2)
                  .map(e=>[e.id,e.v.map(i=>M.vertices.get(i).p)]);
     for(const [a,U]of Q)for(const [b,V0]of Q){
      if(a===b||Math.abs(G.dist(...U)-l0)>1e-9||Math.abs(G.dist(...V0)-l1)>1e-9)continue;
      let e=Infinity;
      for(const u of [U,U.slice().reverse()])for(const v of [V0,V0.slice().reverse()])
       e=Math.min(e,maxDiff(Y,matrix([...u,...v])));
      candidates.push({cap:f.id,loop,edges:[a,b],error:e});
     }
    }
    return candidates;
   }
   const candidates=search(left,right),negative=search(shifted,right);
   const choice=[A,B].map(([index,pNumber,second],i)=>({index,pNumber,second,
                 first:pNumber===q.keys[i],alternate:second===q.keys[i]}));
   R.push({choice,matches:candidates.filter(r=>r.error<=1e-9), tested:candidates.length,alternatedLengthMatches:negative.filter(r=>r.error<=1e-9).length,
           least:candidates.length?Math.min(...candidates.map(q=>q.error)):null});
  }
  q.states.push({stage,ids,cap:caps.map(f=>[f.id,(F.get(f.displayId)??[]).filter(k=>k[1]===q.extrude).map(k=>k[0])]),paired:R});
 }
}
for(const group of ['new','online','original']){
 const dir=p.join(root,'test files '+group);
 if(!fs.existsSync(dir))continue;
 for(const n of fs.readdirSync(dir,{recursive:true})){
  if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,n)),h=createHash('sha256').update(raw).digest('hex'),Rows=want.get(h);
  if(!Rows)continue;
  want.delete(h);
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))), all=P.streams(raw),by=new Map();
  for(const q of Rows){
   q.states=[];
   if(!by.has(q.stream))by.set(q.stream,[]);
   by.get(q.stream).push(q);
  }
  for(const [i,Q]of by){
   const name=ix.streams[i].name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!all[name])continue;
   const S=P.sections(all[name],0).out;
   for(const [j,s]of S.entries()){
    if(s.kind!=='partition')continue;
    const b=Buffer.from(s.body),model=XT.parse(b,true);
    ass(!model.error);
    scan(model,Q,j+':final');
    if(S[j+1]?.kind!=='deltas')continue;
    const k=delta(Buffer.from(S[j+1].body),{bytes:b,parsed:model},XT,(g,live)=>{
     scan({...model,nodes:[...live.values()]},Q,j+':'+g.id);
    });
    ass(!k.error);
   }
  }
  for(const q of Rows){
   const {choices,...safe}=q;out.push(safe);
  }
 }
}
ass(!want.size);
console.log(JSON.stringify(out,null,2));
