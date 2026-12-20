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
let v=0,w=null;
if(pair==='cylinder/swept'){
 const s=c.surfaces.find(s=>s.type==='swept'),t=c.surfaces.find(s=>s.type==='cylinder');
 v=Math.abs(G.dot(s.d,t.a));w=s.curve.type;
}

if(pair!=='bspline/plane')continue;
const s=c.surfaces.find(s=>s.type==='bspline'), plane=c.surfaces.find(s=>s.type==='plane');
const signed=p=>G.dot(G.sub(p,plane.p),plane.n);

const T=1e-9;
const C=s.ctrl.map((row,i)=>row.map((p,j)=>signed(p)*(s.weights?.[i][j]??1)));
const positive=!s.weights||s.weights.every(row=>row.every(w=>w>0));
const domain=G.surfaceRange(s);
const axes=[C,C[0].map((_,j)=>C.map(row=>row[j]))];
const guards=axes.map(A=>{
 let lo=Infinity,hi=-Infinity;
 for(let i=1;i<A.length;i++)for(let j=0;j<A[i].length;j++){
 const d=A[i][j]-A[i-1][j];lo=Math.min(lo,d);hi=Math.max(hi,d);
 }
 const min0=Math.min(...A[0]),max0=Math.max(...A[0]),min1=Math.min(...A.at(-1)),max1=Math.max(...A.at(-1));
 return [lo,hi,min0,max0,min1,max1];
});
// The numerator shares the sign of rational signed distance when all weights are positive.
const all=i=>guards[i][0]>0&&guards[i][3]<=0&&guards[i][4]>=0||guards[i][1]<0&&guards[i][2]>=0&&guards[i][5]<=0;
const i=[0,1].find(all);
const direct=e.curve.type==='intersection', limits=c.start?.type==='L'&&c.end?.type==='L';
const row={h,bspline:s.node,plane:plane.node,code:q.code,group,config:q.sel.selected,curve:c.node,edge:e.id,axis:i??null,direct,limits,limitTypes:[c.start?.type,c.end?.type],closed:[s.uClosed,s.vClosed],vertices:e.v,guards,weights:!!s.weights,positive,chart:c.chart.length};
if(i===undefined||(!direct&&e.curve.type!=='trimmed')||!limits||!e.v||!positive||s.uClosed||s.vClosed||s.uPeriodic||s.vPeriodic){console.log(JSON.stringify(row));continue;}
const coord=(x,y)=>i===0?[x,y]:[y,x];
const F=(x,y)=>G.surfaceEval(s,...coord(x,y)).p;
const solve=y=>{
 let [a,b]=domain[i],da=signed(F(a,y)),db=signed(F(b,y));
 if(Math.abs(da)<1e-15)return F(a,y);if(Math.abs(db)<1e-15)return F(b,y);
 if(da*db>0)return null;
 for(let j=0;j<60;j++){const m=(a+b)/2;if(signed(F(m,y))*da>0)a=m;else b=m;}
 return F((a+b)/2,y);
};
const L=direct?[c.start.p,c.end.p]:[e.curve.p0,e.curve.p1],pr=L.map(p=>G.surfaceInverse(s,p)), get=o=>i===0?o.v:o.u;
const Y=pr.map(o=>Math.min(domain[1-i][1],Math.max(domain[1-i][0],get(o))));
const ds=(p,z)=>z?G.dist(p,z):Infinity;
const boundErr=Math.max(...Y.map((u,j)=>ds(L[j],solve(u))));
const V=e.v.map(v=>m.vertices.get(v).p);
const directErr=Math.max(G.dist(V[0],L[0]),G.dist(V[1],L[1]));
const oppErr=Math.max(G.dist(V[0],L[1]),G.dist(V[1],L[0]));
const vertexErr=e.sameSense?directErr:oppErr;
const sample=Array.from({length:65},(_,j)=>solve(Y[0]+j*(Y[1]-Y[0])/64));
const result=c.chart.slice(1,-1).map(p=>{const u=get(G.surfaceInverse(s,p));const d=ds(p,solve(Math.min(Math.max(...Y),Math.max(Math.min(...Y),u))));return [d,Math.abs(signed(G.add(p,G.mul(plane.n,1e-6)))),u]});
const allInterior=result.length;
const trimmedResult=result.filter(r=>r[2]>=Math.min(...Y)-1e-12&&r[2]<=Math.max(...Y)+1e-12);
Object.assign(row,{allInterior,Y,boundErr,vertexErr,directErr,oppErr,sampleCount:sample.filter(Boolean).length,planeError: Math.max(...sample.map(p=>p?Math.abs(signed(p)):Infinity)),held:trimmedResult.length,maxHeld:Math.max(0,...trimmedResult.map(r=>r[0])),shiftPassed:trimmedResult.filter(r=>r[1]<=T).length,minY:Math.min(...result.map(r=>r[2])),maxY:Math.max(...result.map(r=>r[2]))});
console.log(JSON.stringify(row));
}
}
