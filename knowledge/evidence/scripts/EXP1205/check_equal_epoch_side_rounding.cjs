'use strict';

// Match corners at a controlled Float32 tolerance, then compare their bit patterns.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,source,whole]=process.argv.slice(2).map(p=>path.resolve(p));
const D=require(reader+'/src/display'), B=new DataView(new ArrayBuffer(4));
const reports=JSON.parse(fs.readFileSync(whole,'utf8')).reports;
const counters={},rows=[],wanted=new Map();
const bump=(k,n=1)=>{counters[k]=(counters[k]??0)+n};
for(const r of reports){
  if(r[10].some(x=>x===null)||r[10][0]!==r[10][1]||r[18]||!r[15]||r[11]!==432)continue;
  wanted.set(r[0],r);
}
const sourceRows=new Map(JSON.parse(fs.readFileSync(source,'utf8')).rows.filter(q=>wanted.has(q[0])).map(q=>[q[0],q]));
function bits(x){B.setFloat32(0,x,true);return B.getUint32(0,true);}
function f32(x){B.setUint32(0,x,true);return B.getFloat32(0,true);}
const pc=p=>p.map(x=>x===0x80000000?0:x).join(':');
const order=x=>x>>>31?0xffffffff-x:x+0x80000000;
const chunks=a=>Array.from({length:a.length/3},(_,i)=>a.slice(i*3,i*3+3));
const corners=a=>[...new Map(chunks(a).map(p=>[pc(p),p])).values()];
const distance=(a,b)=>Math.hypot(...a.map((x,j)=>f32(x)-f32(b[j])));
const localTol=p=>Math.max(2e-9,2e-7*Math.max(...p.map(x=>Math.abs(f32(x)))));

for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex').slice(0,8),r=wanted.get(h);
  if(!r)continue;wanted.delete(h);
  const source=sourceRows.get(h);
  if(!source)throw Error('missing prediction');
  const mesh=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync).faces;
  const data=[];
  for(const [i,F]of mesh.entries()){
    const bitList=Array.from(F.triangleIndices).flatMap(k=>[0,1,2].map(j=>bits(F.vertices[3*k+j])));
    if(bitList.length!==18||corners(bitList).length!==4)continue;
    data.push([i,bitList]);
  }
  const C=new Map();
  const caps=r[13].filter(v=>v[3]==='cap'&&v[4]);
  for(const [id]of caps){
    const v=data.find(x=>x[0]===id);
    for(const p of corners(v[1]))C.set(pc(p),p);
  }
  const checks=[];
  for(const [P,a,p0,s]of source[9]){
    const S=corners(p0),alt=corners(s);
    const match=(p,q)=>p.map(a=>q.filter(b=>distance(a,b)<=localTol(a)));
    const candidates=data.flatMap(([i,input])=>{
      const X=corners(input),m=match(S,X);
      return m.every(q=>q.length===1)&&new Set(m.map(x=>pc(x[0]))).size===4?[[i,input,m.map(x=>x[0])]]:[];
    });
    const control=data.filter(([,input])=>match(alt,corners(input)).every(q=>q.length===1));
    bump('sourceSides');
    bump('shiftedSideMatches',control.length);
    if(candidates.length!==1)continue;
    const [i,input,T]=candidates[0],lookup=new Map(T.map((q,j)=>[pc(q),S[j]]));
    const translated=chunks(input).flatMap(q=>lookup.get(pc(q)));
    const sequence=translated.every((x,i)=>x===p0[i]);
    const stats=[0,0,0],ulps=[0,0,0],res=[0,0,0],nearZero=[0,0,0];
    let capContradictions=0;
    for(const [j,x]of T.entries()){
      const y=S[j];
      if(C.has(pc(y))&&pc(x)!==pc(y))capContradictions++;
      for(const [k,t]of x.entries()){
        if(t===y[k])continue;
        const a=f32(t),b=f32(y[k]);
        stats[k]++;
        const tiny=Math.abs(a)<1e-12&&Math.abs(b)<1e-12;
        if(tiny)nearZero[k]++;
        if(!tiny)ulps[k]=Math.max(ulps[k],Math.abs(order(t)-order(y[k])));
        res[k]=Math.max(res[k],Math.abs(a-b));
      }
    }
    bump('uniqueSideFootprint');
    bump('sameIndexSequenceAfterMatchingCorners',+sequence);
    bump('contradictingCapVertexBits',capContradictions);
    checks.push([P,a,i,sequence,stats,nearZero,ulps,res,capContradictions]);
  }
  rows.push([h,r[1],r[2],r[3],r[10],caps.length,C.size,checks]);
}
if(wanted.size)throw Error('fixture missing');
console.log(JSON.stringify({counts:counters,rows},null,1));
