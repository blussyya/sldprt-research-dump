'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{delta}=require('../EXP659/delta_with_forks.cjs');
const [root,reader,maps,selectors]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval'));
const T=1e-9,rows=[],R=JSON.parse(require('node:child_process').execFileSync('xz',['-dc',selectors]));
const dir=p.join(root,'test files online'),sha=R[0].file;
const f=fs.readdirSync(dir,{recursive:true}).filter(v=>/\.sldprt$/i.test(v)).map(n=>p.join(dir,n))
 .find(n=>createHash('sha256').update(fs.readFileSync(n)).digest('hex')===sha);
const raw=fs.readFileSync(f),all=P.streams(raw),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
const GUID=Buffer.from(P.GUID);
const dist=G.dist,sub=G.sub,dot=G.dot,norm=G.norm,cross=G.cross;
function descriptor(M,f){
 return f.loops.map(l=>l.coedges.map(c=>{
  const e=M.edges.get(c.edge),curve=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  if(curve.type==='line'&&e.v?.length===2)return {type:'line',end:e.v.map(k=>M.vertices.get(k).p),id:e.id,display:e.displayId};
  if(curve.type==='circle'&&!e.v)return {type:'ring',p:curve.c,n:curve.n,r:curve.r,id:e.id,display:e.displayId};
  return null;
 }));
}
function edge(a,b,move){
 if(!a||!b||a.type!==b.type)return Infinity;
 if(a.type==='ring')return Math.max(norm(cross(a.n,b.n)),Math.abs(a.r-b.r),dist(move(a.p),b.p));
 const [A,B]=a.end.map(move),[x,y]=b.end;
 return Math.min(Math.max(dist(A,x),dist(B,y)),Math.max(dist(A,y),dist(B,x)));
}
function loop(A,B,move){
 if(A.length!==B.length)return null;
 const to=A.map(x=>B.flatMap((y,i)=>{const err=edge(x,y,move);return err<=T?[{i,err}]:[];}));
 if(to.some(q=>q.length!==1))return null;
 const idx=to.map(q=>q[0].i);
 if(new Set(idx).size!==idx.length)return null;
 const cyc=[1,-1].some(d=>idx.every((q,i)=>q===(idx[0]+d*i+idx.length)%idx.length));
 if(!cyc)return null;
 return {err:Math.max(...to.map(q=>q[0].err)),idCopies:idx.filter((j,i)=>A[i].display===B[j].display).length};
}
function match(A,B,move){
 if(A.length!==B.length)return null;
 const H=A.map(l=>B.flatMap((r,i)=>{const m=loop(l,r,move);return m?[{i,...m}]:[];}));
 if(H.some(q=>q.length!==1)||new Set(H.map(q=>q[0].i)).size!==A.length)return null;
 return {error:Math.max(...H.map(q=>q[0].err)),edgeIdCopies:H.reduce((n,q)=>n+q[0].idCopies,0)};
}
for(const q of R){
 const key=ix.streams[q.stream].name,b=all[key],p=q.end;
 const r={stream:q.stream,selectorEnd:p,cachePresent:false};
 if(!b.subarray(p+14,p+30).equals(GUID)){rows.push(r);continue;}
 assert.equal(b[p+4],0);assert.equal(b[p+9],0);
 const outer=b.readUInt32LE(p+5),frame=b.readUInt32LE(p+10);
 const start=p+14,plain=b.readUInt32LE(start+16),size=b.readUInt32LE(start+20);
 assert(outer===frame+5&&frame===size+32);
 const end=start+frame;
 assert.equal(b.readBigUInt64LE(end-8),0n);
 const compressed=b.subarray(start+24,end-8),data=z.inflateSync(compressed);
 assert.equal(data.length,plain);
 const cache=XT.parse(data,true);
 assert(!cache.error);
 const C=build(cache),[f0]=C.faces;
 assert.equal(C.faces.length,1);assert.equal(f0.surface.type,'plane');
 const F=descriptor(C,f0);
 assert(F.every(l=>l.every(Boolean)));
 const matches=[],shiftControl=[],normalOnly=[];
 const n=f0.surface.n,none=x=>x,shift=x=>G.add(x,G.mul(f0.surface.x,1e-6));
 let compared=0,states=0;
 function scan(M,state){
  states++;
  const G0=new Map(M.nodes.map(n=>[n.index,n]));
  if(!M.nodes.some(q=>q.type===14&&G0.get(q.values.surface)?.name==='PLANE'))return;
  const N=build(M);
  for(const f of N.faces){
   const s=f.surface;
   if(s.type!=='plane'||norm(cross(n,s.n))>1e-11||f.loops.length!==F.length)continue;
   compared++;
   const H=descriptor(N,f),plane=dot(sub(s.p,f0.surface.p),n);
   const m=match(F,H,none),control=match(F,H,shift);
   if(m&&Math.abs(plane)<=T)matches.push({state,face:f.id,body:f.body,plane,...m});
   if(control&&Math.abs(plane)<=T)shiftControl.push({state,face:f.id,body:f.body});
   if(Math.abs(plane)>T){
    const delta=x=>G.add(x,G.mul(n,plane)),v=match(F,H,delta);
    if(v)normalOnly.push({state,face:f.id,body:f.body,plane,...v});
   }
  }
 }
 const fns=P.sections(all[key.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
 for(const [i,s]of fns.entries()){
  if(s.kind!=='partition')continue;
  const native=Buffer.from(s.body),M=XT.parse(native,true);
  assert(!M.error);
  scan(M,i+':final');
  if(fns[i+1]?.kind!=='deltas')continue;
  const out=delta(Buffer.from(fns[i+1].body),{bytes:native,parsed:M},XT,(g,live)=>{
   scan({...M,nodes:[...live.values()]},i+':'+g.id);
  });
  assert(!out.error);
 }
 rows.push({...r,cachePresent:true,outerAt:p+4,frameAt:start,frameEnd:end,plain,compressed:size,
  payloadSHA256:createHash('sha256').update(data).digest('hex'),nodes:cache.nodes.length,
  edges:C.edges.size,faces:C.faces.length,loops:F.map(l=>l.length),states,planesCompared:compared,
  matches,shiftControl,normalOnly});
}
console.log(JSON.stringify({file:sha,rows},null,2));
