'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,input]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map();
for(const row of JSON.parse(fs.readFileSync(input,'utf8')).rows){if(row[0]!=='c613782b')continue;if(!W.has(row[0]))W.set(row[0],[]);W.get(row[0]).push(row);}
const T=1e-9,out=[],stats={};
const add=(k,v=1)=>stats[k]=(stats[k]??0)+v;
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const plus=(a,b)=>a.map((x,j)=>x+b[j]);
const norm=a=>Math.hypot(...a);
const dist=(a,b)=>norm(sub(a,b));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const scale=(a,s)=>a.map(x=>x*s);
const finite=a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite);
function edgeTrims(parsed,nodes){
 const V=new Map(nodes.map(n=>[n.index,n]));

 const result=[],attrs=new Map();
 for(const row of nodes.filter(n=>n.type===81)){
   const def=V.get(row.values.definition),id=V.get(def?.values?.identifier);
   if(def?.type!==80||id?.type!==79)continue;
   const key=id.values.string;
   if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
   const value=row.values.fields.flatMap(ref=>{
     const nd=V.get(ref);
     return nd?.type===82?Array.from(nd.values.values??[]):[];
   });
   if(!attrs.has(row.values.owner))attrs.set(row.values.owner,[]);
   attrs.get(row.values.owner).push([key,value]);
 }

 if(topology({...parsed,nodes}).errors.length)throw Error('native graph error');
 for(const e of nodes.filter(v=>v.type===16)){
  const f=V.get(e.values.fin),g=V.get(f?.values?.other),c=V.get(e.values.curve);
  if(!c)continue;
  const p=V.get(V.get(f?.values?.vertex)?.values?.point)?.values?.pvec;
  const q=V.get(V.get(g?.values?.vertex)?.values?.point)?.values?.pvec;
  if(!finite(p)||!finite(q)||dist(p,q)<=T)continue;
  if(c.name!=='LINE')continue;
  const v=c.values.direction,a=c.values.pvec;
  if(!finite(v)||!finite(a)||norm(v)<1e-12)continue;
  const u=scale(v,1/norm(v));
  if(norm(cross(sub(p,a),u))>T||norm(cross(sub(q,a),u))>T)continue;

 const face=[f,g].map(k=>V.get(V.get(k?.values.loop)?.values.face));
 const shells=face.map(k=>V.get(k?.values.shell)?.values.body);
 const unique=[...new Set(shells)];
 const sources=[...new Set([e.index,...face.map(k=>k?.index),...unique])].filter(x=>x!==undefined).map(x=>[x,V.get(x)?.type,attrs.get(x)??[]]);
 result.push([e.index,e.values.node_id,e.values.owner,sources,[p,q],a,u]);

 }
 return result;
}
function supports(arch,native,shift){
 const [A,B]=arch.map(x=>plus(x,shift));
 if(dist(A,B)<=T)return [];
 return native.filter(([, , , , ,p,v])=>p&&v&&norm(cross(sub(A,p),v))<=T&&norm(cross(sub(B,p),v))<=T)
      .map(r=>r.slice(0,4));
}
function compare(arch,native,shift){
 const [A,B]=arch.map(x=>plus(x,shift));
 if(dist(A,B)<=T)return [];
 return native.filter(([, , , , [a,b]])=>dist(A,a)<=T&&dist(B,b)<=T||dist(A,b)<=T&&dist(B,a)<=T).map(r=>r.slice(0,4));
}
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),sha=createHash('sha256').update(raw).digest('hex'),d=sha.slice(0,8);
  if(!W.has(d))continue;
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  if(M.sha!==sha)throw Error('fixture identity');
  for(const [_,i,c,owner,name,_header,L] of W.get(d)){
  if(M.streams[i].name!==name||M.version!==c)throw Error('archive scope');
  const streams=P.streams(raw),rootName=name.replace(/-ResolvedFeatures$/,'');
  const native=[];
  for(const kind of ['Partition','GhostPartition']){
   const b=streams[rootName+'-'+kind];
   if(!b)continue;
   const ps=P.sections(b,0).out;
   for(let j=0;j<ps.length;j++){
    if(ps[j].kind!=='partition')continue;
    const source=Buffer.from(ps[j].body),tree=xt.parse(source,true);
    if(tree.error)throw Error('native partition parse error');
    native.push([kind,'final',null,edgeTrims(tree,tree.nodes)]);
    const follow=ps[j+1];
    if(follow?.kind!=='deltas')continue;
    const rep=delta(Buffer.from(follow.body),{bytes:source,parsed:tree},xt,(stage,live)=>native.push([
       kind,stage.header[4]?'fork':'main',stage.id,edgeTrims(tree,[...live.values()])
    ]));
    if(rep.error||Object.keys(rep.mismatch??{}).length)throw Error('native history error');
   }
  }
  const rows=[];
  for(const [at,Pno,id,u,v,xy] of L){
   add('checkedCurves');
   const found=[],onSupport=[];
   for(const [part,phase,stage,records] of native){
    const support=compare(xy,records,[0,0,0]);
    if(support.length)found.push([part,phase,stage,support]);
    const k=supports(xy,records,[0,0,0]);
    if(k.length)onSupport.push([part,phase,stage,k]);
    const direction=sub(xy[1],xy[0]),v=cross(direction,[1,0,0]);
    const u=norm(v)>1e-14?v:cross(direction,[0,1,0]);
    if(norm(u)>1e-14){
     const orthogonal=scale(u,1e-6/norm(u));
     add('shiftedMatches',compare(xy,records,orthogonal).length);
     add('shiftedSupportMatches',supports(xy,records,orthogonal).length);
    }
   }
   const seen=new Set(found.map(x=>x[0]+'/'+x[1]));
   add('curvesWithAnyMatch',Number(found.length>0));
   add('curvesWithFinal',Number(seen.has('Partition/final')));
   add('curvesWithEarlier',Number(seen.has('Partition/main')||seen.has('Partition/fork')));
   add('curvesWithGhost',Number([...seen].some(k=>k.startsWith('GhostPartition'))));
   add('curvesWithInfiniteSupport',Number(onSupport.length>0));
   rows.push([at,Pno,id,u,v,found,onSupport]);
  }
  out.push([d,i,c,owner,native.length,rows]);
  }
  W.delete(d);
 }
}
if(W.size)throw Error('unread held-out fixture');
console.log(JSON.stringify({counts:stats,rows:out.sort()},null,2));
