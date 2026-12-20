'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const T=1e-9;
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.native?.faces).map(r=>[r.h,r]));
function legacy(raw){
    const a=O.read(raw),sources={};
    for(const e of a.entries)
        if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))sources[e.name]=Buffer.from(a.stream(e));
    const p=P.legacyBody(sources);
    assert(p);
    const v=X.parse(Buffer.from(p.inner),true);
    assert(!v.error&&v.terminated&&v.consumed===v.total);
    return B.build(v);
}
function graph(raw,q){
    if(q.sel.selected===null)return legacy(raw);
    const a=L.archive(raw);
    const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
    const A={...a,names:a.names.filter(n=>safe.test(n)),
        read(n){assert(safe.test(n));return a.read(n);}};
    const r=L.sourceRows(A,{ids:[q.sel.selected]},false).get(q.sel.selected);
    const b=L.graphSections(r,'native');
    assert(b&&b.M.faces.length===q.native.faces);
    return b.M;
}

for(const [group,root] of [['original',ORI],['net',NET]]) for(const f of fs.readdirSync(root,{recursive:true}).sort()){
if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),q=proof.get(h);
if(!q||q.group!==group)continue;
proof.delete(h);
const m=graph(raw,q);
for(const e of m.edges.values()){
let c=e.curve;while(c.type==='trimmed')c=c.basis;
if(c.type!=='intersection')continue;
const pair=c.surfaces.map(s=>s.type).sort().join('/');
if(pair!=='offset/plane')continue;
const s=c.surfaces.find(x=>x.type==='offset'),p=c.surfaces.find(x=>x.type==='plane');
const {G0}=G;
const coords=v=>{try{
 const uv=G.surfaceInverse(s,v);
 const ev=G.surfaceEval(s,uv.u,uv.v),base=G.surfaceEval(s.basis,uv.u,uv.v),n=G.unit(G.cross(base.du,base.dv));
 const d=s.d*(s.basis.sense<0?-1:1);
 return [G.dist(v,ev.p),Math.abs(G.dot(G.sub(v,p.p),p.n)),G.dist(v,G.add(base.p,G.mul(n,-d))),G.dist(v,base.p),G.dot(G.sub(v,base.p),n),uv.u,uv.v];
}catch{return null;}};
const V=e.v?.map(v=>v===null?null:m.vertices.get(v).p)??[];
const L=e.curve===c?[c.start?.p,c.end?.p]:[e.curve.p0,e.curve.p1];
const samples=c.chart.slice(1,-1).map(coords);
const vertices=V.map(v=>v?coords(v):null),limits=L.map(v=>v?coords(v):null);
const pairErr=V.length===2&&V.every(Boolean)&&L.every(Boolean)?Math.min(Math.max(G.dist(V[0],L[0]),G.dist(V[1],L[1])),Math.max(G.dist(V[0],L[1]),G.dist(V[1],L[0]))):null;
const summarize=A=>({n:A.length,failed:A.filter(x=>!x||!x.every(Number.isFinite)).length,match:A.filter(x=>x&&x[0]<=1e-9&&x[1]<=1e-9).length,
 maxOffset:Math.max(0,...A.filter(Boolean).map(x=>x[0])),maxPlane:Math.max(0,...A.filter(Boolean).map(x=>x[1])),
 inverseSenseMatch:A.filter(x=>x&&x[2]<=1e-9).length,zeroOffsetMatch:A.filter(x=>x&&x[3]<=1e-9).length,
 signError:Math.max(0,...A.filter(Boolean).map(x=>Math.abs(x[4]-s.d*(s.basis.sense<0?-1:1))))});
function finite(){
 if(s.basis.type!=='bspline'||V.length!==2||!V.every(Boolean)||vertices.some(v=>!v||v[0]>1e-9||v[1]>1e-9))return null;
 const bounds=G.surfaceRange(s.basis);
 const p0=vertices[0].slice(5),p1=vertices[1].slice(5);
 const du=p1.map((x,i)=>Math.abs(x-p0[i])/(bounds[i][1]-bounds[i][0]));
 const free=du[0]>=du[1]?0:1,fixed=1-free;
 if(du[free]<1e-12)return null;
 const ax=(a,b)=>free===0?[a,b]:[b,a];
 function solve(t){
   const a=p0[free]+t*(p1[free]-p0[free]);
   let b=p0[fixed]+t*(p1[fixed]-p0[fixed]),e,der;
   for(let i=0;i<35;i++){
     e=G.surfaceEval(s,...ax(a,b));
     const n=G.dot(G.sub(e.p,p.p),p.n);
     der=G.dot(fixed===0?e.du:e.dv,p.n);
     if(!Number.isFinite(der)||Math.abs(der)<1e-14)return null;
     if(Math.abs(n)<=1e-13)return [e.p,der];
     const d=n/der;b-=d;
     if(!Number.isFinite(b)||b<bounds[fixed][0]-0.1*(bounds[fixed][1]-bounds[fixed][0])||b>bounds[fixed][1]+0.1*(bounds[fixed][1]-bounds[fixed][0]))return null;
   }
   return null;
 }
 const ss=Array.from({length:65},(_,k)=>solve(k/64));
 if(ss.some(x=>x===null))return {free,solved:ss.filter(Boolean).length};
 const orderedError=Math.max(G.dist(ss[0][0],V[0]),G.dist(ss[64][0],V[1]));
 const minJac=Math.min(...ss.map(x=>Math.abs(x[1])));
 const derivativeSign=[...new Set(ss.map(x=>Math.sign(x[1])))];
 let inside=0,outside=0,bad=0,maxError=0;
 for(const w of c.chart.slice(1,-1)){
   const q=coords(w);if(!q){bad++;continue;}
   const r=(q[5+free]-p0[free])/(p1[free]-p0[free]);
   if(r< -1e-9||r>1+1e-9){outside++;continue;}
   inside++;
   const x=solve(Math.max(0,Math.min(1,r)));
   if(!x){bad++;continue;}
   const d=G.dist(w,x[0]);if(d>1e-9)bad++;
   maxError=Math.max(maxError,d);
 }
 return {free,solved:ss.length,orderedError,minJac,derivativeSign,inside,outside,bad,maxError};
}
console.log(JSON.stringify({h,group,code:q.code,config:q.sel.selected,edge:e.id,curve:c.node,offset:s.node,basis:s.basis.type,basisSense:s.basis.sense,d:s.d,vertices:summarize(vertices),limits:summarize(limits),chart:summarize(samples),pairErr,finite:finite()}));
}
}
