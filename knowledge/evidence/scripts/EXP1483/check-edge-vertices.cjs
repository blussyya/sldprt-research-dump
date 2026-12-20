'use strict';

const assert=require('node:assert/strict'), fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,ORI,NET,PROOF,BASE]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),P=require(R+'/src/parasolid/partition');
const X=require(R+'/src/parasolid/xt'),B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
const hash=b=>createHash('sha256').update(b).digest('hex');
const T=1e-9;
const proof=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.native?.faces).map(r=>[r.h,r]));
clipFixture();
function clipFixture(){
 const U=[0,0,0,1,1,1], a=clip([[0],[0.5],[1]],U,2,0.2,0.7).flat();
 const b=clip([[0],[0],[1]],U,2,0.2,0.7).flat();
 assert(a.every((v,i)=>Math.abs(v-[0.2,0.45,0.7][i])<1e-15));
 assert(b.every((v,i)=>Math.abs(v-[0.04,0.14,0.49][i])<1e-15));
}
const previous=new Map(fs.readFileSync(BASE,'utf8').trim().split('\n').map(JSON.parse).map(r=>[r.h+':'+r.edge,r]));
function insert(A,K,p,x){
 let k=0;while(k+1<K.length&&K[k+1]<=x)k++;
 const n=A.length-1, s=K.filter(y=>y===x).length, B=[];
 for(let i=0;i<=n+1;i++){
   if(i<=k-p)B.push(A[i]);
   else if(i>=k-s+1)B.push(A[i-1]);
   else {const a=(x-K[i])/(K[i+p]-K[i]);B.push(A[i].map((v,j)=>a*v+(1-a)*A[i-1][j]));}
 }
 const U=K.slice();U.splice(k+1,0,x);return [B,U];
}
function clip(A,K,p,a,b){
 const lo=K[p], hi=K[A.length];
 if(a<lo||b>hi||a>=b||K.some((x,i)=>x>a&&x<b&&x===K[i+p]))return null;
 for(const x of [a,b])if(x>lo&&x<hi)while(K.filter(y=>y===x).length<p+1)[A,K]=insert(A,K,p,x);
 const first=K.lastIndexOf(a)-p,last=K.indexOf(b)-1;
 assert(first>=0&&last<A.length&&first<=last);
 return A.slice(first,last+1);
}
const tr=A=>A[0].map((_,j)=>A.map(row=>row[j]));
function cert(A){
 let lo=Infinity,hi=-Infinity;
 for(let i=1;i<A.length;i++)for(let j=0;j<A[i].length;j++){
  const d=A[i][j]-A[i-1][j];lo=Math.min(lo,d);hi=Math.max(hi,d);
 }
 const min0=Math.min(...A[0]),max0=Math.max(...A[0]),min1=Math.min(...A.at(-1)),max1=Math.max(...A.at(-1));
 return [lo,hi,min0,max0,min1,max1];
}
function strict(g){return g[0]>1e-15&&g[3]< -1e-15&&g[4]>1e-15||g[1]< -1e-15&&g[2]>1e-15&&g[5]< -1e-15;}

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

if(pair!=='bspline/plane')continue;
const prior=previous.get(h+':'+e.id);if(!prior)continue;
const s=c.surfaces.find(x=>x.type==='bspline'), plane=c.surfaces.find(x=>x.type==='plane');
if(!e.v?.every(v=>m.vertices.has(v))||!prior.positive||s.uClosed||s.vClosed||s.uPeriodic||s.vPeriodic){console.log(JSON.stringify({h,edge:e.id,code:q.code,status:'unsupported finite endpoints or surface topology'}));continue;}
const signed=p=>G.dot(G.sub(p,plane.p),plane.n);
const C=s.ctrl.map((row,i)=>row.map((p,j)=>signed(p)*(s.weights?.[i][j]??1)));
const knots=[s.ku,s.kv], degrees=[s.du,s.dv], domain=G.surfaceRange(s);
const Ls=e.v.map(v=>m.vertices.get(v).p);
const uv=Ls.map(p=>G.surfaceInverse(s,p)).map(r=>[r.u,r.v].map((z,i)=>Math.max(domain[i][0],Math.min(domain[i][1],z))));
const ascending=z=>z.slice().sort((a,b)=>a-b);
const candidates=[];
for(const i of [0,1]){
 const j=1-i;
 const [y0,y1]=ascending(uv.map(p=>p[j]));if(y1-y0<=1e-12*(domain[j][1]-domain[j][0]))continue;
 const restrictedY=clip(i===1?C:tr(C),knots[j],degrees[j],y0,y1);
 if(!restrictedY)continue;
 const [x0,x1]=ascending(uv.map(p=>p[i])), dx=domain[i][1]-domain[i][0];
 for(const frac of [0.0001,0.0005,0.001,0.005,0.01,0.02,0.05,0.1,0.25,0.5,1]){
  const a=Math.max(domain[i][0],x0-frac*dx),b=Math.min(domain[i][1],x1+frac*dx);
  const A=clip(tr(restrictedY),knots[i],degrees[i],a,b);if(!A)continue;
  const guard=cert(A);
  if(strict(guard)){candidates.push({i,j,a,b,y0,y1,frac,guard});break;}
 }
}
const summary={h,edge:e.id,curve:c.node,plane:plane.node,bspline:s.node,code:q.code,config:q.sel.selected,direct:prior.direct,rational:!!s.weights,candidateCount:candidates.length};
if(!candidates.length){console.log(JSON.stringify({...summary,status:'local bracket not certified'}));continue;}
const {i,j,a,b,y0,y1,frac,guard}=candidates[0];
const point=(x,y)=>G.surfaceEval(s,...(i===0?[x,y]:[y,x])).p;
function solve(y){
 let lo=a,hi=b,dl=signed(point(lo,y)),dr=signed(point(hi,y));
 if(dl*dr>=0)return null;
 for(let k=0;k<60;k++){const m=(lo+hi)/2;if(signed(point(m,y))*dl>0)lo=m;else hi=m;}
 return point((lo+hi)/2,y);
}
const ds=(p,z)=>z?G.dist(p,z):Infinity;
const boundErr=Math.max(...uv.map((p,k)=>ds(Ls[k],solve(p[j]))));
const V=Ls;
const derivative=(r,k)=>{
 const p=solve(r[j]);
 const s0=p&&G.surfaceInverse(s,p);
 if(!s0)return null;
 const z=G.surfaceEval(s,s0.u,s0.v),S=[z.du,z.dv];
 if(!S[0]||!S[1])return null;
 const GX=i===0?z.du:z.dv, GY=i===0?z.dv:z.du;
 const f0=G.dot(GX,plane.n);
 if(!Number.isFinite(f0)||Math.abs(f0)<1e-12)return null;
 const T=G.sub(GY,G.mul(GX,G.dot(GY,plane.n)/f0));
 const sn=G.unit(G.cross(z.du,z.dv));
 const ordered=c.surfaces.map(P=>P===s?sn:plane.n);
 const eSense=c.surfaces.reduce((a,s)=>a*s.sense,1)*(e.sameSense?1:-1);
 return G.dot(T,G.cross(...ordered))*eSense*Math.sign(uv[1][j]-uv[0][j]);
};
const orientation=uv.map(derivative);
const samples=Array.from({length:65},(_,k)=>solve(y0+k*(y1-y0)/64));
let outside=0,otherRoot=0;
const held=[];
for(const P of c.chart.slice(1,-1)){
 const r=G.surfaceInverse(s,P);
 const y=i===0?r.v:r.u, x=i===0?r.u:r.v;
 if(y<y0-1e-12||y>y1+1e-12){outside++;continue;}
 if(x<a-1e-12||x>b+1e-12){otherRoot++;continue;}
 held.push(ds(P,solve(Math.max(y0,Math.min(y1,y)))));
}
const lim=prior.direct?[c.start?.p,c.end?.p]:[e.curve.p0,e.curve.p1];
const limitToActualVertex=lim.every(Boolean)?Math.max(...V.map((p,k)=>G.dist(p,lim[e.sameSense?k:1-k]))):null;
console.log(JSON.stringify({...summary,status:'certified box',i,a,b,y0,y1,frac,guard,orientation,boundErr,limitToActualVertex,sampleCount:samples.filter(Boolean).length,held:held.length,heldErr:Math.max(0,...held),outside,otherRoot}));
}
}
