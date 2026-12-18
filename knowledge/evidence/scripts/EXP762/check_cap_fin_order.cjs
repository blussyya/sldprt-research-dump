'use strict';
const fs=require('node:fs'), p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader,input]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(),seen=new Set(),counts={},out=[];
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
const length=x=>Math.hypot(...x);
const near=(a,b)=>length(sub(a,b))<=1e-9;
const add=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const r of JSON.parse(fs.readFileSync(input,'utf8'))){
 const a=W.get(r[0])??[];a.push(r);W.set(r[0],a);
}
function boundaries(nodes){
 const N=new Map(nodes.map(q=>[q.index,q])), result=[];
 for(const r of nodes){
  if(r.type!==14)continue;
  const S=N.get(r.values.surface);
  if(S?.type!==50)continue;
  for(let l=r.values.loop;l;l=N.get(l).values.next){
   const h=N.get(l).values.fin;
   const ring=[];
   let cur=h;
   do{
    const f=N.get(cur).values,edge=N.get(f.edge),point=N.get(N.get(f.vertex)?.values?.point);
    if(N.get(edge?.values?.curve)?.type!==30||point?.type!==29)break;
    ring.push([cur,f.edge,f.vertex,point.values.pvec]);
    cur=f.forward;
   }while(cur!==h&&ring.length<50);
   if(cur===h&&ring.length===4&&new Set(ring.map(q=>q[2])).size===4)
    result.push([r.index,r.values.node_id,N.get(r.values.shell).values.body??null,l,S.values.normal,ring]);
  }
 }
 return result;
}
function replay(all,name){
 const conf=name.replace(/-ResolvedFeatures$/,'-Partition');
 if(!all[conf])return [];
 const parts=sections(all[conf],0).out,result=[];
 for(const [j,s] of parts.entries()){
  if(s.kind!=='partition')continue;
  const base={bytes:Buffer.from(s.body),parsed:xt.parse(s.body,true)};
  if(base.parsed.error)continue;
  function read(stage,nodes){
   if(!nodes.some(x=>x.type===12)||topology({...base.parsed,nodes}).errors.length)return;
   const refs=new Map(nodes.map(x=>[x.index,x]));
   const vertices=nodes.filter(x=>x.type===18&&x.values.point).map(x=>[x.index,x.values.node_id,x.values.owner,refs.get(x.values.point)?.values?.pvec]);
   if(vertices.some(x=>!Array.isArray(x[3])))throw Error('missing vertex point');
   result.push([stage===null?'final':stage.header[4]?'fork':'main',stage?.id??null,vertices,nodes,base.parsed]);
  }
  read(null,base.parsed.nodes);
  const step=parts[j+1];
  if(step?.kind==='deltas'){
   const q=delta(Buffer.from(step.body),base,xt,(stage,live)=>read(stage,[...live.values()]));
   if(q.error||Object.keys(q.mismatch??{}).length)return [];
  }
 }
 return result;
}



for(const dir of ['test files original','test files new','test files online']){
 const a=p.join(root,dir);
 for(const rel of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(a,rel)),d=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(!W.has(d)||seen.has(d))continue;
  seen.add(d);
  const all=streams(raw),cache=new Map();
  for(const r of W.get(d)){
   const [_,idx,name,plane,O,N,R,T,slots,xy,edges,keys,labels,stage,knownFace,body,box,depth]=r;
   if(!cache.has(name))cache.set(name,replay(all,name).map(([q,id,_v,nodes])=>{
    const N=new Map(nodes.map(x=>[x.index,x])),counts=new Map();
    for(const f of nodes)if(f.type===14){
     const body=N.get(f.values.shell)?.values?.body;
     counts.set(body,(counts.get(body)??0)+1);
    }
    return [q,id,boundaries(nodes),counts];
   }));
   const states=cache.get(name);
   const owner=states.filter(([q,id,v])=>q==='main'&&id===stage&&v.some(x=>x[0]===knownFace));
   if(owner.length!==1||owner[0][3].get(body)!==6)throw Error('expected one earlier six-face body');
   const relevant=owner[0][2].filter(x=>x[2]===body);
   if(relevant.length!==6||new Set(relevant.flatMap(x=>x[5].map(z=>z[2]))).size!==8)
    throw Error('expected one six-face line-bounded earlier body');
   const vertices=relevant.flatMap(x=>x[5].map(z=>z[3]));
   const low=O.map((_,i)=>Math.min(...vertices.map(x=>x[i])));
   const high=O.map((_,i)=>Math.max(...vertices.map(x=>x[i])));
   const midpoint=low.map((x,i)=>(x+high[i])/2);
   const boxMatch=near(midpoint,box.slice(0,3))&&Math.abs(length(sub(high,low))-box[3])<=1e-9;
   add('matchedArchivedBox',Number(boxMatch));
   const W=new Map(slots.map((k,i)=>[k,O.map((v,j)=>v+R[3*j]*xy[i][0]+R[3*j+1]*xy[i][1])]));
   const orientation=(a,b)=>{
    for(let n=0;n<4;n++)if(b.every((x,j)=>x===a[(j+n)%4]))return 1;
    for(let n=0;n<4;n++)if(b.every((x,j)=>x===a[(n-j+4)%4]))return -1;
    return 0;
   };
   const results=[];
   for(const [face,faceId,_body,loop,normal,ring] of relevant){
    if(Math.abs(Math.abs(dot(normal,N))-1)>1e-12)continue;
    const offset=dot(sub(ring[0][3],O),N);

    const project=v=>v.map((x,j)=>x-dot(sub(v,O),N)*N[j]);
    const finKeys=ring.map((f,j)=>{
     const a=project(f[3]), b=project(ring[(j+1)%4][3]);
     const hit=edges.flatMap(([s,t],i)=>near(a,W.get(s))&&near(b,W.get(t))||near(a,W.get(t))&&near(b,W.get(s))?[keys[i]]:[]);
     return hit.length===1?hit[0]:null;
    });
    if(finKeys.includes(null)||new Set(finKeys).size!==4)continue;
    if(depth&&face!==knownFace){
     const [saved,minus,plus]=depth,dist=Math.abs(offset);
     add('storedDepthMagnitudeMatch',Number(dist===saved));
     add('storedDepthSignedMatch',Number(offset===saved));
     add('shiftedDepthCandidateMatch',Number(Math.abs(minus-dist)<=1e-9)+Number(Math.abs(plus-dist)<=1e-9));
    }
    results.push([face,faceId,loop,Math.abs(offset)>1e-9,finKeys,labels.map(a=>orientation(a,finKeys)),face===knownFace,ring.map(x=>x[0])]);
   }
   add('scopes');
   add('bothParallelFourEdgeFaces',Number(results.length===2));
   if(results.length===2){
    const base=results.find(v=>v[6]),far=results.find(v=>!v[6]);
    if(!base||!far)throw Error('missing selected exact earlier face');
    add('knownCapOrientation.'+base[5].join(','));
    add('farCapOrientation.'+far[5].join(','));
    add('agreesOpposite',Number(base[5].every((x,i)=>x===-far[5][i])));
    add('nonzeroOffset',Number(far[3]));
   }
   out.push([d,idx,stage,body,boxMatch,results]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
