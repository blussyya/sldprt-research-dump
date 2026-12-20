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
if(pair!=='plane/torus')continue;
const s=c.surfaces.find(x=>x.type==='torus'),p=c.surfaces.find(x=>x.type==='plane');
const {dot,sub,add,mul,norm,cross,dist}=G, y=G.unit(cross(s.a,s.x));
const C=dot(s.x,p.n),S=dot(y,p.n),B=dot(s.a,p.n),D=dot(sub(p.p,s.c),p.n);
const A=t=>C*Math.cos(t)+S*Math.sin(t);
const dis=a=>s.r*s.r*(a*a+B*B)-(D-s.R*a)**2;
const arg=w=>{const v=sub(w,s.c);return Math.atan2(dot(v,y),dot(v,s.x));};
const branch=w=>{const v=sub(w,s.c),z=dot(v,s.a),rho=norm(sub(v,mul(s.a,z)));
 return -B*(rho-s.R)+A(arg(w))*z;};
const evalRoot=(t,k)=>{
 const a=A(t),n=a*a+B*B,g=dis(a);
 if(!(g>=0&&n>0))return null;
 const q=D-s.R*a,j=k*Math.sqrt(g),r=s.R+(a*q-B*j)/n,z=(B*q+a*j)/n;
 return add(s.c,add(mul(add(mul(s.x,Math.cos(t)),mul(y,Math.sin(t))),r),mul(s.a,z)));
};
const row={h,group,code:q.code,edge:e.id,curve:c.node,config:q.sel.selected};
const reject=status=>console.log(JSON.stringify({...row,status}));
if(!(s.R>s.r)||!e.v?.every(x=>x!==null)) {reject('unsupported torus or edge vertices');continue;}
const V=e.v.map(k=>m.vertices.get(k).p),L=e.curve===c?[c.start?.p,c.end?.p]:[e.curve.p0,e.curve.p1];
if(!L.every(Boolean)){reject('missing limits');continue;}
const pairErr=Math.min(Math.max(dist(V[0],L[0]),dist(V[1],L[1])),Math.max(dist(V[0],L[1]),dist(V[1],L[0])));
const t=V.map(arg),sg=V.map(branch);
const k=Math.sign(sg[0]);
if(!k||sg[0]*sg[1]<=0||Math.min(...sg.map(Math.abs))<1e-14){reject('branch sign not shared or near tangent');continue;}
const endpoint=Math.max(...V.map((v,i)=>{const p=evalRoot(t[i],k);return p?dist(v,p):Infinity;}));
const tau=2*Math.PI, mod=x=>((x%tau)+tau)%tau;
const arcs=[[t[0],t[0]+mod(t[1]-t[0])],[t[1],t[1]+mod(t[0]-t[1])]];
const extrema=arcs.map(([a,b])=>{
 const m=Math.atan2(S,C),t=[a,b];
 for(let i=-3;i<=5;i++){const x=m+i*Math.PI;if(x>a&&x<b)t.push(x);}
 return Math.min(...t.map(x=>dis(A(x))));
});
const legal=extrema.map(d=>d>1e-22);
const good=legal.filter(Boolean).length;
const arc=good===1?arcs[legal.indexOf(true)]:null;
const forward=arc?legal[0]:null;
const span=arc?arc[1]-arc[0]:null;
function inArc(w){
 const step=mod(arg(w)-arc[0]);
 return step<=span+1e-10||tau-step<=1e-10;
}
const chart=c.chart.slice(1,-1).map(v=>{
 const t=arg(v),w=evalRoot(t,k);
 return {inArc:arc?inArc(v):false,error:w?dist(v,w):null,sign:branch(v)};
});
const status=good===1?'one regular direct arc':good===2?'two regular direct arcs':'no regular direct arc';
const limits=L.map(v=>{const w=evalRoot(arg(v),k);return [arc?inArc(v):null,w?dist(v,w):null,branch(v)];});
const inside=chart.filter(x=>x.inArc),outside=chart.filter(x=>!x.inArc);
const sum=(rows)=>({points:rows.length,wrongRoot:rows.filter(x=>Math.sign(x.sign)!==k).length,
 unavailable:rows.filter(x=>x.error===null).length,over1Nm:rows.filter(x=>x.error===null||x.error>1e-9).length,
 maxMetres:Math.max(0,...rows.map(x=>x.error??0))});
// A finite major-angle window can support a second path through two root mergers.
const amp=Math.hypot(C,S), phase=Math.atan2(S,C);
const aa=s.r*s.r-s.R*s.R,bb=2*D*s.R,cc=s.r*s.r*B*B-D*D;
const qd=bb*bb-4*aa*cc;
const az=qd>=0?[(-bb-Math.sqrt(qd))/(2*aa),(-bb+Math.sqrt(qd))/(2*aa)]:[];
const turns=az.filter(x=>Math.abs(x)<amp).flatMap(x=>[phase-Math.acos(x/amp),phase+Math.acos(x/amp)]);
let left=null,right=null;
if(arc)for(const t of turns)for(let i=-3;i<=3;i++){
 const u=t+i*tau;
 if(u<arc[0]&&(left===null||u>left))left=u;
 if(u>arc[1]&&(right===null||u<right))right=u;
}
const alternate=left!==null&&right!==null&&right-left<tau&&
  [left,arc[0],arc[1],right].slice(0,3).every((x,j)=>dis(A((x+[arc[0],arc[1],right][j])/2))>0);
const fins=(e.pcurves??[]).map(v=>[v.face,v.curve.type,v.sameSense]);
const diagnostic={alternate,left,right,fins,limitsOpposite:limits.map(v=>Math.sign(v[2])!==k)};
// The native oriented tangent orders the plane and torus supports as stored.
function direction(v,edge=1,first=1,second=1){
 const rel=sub(v,s.c),z=dot(rel,s.a),rad=G.unit(sub(rel,mul(s.a,z)));
 const tor=G.unit(sub(rel,mul(rad,s.R)));
 const nn=c.surfaces.map(x=>mul(x.type==='plane'?p.n:tor,x.sense)); nn[0]=mul(nn[0],first);nn[1]=mul(nn[1],second);
 const tangent=mul(cross(nn[0],nn[1]),(e.sameSense?1:-1)*edge);
 return dot(tangent,cross(s.a,rad));
}
const tangentTheta=V.map(v=>direction(v));
const signs=tangentTheta.map(v=>Math.abs(v)>1e-12?Math.sign(v):0);
const directSign=forward?1:-1;
const selected=alternate&&signs[0]===signs[1]&&signs[0]!==0?(signs[0]===directSign?'direct':'complement'):null;
let insideChosen=0,otherPath=0,outsideWindow=0,offCurve=0,maxChartMetres=0,maxChosenMetres=0;
if(selected)for(const w of c.chart.slice(1,-1)){
 let angle=arg(w);
 while(angle<left-1e-10)angle+=tau;
 while(angle>=left+tau-1e-10)angle-=tau;
 if(angle<left-1e-10||angle>right+1e-10){outsideWindow++;continue;}
 const nativeSign=Math.sign(branch(w));
 const pt=evalRoot(angle,nativeSign);
 if(!pt||dist(pt,w)>1e-9){offCurve++;continue;}
 maxChartMetres=Math.max(maxChartMetres,dist(pt,w));
 const direct=nativeSign===k&&inArc(w);
 if(direct===(selected==='direct')){insideChosen++;maxChosenMetres=Math.max(maxChosenMetres,dist(pt,w));}else otherPath++;
}
let component=null;
if(alternate){
 function loop(u){
   const t=(left+right)/2-(right-left)*Math.cos(u)/2;
   if(Math.abs(Math.sin(u))>1e-12)return evalRoot(t,Math.sin(u)>0?1:-1);
   const a=A(t),n=a*a+B*B,q=D-s.R*a;
   return add(s.c,add(mul(add(mul(s.x,Math.cos(t)),mul(y,Math.sin(t))),s.R+a*q/n),mul(s.a,B*q/n)));
 }
 const Q=Array.from({length:129},(_,i)=>loop(tau*i/128));
 const available=Q.filter(Boolean);
 const planeMetres=Math.max(...available.map(v=>Math.abs(dot(sub(v,p.p),p.n))));
 const torusMetres=Math.max(...available.map(v=>{
  const d=sub(v,s.c),z=dot(d,s.a);
  return Math.abs(Math.hypot(norm(sub(d,mul(s.a,z)))-s.R,z)-s.r);
 }));
 component={samples:available.length,planeMetres,torusMetres,closureMetres:Q[0]&&Q[128]?dist(Q[0],Q[128]):null,
   mergerDiscriminantMetresSquared:[dis(A(left)),dis(A(right))]};
}
const choose=(a)=>alternate&&a[0]===a[1]&&a[0]!==0?(a[0]===directSign?'direct':'complement'):null;
const test=(e,a,b)=>choose(V.map(v=>direction(v,e,a,b)).map(t=>Math.abs(t)>1e-12?Math.sign(t):0));
const controls={edgeFlip:test(-1,1,1),firstSupportFlip:test(1,-1,1),secondSupportFlip:test(1,1,-1),bothSupportsFlip:test(1,-1,-1)};
const oriented={tangentTheta,signs,selected,insideChosen,otherPath,outsideWindow,offCurve,maxChartMetres,maxChosenMetres,controls};
const modelStart=arc?evalRoot(forward?arc[0]:arc[1],k):null;
const modelEnd=arc?evalRoot(forward?arc[1]:arc[0],k):null;
const orderedError=modelStart&&modelEnd?Math.max(dist(modelStart,V[0]),dist(modelEnd,V[1])):null;
console.log(JSON.stringify({...row,status,pairErr,endpoint,extrema,arc,forward,orderedError,inside:sum(inside),outside:sum(outside),
  limits,diagnostic,oriented,component,alignedSense:e.sameSense,sign:k}));
}
}
