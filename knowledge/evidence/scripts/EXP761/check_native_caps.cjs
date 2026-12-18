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
   const [_,idx,name,plane,O,N,R,T,slots,xy,edges]=r;
   if(!cache.has(name))cache.set(name,replay(all,name).map(([q,id,_v,nodes])=>[q,id,boundaries(nodes)]));
   const states=cache.get(name), hits=[];
   const world=(x,y,base,transpose)=>base.map((v,j)=>v+R[transpose?j:3*j]*x+R[transpose?j+3:3*j+1]*y);
   const options=[['origin',O,false],['translation',T,false],['negativeTranslation',T.map(x=>-x),false],
                  ['transpose',O,true],['shiftedOrigin',O.map((x,j)=>x+N[j]*1e-6),false]];
   for(const [method,base,tr] of options){
    const W=new Map(slots.map((k,i)=>[k,world(...xy[i],base,tr)]));
    for(const [q,id,faces] of states)for(const [face,faceId,body,loop,normal,ring] of faces){
     if(Math.abs(Math.abs(dot(normal,N))-1)>1e-12)continue;
     const used=new Set();
     for(let j=0;j<4;j++){
      const f=ring[j][3],t=ring[(j+1)%4][3];
      const hit=edges.flatMap(([a,b],i)=>near(f,W.get(a))&&near(t,W.get(b))||near(f,W.get(b))&&near(t,W.get(a))?[i]:[]);
      if(hit.length!==1)break;
      used.add(hit[0]);
     }
     if(used.size===4)hits.push([method,q,id,face,faceId,body,loop]);
    }
   }
   add('sketches');add('buildableStates',states.length);
   for(const [m] of options){
    const H=hits.filter(q=>q[0]===m);
    add(m+'.all',H.length);add(m+'.haveAny',Number(H.length>0));
    add(m+'.haveFinal',Number(H.some(q=>q[1]==='final')));add(m+'.haveEarlier',Number(H.some(q=>q[1]!=='final')));
   }
   out.push([d,idx,plane,states.length,hits]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
