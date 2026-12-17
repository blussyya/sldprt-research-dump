'use strict';
const fs=require('node:fs'), p=require('node:path'),{createHash}=require('node:crypto');
const [root,points,faces,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,L=Math.hypot;
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0), near=(a,b)=>L(...sub(a,b))<=T;
const W=new Map(),F=new Map(),seen=new Set(),counts={},out=[];
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const r of JSON.parse(fs.readFileSync(points,'utf8')).rows){
 if(r[11].length!==1)continue;
 if(!W.has(r[0]))W.set(r[0],[]);
 W.get(r[0]).push(r);
}
for(const r of JSON.parse(fs.readFileSync(faces,'utf8')).rows){
 const possible=r[9].flatMap(([type,stage,n,ids])=>ids.map(x=>[type,stage,x[0],x[1]]));
 if(possible.length)F.set(r[0]+':'+r[1]+':'+r[5],possible);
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
 for(const path of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(path)||path.split(p.sep).includes('not-a-part'))continue;
  const bs=fs.readFileSync(p.join(a,path)),h=createHash('sha256').update(bs).digest('hex'),d=h.slice(0,8);
  const want=W.get(h);
  if(!want||seen.has(h))continue;seen.add(h);
  const all=streams(bs),cache=new Map();
  for(const [_,i,c,name,sketch,end,at,slot,pos,xy,key,[plane]] of want){
   const [pd,pEnd,o,n,R,translation]=plane;
   if(pd<end)continue;
   const expected=[0,1,2].map(j=>-dot(o,R.filter((_,k)=>k%3===j)));
   if(L(...sub(expected,translation))>1e-12||L(...sub(n,R.filter((_,k)=>k%3===2)))>1e-12)continue;
   add('checkedPlacement');
   const G=F.get(d+':'+i+':'+pd)??[];
   add('withIndependentlyMatchedSupportBody',Number(Boolean(G.length)));
   if(!cache.has(name))cache.set(name,replay(all,name));
   const states=cache.get(name);
   if(!states.length)continue;
   add('modelChecked');
   const b=Buffer.from(all[name]);
   const raw=b.readUInt32LE(at+16);
   const pt=o.map((x,j)=>x+R[j*3]*xy[0]+R[j*3+1]*xy[1]);
   const u=R.filter((_,j)=>j%3===0),v=R.filter((_,j)=>j%3===1);
   const shifted=pt.map((x,j)=>x+u[j]*1e-6);
   const wrong=pt.map((x,j)=>x+v[j]*1e-6);
   const exact=[],proj=[],controls=[],incidents=[],specialOffsets=[];
   add('bodyWordAt16IsZero',Number(raw===0));
   for(const [phase,stage,V,nodes,base] of states){
    const compatible=G.filter(x=>x[0]===phase&&x[1]===stage);
    const direct=V.filter(z=>near(z[3],pt));
    const along=V.filter(z=>{
     const q=sub(z[3],pt);
     return L(dot(q,u),dot(q,v))<=T;
    });
    const sameExact=direct.filter(z=>compatible.some(x=>x[3]===z[2]));
    const sameAlong=along.filter(z=>compatible.some(x=>x[3]===z[2]));
    const sh=V.filter(z=>near(z[3],shifted)||near(z[3],wrong));
    if(direct.length)exact.push([phase,stage,direct.map(z=>z.slice(0,3)),sameExact.map(z=>z.slice(0,3))]);
    if(along.length)proj.push([phase,stage,along.map(z=>z.slice(0,3)),sameAlong.map(z=>z.slice(0,3))]);
    if(sh.length)controls.push([phase,stage,sh.length]);
    for(const q of sameAlong)if(!sameExact.some(z=>z[0]===q[0]))specialOffsets.push([phase,stage,q[0],q[1],dot(sub(q[3],pt),n)]);
    if(sameExact.length&&compatible.length){
     const N=new Map(nodes.map(x=>[x.index,x]));
     const exactBody=k=>N.get(k)?.values.body??null;
     for(const [typ,id,faceNum,body] of compatible){
      const candidates=nodes.filter(x=>x.type===14&&x.values.node_id===faceNum&&
        (exactBody(x.values.shell)||exactBody(x.values.front_shell))===body);
      if(candidates.length!==1)continue;
      const face=candidates[0],members=new Set();
      const loopIds=new Set();
      for(let loop=face.values.loop;loop;loop=N.get(loop).values.next){
       if(loopIds.has(loop))throw Error('repeated face loop');
       loopIds.add(loop);
       const first=N.get(loop).values.fin;
       if(!first)continue;
       let at=first;const finIds=new Set();
       do{
        if(finIds.has(at))throw Error('repeated fin before closing the ring');
        finIds.add(at);
        const v=N.get(at).values;
        if(v.vertex)members.add(v.vertex);
        at=v.forward;
       }while(at!==first);
      }
      for(const hit of sameExact){
       if(hit[2]!==body)continue;
       incidents.push([phase,stage,faceNum,body,hit[0],hit[1],members.has(hit[0])]);
      }
     }
    }
   }
   const matched=exact.some(x=>x[3].length), strong=exact.some(x=>x[3].length===1), along=proj.some(x=>x[3].length), A=exact.filter(x=>x[0]!=='final'), current=exact.some(x=>x[0]==='final');
   add('pointDirect',Number(Boolean(exact.length)));
   add('pointPlanarProjection',Number(Boolean(proj.length)));
   add('pointDirectCurrent',Number(current));
   add('pointExactEarlierOnly',Number(!current&&A.length>0));
   add('sameTrimMatchedBodyExact',Number(matched));
   add('sameTrimMatchedBodyUniqueVertex',Number(strong));
   add('sameTrimMatchedBodyProjection',Number(along));
   add('supportLoopIncidenceCompared',Number(Boolean(incidents.length)));
   add('onMatchedSupportLoop',Number(incidents.some(x=>x[6])));
   add('uniqueNativeVertexAcrossMatchingStates',Number(strong&&new Set(exact.flatMap(x=>x[3].map(y=>y[0]))).size===1));
   add('sameTrimMatchedBodyOnlyProjection',Number(along&&!matched));
   add('rawWordMatchExactVertexID',Number(raw>0&&exact.some(x=>x[2].some(y=>y[1]===raw))));
   add('rawWordMatchExactVertexIndex',Number(raw>0&&exact.some(x=>x[2].some(y=>y[0]===raw))));
   add('shiftedPointControl',Number(Boolean(controls.length)));
   if(exact.length||along)out.push([d,i,c,sketch,end,at,slot,pos,pd,raw,key,G,exact,proj,controls,incidents,specialOffsets]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
