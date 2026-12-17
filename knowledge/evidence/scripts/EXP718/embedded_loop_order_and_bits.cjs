'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,inputs,witnesses]=process.argv.slice(2).map(v=>p.resolve(v));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8')),hash=b=>createHash('sha256').update(b).digest('hex');
const close=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]))<=1e-9;
const C={},Q=[],Exceptions=[],BitDifferences=[],W=new Map(),M=new Map(),seen=new Set();
const inc=(k,n=1)=>{C[k]=(C[k]??0)+n;};
for(const r of read(inputs)){
 if(!W.has(r[0]))W.set(r[0],[]);
 W.get(r[0]).push(r);
}
for(const r of read(witnesses).rows){
 const t=r[9].flatMap(([state,stage,_,xs])=>xs.map(x=>[state,stage,x[0],x[1]]));
 if(t.length)M.set(r[0]+':'+r[1]+':'+r[5],t);
}
function rings(n,f){
 const out=[],L=new Set();
 for(let p=f.values.loop;p;p=n.get(p).values.next){
  if(L.has(p))throw Error('repeat loop');L.add(p);
  const h=n.get(p).values.fin,seen=new Set(),row=[];
  if(!h)return;
  let q=h;
  do{
   if(seen.has(q))throw Error('repeat ring');seen.add(q);
   const fin=n.get(q).values,v=n.get(fin.vertex),point=n.get(v?.values?.point)?.values?.pvec;
   if(!Array.isArray(point))return;
   row.push(point);q=fin.forward;
  }while(q!==h);
  if(row.length<3||row.some((a,i)=>row.some((b,j)=>i!==j&&close(a,b))))return;
  out.push(row);
 }
 return out;
}
function ordered(a,b){return a.length===b.length&&a.every((x,i)=>close(x,b[i]));}
function rawPoint(a,b){return a.length===b.length&&a.every((x,i)=>Object.is(x,b[i]));}
function rawOrdered(a,b){return a.length===b.length&&a.every((x,i)=>rawPoint(x,b[i]));}
function differences(A,B){
 let coordinates=0,zeroSign=0,maxResidual=0;
 for(const a of A){
  const choices=B.filter(b=>ordered(a,b));
  if(choices.length!==1)return null;
  const b=choices[0];
  for(let i=0;i<a.length;i++)for(let j=0;j<a[i].length;j++){
   if(Object.is(a[i][j],b[i][j]))continue;
   coordinates++;
   if(a[i][j]===0&&b[i][j]===0)zeroSign++;
   maxResidual=Math.max(maxResidual,Math.abs(a[i][j]-b[i][j]));
  }
 }
 return [coordinates,zeroSign,maxResidual];
}
function rawPlane(a,b){
 return a?.type===50&&b?.type===50&&Object.is(a.values.sense,b.values.sense)&&
  ['pvec','normal','x_axis'].every(k=>rawPoint(a.values[k],b.values[k]));
}
function cycle(a,b){
 return a.length===b.length&&b.some((_,k)=>a.every((x,j)=>close(x,b[(j+k)%b.length])));
}
function compare(A,B,fn){return A.length===B.length&&A.every(a=>B.filter(b=>fn(a,b)).length===1);}
for(const sub of ['test files new','test files original','test files online']){
 const dir=p.join(root,sub);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),d=hash(raw);
  if(!W.has(d)||seen.has(d))continue;
  seen.add(d);
  const all=streams(raw),cache=new Map();
  for(const [_,i,c,scope,ref,pose,left,right,name,O,N,R,V,box,packs,boxAt] of W.get(d)){
   const K=M.get(d.slice(0,8)+':'+i+':'+pose);
   if(!K)continue;
   const b=Buffer.from(all[name]),fmt=packs[0],em=Buffer.concat(fmt.chunks.map(([a,z0])=>z.inflateSync(b.subarray(a+8,z0))));
   if(hash(em)!==fmt.digest)throw Error('wrong embedded frame');
   const t=xt.parse(em,true),maps=new Map(t.nodes.map(x=>[x.index,x])),faces=t.nodes.filter(x=>x.type===14);
   if(t.error||topology(t).errors.length||faces.length!==1)throw Error('unverified embedded face');
   const A=rings(maps,faces[0]), E=maps.get(faces[0].values.surface);
   if(!A?.length){inc('nonPolygonVertexRing');continue;}
   inc('comparedScopes');
   if(!cache.has(name)){
    const states=new Map(),key=name.replace(/-ResolvedFeatures$/i,'-Partition');
    const list=sections(all[key],0).out;
    for(const [j,x] of list.entries()){
     if(x.kind!=='partition')continue;
     const base={bytes:Buffer.from(x.body),parsed:xt.parse(x.body,true)};
     if(base.parsed.error)throw Error('unread base partition');
     states.set('final:null',base.parsed.nodes);
     if(list[j+1]?.kind==='deltas'){
      const r=delta(Buffer.from(list[j+1].body),base,xt,(stage,L)=>states.set((stage.header[4]?'fork':'main')+':'+stage.id,[...L.values()]));
      if(r.error||Object.keys(r.mismatch??{}).length)throw Error('unverified delta');
     }
    }
    cache.set(name,states);
   }
   const states=cache.get(name),matches=[];
   for(const [phase,stage,face,body] of K){
    const nodes=states.get(phase+':'+stage),nn=new Map(nodes.map(x=>[x.index,x]));
    const owner=x=>nn.get(x)?.values.body??null;
    const F=nodes.filter(x=>x.type===14&&x.values.node_id===face&&
     (owner(x.values.shell)||owner(x.values.front_shell))===body);
    if(F.length!==1){inc('nativeFaceIndexUnclear');continue;}
    const B=rings(nn,F[0]);
    if(!B?.length){inc('nativeRingMissing');continue;}
    const direct=compare(A,B,ordered);
    const directReverse=compare(A,B,(a,b)=>ordered(a,Array.from(b).reverse()));
    const cyclic=compare(A,B,cycle);
    const reversed=compare(A,B,(a,b)=>cycle(a,Array.from(b).reverse()));
    const shifted=compare(A,B,(a,b)=>ordered(a,[...b.slice(1),b[0]]));
    const bitwise=compare(A,B,rawOrdered), plane=rawPlane(E,nn.get(F[0].values.surface));
    const rotation=A.map(a=>B.flatMap(b=>b.length===a.length?
      b.flatMap((v,k)=>a.every((x,j)=>close(x,b[(j+k)%b.length]))?[k]:[]):[]));
    inc('bitwiseDirectOrder',bitwise);
    inc('bitwisePlaneChartAndSense',plane);
    if(direct&&!bitwise)BitDifferences.push([d.slice(0,8),i,c,pose,phase,stage,face,body,differences(A,B),+plane]);
    if(!direct)Exceptions.push([d.slice(0,8),i,c,pose,phase,stage,face,body,A.map(x=>x.length),rotation]);

    inc('nativeStates');
    inc('directOrder',direct);
    inc('directReverseOrder',directReverse);
    inc('cyclicOrder',cyclic);
    inc('reversedCyclicOrder',reversed);
    inc('shiftedOne',shifted);
    matches.push([phase,stage,face,body,+direct,+directReverse,+cyclic,+reversed,+shifted,+bitwise,+plane]);
   }
   if(d.startsWith('c7f9f188')||K.length>1)Q.push([d.slice(0,8),i,c,pose,A.map(x=>x.length),matches]);
  }
 }
}
console.log(JSON.stringify({counts:C,multiStates:Q.sort(),exceptions:Exceptions.sort(),bitDifferences:BitDifferences.sort()},null,2));
