'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,archivePath,nativePath]=process.argv.slice(2).map(x=>p.resolve(x));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval'));
const {dot,cross,norm,dist,sub}=G,T=1e-9,A=1e-11;
const U=JSON.parse(fs.readFileSync(archivePath)).lists.filter(q=>[7000,12000].includes(q.save));
const native=JSON.parse(fs.readFileSync(nativePath)),ids=new Set(U.map(q=>q.file)),rows=[];
for(const fn of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(fn))continue;
 const raw=fs.readFileSync(p.join(root,fn)),file=createHash('sha256').update(raw).digest('hex');
 if(!ids.has(file))continue;
 ids.delete(file);
 const streams=P.streams(raw,codec),m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz'))));
 for(const a of U.filter(q=>q.file===file)){
  const N=native.find(q=>q.file===file&&q.stream===a.stream);
  const name=m.streams[a.stream].name,b=Buffer.from(streams[name]);
  const targets=a.rows.map(r=>{
   const s=r.feature;
   assert(b.subarray(s+2,s+5).equals(Buffer.from('fffeff','hex')));
   const end=s+6+2*b[s+5],a0=end+(a.save===7000?862:920);
   const matrix=offset=>Array.from({length:13},(_,i)=>b.readDoubleLE(offset+i*8));
   const check=(f,k)=>b[k-1]===1&&f[12]===1&&[0,3,6].every(i=>Math.abs(norm(f.slice(i,i+3))-1)<=A)&&
    [[0,3],[0,6],[3,6]].every(([i,j])=>Math.abs(dot(f.slice(i,i+3),f.slice(j,j+3)))<=A);
   const v=matrix(a0);assert(check(v,a0));
   const R=[v.slice(0,3),v.slice(3,6),v.slice(6,9)],t=v.slice(9,12);
   const [who]=N.labels.filter(q=>q.atom===r.atom&&q.owner===r.owner);
   assert(who&&who.matches.length===1);
   return {r,R,t,expected:who.matches[0],stats:{
    file,stream:a.stream,code:a.save,atom:r.atom,owner:r.owner,feature:r.feature,nameEnd:end,at:a0,flagAt:a0-1,
    shiftControls:[-2,-1,1,2].filter(x=>check(matrix(a0+x),a0+x)),
    thetaDegrees:Math.atan2(R[0][1],R[0][0])*180/Math.PI,
   }};
  });
  const first=targets[0];
  const firstOrigin=first.R.map(v=>-dot(v,first.t));
  function inspect(x,i,state){
   const Q=targets.filter(q=>q.expected[0]===i&&q.expected[1]===state);
   if(!Q.length)return;
   const M=build(x);
   for(const q of Q){
    const body=q.expected[2],C=q.R[0].map((_,i)=>q.R.map(v=>v[i])),F=M.faces.filter(f=>f.body===body);
    const same=(v,t)=>F.filter(f=>f.surface.type==='plane'&&norm(cross(v,f.surface.n))<=A&&
     Math.abs(dot(v,f.surface.p)+t)<=T).map(f=>f.id);
    const support=same(C[2],q.t[2]),direct=same(q.R[2],q.t[2]),shift=same(C[2],q.t[2]+1e-6);
    const origin=q.R.map(v=>-dot(v,q.t));
    const deltaOrigin=sub(origin,firstOrigin),cylinders=[];
    const shiftOrigin=G.add(origin,G.mul(C[0],1e-6)),firstShift=G.add(firstOrigin,G.mul(C[0],1e-6));
    for(const f of F){
     if(f.surface.type!=='cylinder'||norm(cross(f.surface.a,C[2]))>A)continue;
     const c=f.surface,err=p=>norm(cross(sub(c.p,p),c.a));
     cylinders.push({face:f.id,radiusMetres:c.r,ownErrorMetres:err(origin),firstErrorMetres:err(firstOrigin),
                     ownShiftControl:err(shiftOrigin)<=T,firstShiftControl:err(firstShift)<=T});
    }
    const directAxes=cylinders.filter(r=>r.ownErrorMetres<=T),earlierAxes=cylinders.filter(r=>r.firstErrorMetres<=T);
    rows.push({...q.stats,body,scope:i,state,support,direct,shift,deltaOriginMetres:deltaOrigin,
     directAxes,earlierAxes,shiftedOwnAxisHits:cylinders.filter(r=>r.ownShiftControl).map(r=>r.face),
     shiftedFirstAxisHits:cylinders.filter(r=>r.firstShiftControl).map(r=>r.face)});

   }
  }
  const B=P.sections(streams[name.replace(/ResolvedFeatures$/,'Partition')],0).out;
  for(const [i,s]of B.entries()){
   if(s.kind!=='partition')continue;
   const raw=Buffer.from(s.body),x=XT.parse(raw,true);
   inspect(x,i,'final');
   if(B[i+1]?.kind!=='deltas')continue;
   const d=delta(Buffer.from(B[i+1].body),{bytes:raw,parsed:x},XT,(g,L)=>inspect({...x,nodes:[...L.values()]},i,g.id));
   assert(!d.error);
  }
 }
}
assert(!ids.size);
assert.equal(rows.length,24);
console.log(JSON.stringify(rows.sort((a,b)=>a.code-b.code||a.stream-b.stream||a.atom-b.atom),null,1));
