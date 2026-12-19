'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,input]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync},W=new Map(),counts={},rows=[];
const hit=(p,u,c,v)=>{const direction=G.norm(G.cross(u,v)),line=G.norm(G.cross(G.sub(p,c),v));
 return direction<=1e-10&&line<=1e-9?[line,direction]:null;};
const count=(kind,k,n=1)=>{const C=counts[kind]??={};C[k]=(C[k]??0)+n;};
for(const [h,i,c,owner,offset,point,direction,cache,cacheDir,last,mismatch]of JSON.parse(fs.readFileSync(input)).privateGeometry){
 if(!W.has(h))W.set(h,new Map());
 const m=W.get(h);
 if(!m.has(i))m.set(i,[]);
 m.get(i).push({h,i,c,owner,offset,point,direction,cache,cacheDir,last,mismatch});
}
function perpendicular(u){
 const axis=Math.abs(u[0])<.8?[1,0,0]:[0,1,0];
 return G.mul(G.unit(G.cross(u,axis)),1e-6);
}
function collect(nodes,Q,result,stage){
 const N=new Map(nodes.map(n=>[n.index,n])),axes=[];
 for(const f of nodes){
  if(f.type!==14)continue;
  const s=N.get(f.values.surface);
  if(s?.name!=='CYLINDER'||!s.values.pvec||!s.values.axis)continue;
  axes.push([f.values.node_id??f.index,s.values.pvec,G.unit(s.values.axis),s.values.radius]);
 }
 if(!axes.length)return;
 for(const q of Q){
  const o=result.get(q.offset)??{readable:0,src:null,cached:null,cachedExtraAsRadius:null,cachedExtraAsDiameter:null,shifted:null};
  o.readable++;
  result.set(q.offset,o);
  const p0=G.add(q.cache,perpendicular(q.cacheDir));
  for(const [id,x,d,r]of axes){
   const source=hit(q.point,q.direction,x,d),cache=hit(q.cache,q.cacheDir,x,d);
   const record=[...stage,id];
   if(source&&!o.src)o.src=[...record,...source];
   if(cache){
    if(!o.cached)o.cached=[...record,...cache];
    if(!o.cachedExtraAsRadius&&Math.abs(q.last-r)<=1e-9)o.cachedExtraAsRadius=[...record,Math.abs(q.last-r)];
    if(!o.cachedExtraAsDiameter&&Math.abs(q.last-2*r)<=1e-9)o.cachedExtraAsDiameter=[...record,Math.abs(q.last-2*r)];
   }
   if(!o.shifted&&hit(p0,q.cacheDir,x,d))o.shifted=record;
  }
 }
}
function combine(f,t){
 for(const [k,x]of t){
  const g=f.get(k);
  if(!g){f.set(k,x);continue;}
  g.readable+=x.readable;
  for(const key of ['src','cached','cachedExtraAsRadius','cachedExtraAsDiameter','shifted'])g[key]??=x[key];
 }
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(b).digest('hex'),Q=W.get(h.slice(0,8));
 if(!Q)continue;
 W.delete(h.slice(0,8));
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),S=P.streams(b,codec);
 for(const [i,list]of Q){
  const name=M.streams[i].name;
  const f=S[name.replace(/-ResolvedFeatures$/,'-Partition')]??S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  const out=new Map();
  if(f){
   const parts=P.sections(f,0,codec).out;
   for(const [j,s]of parts.entries()){
    if(s.kind!=='partition')continue;
    const raw=Buffer.from(s.body),parsed=XT.parse(raw,true);
    if(parsed.error)continue;
    collect(parsed.nodes,list,out,[j,null]);
    if(parts[j+1]?.kind!=='deltas')continue;
    const trial=new Map();
    const r=delta(Buffer.from(parts[j+1].body),{bytes:raw,parsed},XT,(g,live)=>collect([...live.values()],list,trial,[j,g.id]));
    if(!r.error&&!Object.keys(r.mismatch??{}).length)combine(out,trial);
   }
  }
  for(const q of list){
   const key=q.mismatch?'changedSpan':'sameSpan';
   count(key,'records');const x=out.get(q.offset);
   if(!x)continue;
   count(key,'withCylindersInReadableState',Number(x.readable>0));
   for(const k of ['src','cached','cachedExtraAsRadius','cachedExtraAsDiameter','shifted'])count(key,k,Number(Boolean(x[k])));
   if(x.src||x.cached)rows.push([q.h,q.i,q.c,q.owner,q.offset,q.mismatch,x]);
  }
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[4]-b[4])},null,1));
