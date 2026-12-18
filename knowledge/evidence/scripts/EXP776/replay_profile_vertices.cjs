'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,input]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(),out=[],stats={shiftedPointStateMatches:0};
const add=(k,v=1)=>stats[k]=(stats[k]??0)+v;
for(const r of JSON.parse(fs.readFileSync(input,'utf8')).rows){
 if(!W.has(r[0]))W.set(r[0],[]);
 W.get(r[0]).push(r);
}
const T=1e-9, shift=1e-6;
const norm=a=>Math.hypot(...a),delta3=(a,b)=>a.map((v,k)=>v-b[k]);
function key(v){return v.map(x=>Math.floor(x/T));}
function neighbors(v){
 const [a,b,c]=key(v),r=[];
 for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++)for(let dz=-1;dz<=1;dz++)r.push([a+dx,b+dy,c+dz].join(':'));
 return r;
}
function tag(nodes){
 const N=new Map(nodes.map(x=>[x.index,x])),m=new Map();
 for(const r of nodes.filter(n=>n.type===18)){
  const point=N.get(r.values.point),v=point?.values?.pvec;
  if(!Array.isArray(v)||v.length!==3||!v.every(Number.isFinite))continue;
  const k=key(v).join(':');
  if(!m.has(k))m.set(k,[]);
  m.get(k).push([r.index,r.values.node_id,r.values.owner,v]);
 }
 return v=>neighbors(v).flatMap(k=>m.get(k)??[]).filter(p=>norm(delta3(p[3],v))<=T).map(p=>p.slice(0,3));
}
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),sha=createHash('sha256').update(raw).digest('hex'),d=sha.slice(0,8);
  if(!W.has(d))continue;
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
  if(M.sha!==sha)throw Error('fixture identity');
  const streams=P.streams(raw);
  for(const [_,i,c,name,owner,a,z,profile] of W.get(d)){
   if(M.version!==c||M.streams[i].name!==name)throw Error('scope mismatch');
   const cfg=name.replace(/-ResolvedFeatures$/,''),matches=[];
   let nativeStates=0;
   const queries=profile[5].map(p=>[p[1],p[3],p[4],[]]);
   const qShift=queries.map(q=>[q[2][0]+shift,q[2][1],q[2][2]]);
   function addState(kind,phase,stage,base,nodes){
    const get=tag(nodes);
    nativeStates++;
    for(let j=0;j<queries.length;j++){
     const q=queries[j],p=get(q[2]);
     if(p.length)q[3].push([kind,phase,stage,p]);
     if(get(qShift[j]).length)add('shiftedPointStateMatches');
    }
   }
   for(const kind of ['Partition','GhostPartition']){
    const b=streams[cfg+'-'+kind];
    if(!b)continue;
    const parts=P.sections(b,0).out;
    for(let j=0;j<parts.length;j++){
     if(parts[j].kind!=='partition')continue;
     const base=Buffer.from(parts[j].body),X=xt.parse(base,true);
     if(X.error){add('nativeParseStops');continue;}
     addState(kind,'final',null,X,X.nodes);
     const nxt=parts[j+1];
     if(nxt?.kind!=='deltas')continue;
     const queue=[];
     const pass=delta(Buffer.from(nxt.body),{bytes:base,parsed:X},xt,(stage,live)=>
         queue.push([stage.header[4]?'fork':'main',stage.id,[...live.values()]]));
     if(pass.error||Object.keys(pass.mismatch??{}).length){add('historyStops');continue;}
     for(const [phase,stage,nodes] of queue)addState(kind,phase,stage,X,nodes);
    }
   }
   for(const [at,id,v,rows] of queries){
    add('pointRecords');
    add('pointRecordsWithAnyNativePosition',Number(rows.length>0));
    add('pointRecordsWithFinalVertex',Number(rows.some(q=>q[0]==='Partition'&&q[1]==='final')));
    add('pointRecordsWithEarlierVertex',Number(rows.some(q=>q[0]==='Partition'&&q[1]!=='final')));
    add('pointRecordsWithGhostVertex',Number(rows.some(q=>q[0]==='GhostPartition')));
    add('nonOriginPointRecords',Number(norm(v)>T));
    add('nonOriginRecordsWithNativePosition',Number(norm(v)>T&&rows.length>0));
    matches.push([at,id,norm(v)<=T,rows]);
   }
   out.push([d,i,c,owner,nativeStates,matches]);
  }
  W.delete(d);
 }
}
if(W.size)throw Error('selected profile fixture missing');
console.log(JSON.stringify({counts:stats,rows:out.sort()},null,2));
