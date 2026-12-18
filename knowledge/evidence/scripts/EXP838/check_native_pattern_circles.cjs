'use strict';

// EXP-838. Match source sketch circles to the owning cut's native cylinders and trim rings.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {execFileSync}=require('node:child_process'),{createHash}=require('node:crypto');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {owner}=require('../EXP812/check_native_stop_fillet.cjs');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const Q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_parallel_pattern_lists.py'),root,maps,'original','-']));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const B=1e-9,A=1e-10;
const dot=(a,b)=>a.reduce((v,x,j)=>v+x*b[j],0);
const sub=(a,b)=>a.map((x,j)=>x-b[j]),add=(a,b)=>a.map((x,j)=>x+b[j]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.hypot(...a);

function compare(M,body,shift,radiusChange){
 const near=(a,b)=>Math.abs(a-b)<=B;
 const F=M.faces.filter(v=>v.body===body);
 const C=F.filter(v=>v.surface.type==='cylinder');
 const incidence=new Map();
 for(const f of F)for(const L of f.loops)for(const q of L.coedges){
  if(!incidence.has(q.edge))incidence.set(q.edge,new Set());
  incidence.get(q.edge).add(f);
 }
 const result=[];
 for(const [slot,key,uv,r] of Q.geometry.circles){
  if(r<=B)continue;
  const c=add(Q.geometry.origin,[uv[0]+shift,uv[1],0]),n=Q.geometry.normal;
  const hits=[];
  for(const f of C){
   const S=f.surface,a=norm(cross(sub(c,S.p),n)),err=Math.max(a,Math.abs(S.r-r-radiusChange));
   if(err>B||Math.abs(Math.abs(dot(S.a,n))-1)>A)continue;
   const rings=[];
   for(const id of new Set(f.loops.flatMap(L=>L.coedges.map(q=>q.edge)))){
    const e=M.edges.get(id),E=e?.curve;
    if(E?.type!=='circle'||!near(E.r,r+radiusChange)||Math.abs(Math.abs(dot(E.n,n))-1)>A||
      norm(cross(sub(E.c,c),n))>B)continue;
    const cap=[...incidence.get(id)].filter(g=>g.surface.type==='plane'&&
              Math.abs(Math.abs(dot(g.surface.n,n))-1)<=A);
    if(cap.length!==1)continue;
    rings.push({edge:id,plane:cap[0].id,atSketchPlane:near(dot(sub(E.c,c),n),0),
                offset:Math.abs(dot(sub(E.c,c),n)),full:!(e.v??[]).some(Boolean)});
   }
   hits.push({face:f.id,maxMetres:err,rings});
  }
  if(hits.length)result.push({slot,key,hits});
 }
 return {faces:F.length,cylinders:C.length,result};
}

let found=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(found||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const data=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(data).digest('hex');
  if(h!==Q.file)continue;
  found=true;
  const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[Q.stream];
  const all=streams(data),P=sections(all[map.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(P.error)throw Error('partition framing');
  const seen=new Map(),out=[];
  const run=(V,id,next)=>{
   const W=owner(V),want=[...W].filter(([,k])=>k.LAST_BODY_MODIFYING_FEATURE_ID===Q.cut);
   const earlier=seen.get(id);
   if(!want.length&&!earlier)return;
   if(topology(V).errors.length)throw Error('native topology failure at '+id);
   const M=build(V);
   for(const [body,attr] of want){
    const c=compare(M,body,0,0);
    const shifted=compare(M,body,1e-6,0).result.length;
    const widened=compare(M,body,0,1e-6).result.length;
    const r={state:id,body,owner:Q.cut,atom:attr.ATOM_ID_2001,preceding:next,shifted,widened,...c};
    if(next)seen.set(next,{record:r,body});
    out.push(r);
   }
   if(earlier){
    const {record:r,body}=earlier;
    const a=W.get(body);
    if(!a)throw Error('missing predecessor body at '+id);
    r.before={state:id,atom:a.ATOM_ID_2001,owner:a.LAST_BODY_MODIFYING_FEATURE_ID,...compare(M,body,0,0)};
   }
  };
  for(const [j,b] of P.out.entries()){
   if(b.kind!=='partition')continue;
   const bytes=Buffer.from(b.body),parsed=XT.parse(bytes,true);
   if(parsed.error)throw Error('native parse failure');
   run(parsed,'final:'+j,null);
   const e=P.out[j+1];
   if(e?.kind!=='deltas')continue;
   const x=delta(Buffer.from(e.body),{bytes,parsed},XT,(g,live)=>{
    if(g.prev===0&&g.header[4]===0){
     const prior=out.find(r=>r.state==='final:'+j);
     if(prior)seen.set(g.id,{record:prior,body:prior.body});
    }
    run({...parsed,nodes:[...live.values()]},g.id,g.to);
   });
   if(x.error||Object.keys(x.mismatch??{}).length)throw Error(JSON.stringify(x.error??x.mismatch));
  }
  if(out.length!==1)throw Error('wrong number of owning native states');
  const [r]=out;
  const translated=Q.rows.filter(w=>w.result==='translated').map(w=>w.targetSlot);
  const slots=[...new Set([0,1,18,...translated])].sort((a,b)=>a-b);
  if(r.owner!==330||r.atom!==112||r.before?.state!==6997||r.before.owner!==383||r.before.atom!==115||
      r.before.result.length||r.cylinders-r.before.cylinders!==26||JSON.stringify(r.result.map(q=>q.slot))!==JSON.stringify(slots)||
      r.shifted||r.widened||r.result.some(t=>t.hits.length!==1)||
      r.result.some(t=>t.hits.some(q=>q.rings.length!==2||
          q.rings.filter(y=>y.atSketchPlane).length!==1||
          q.rings.some(y=>Math.abs(y.offset-(y.atSketchPlane?0:0.003175))>B)))||
      r.result.filter(t=>t.hits[0].rings.every(y=>y.full)).length!==9)
   throw Error('wrong native cut support or cap trim');
  console.log(JSON.stringify({file:Q.file,sketch:Q.sketch,cut:Q.cut,states:out}));
 }
}
if(!found)throw Error('missing part');
