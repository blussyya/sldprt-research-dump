'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,INPUT]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {inflateSync,inflateRawSync}=require('node:zlib');
const W=new Map(JSON.parse(fs.readFileSync(INPUT)).filter(q=>q.pair[0].supports.every(x=>x.contains)&&q.pair[0].planeIntersection?.normalsIndependent).map(q=>[q.file,q]));
const sha=b=>createHash('sha256').update(b).digest('hex');
const bits=Buffer.alloc(8),mask=(1n<<52n)-1n;
function exact(x){
 bits.writeDoubleLE(x);
 const b=bits.readBigUInt64LE(),e=Number((b>>52n)&2047n),mantissa=b&mask;
 const v=e?((mantissa|(1n<<52n))<<BigInt(e-1)):mantissa;
 return b>>63n?-v:v;
}
const unit=1n<<1074n;
const vec=x=>x?.length===3&&x.every(Number.isFinite)?Array.from(x,exact):null;
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0n);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const zero=x=>x.every(v=>v===0n),sgn=x=>x>0n?1:x<0n?-1:0,orientation=x=>x==='+'?1:x==='-'?-1:0;
const orient=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const ordered=(a,b,x)=>(a<=x&&x<=b)||(b<=x&&x<=a);
const contains=(a,b,c)=>orient(a,b,c)===0n&&ordered(a[0],b[0],c[0])&&ordered(a[1],b[1],c[1]);
function intersects(a,b,c,d){
 const u=sgn(orient(a,b,c)),v=sgn(orient(a,b,d)),m=sgn(orient(c,d,a)),n=sgn(orient(c,d,b));
 return u*v<0&&m*n<0||contains(a,b,c)||contains(a,b,d)||contains(c,d,a)||contains(c,d,b);
}
function polygon(N,body,face,loop,support,shared,other){
 const fail=reason=>({face:face?.index??null,reason});
 if(face?.name!=='FACE'||support?.name!=='PLANE'||other?.name!=='PLANE')return fail('non-plane face');
 if(loop?.name!=='LOOP'||loop.values.face!==face.index)return fail('not an owned loop');
 const p=vec(support.values.pvec),n=vec(support.values.normal),p2=vec(other.values.pvec),n2=vec(other.values.normal);
 if(!p||!n||!p2||!n2||zero(n)||zero(n2))return fail('missing plane frame');
 const root=loop.values.fin,F=[],seen=new Set(),types=new Set();
 let i=root;
 while(i&&!seen.has(i)){
  seen.add(i);const f=N.get(i),t=N.get(f?.values.other),e=N.get(f?.values.edge),c=N.get(e?.values.curve);
  if(f?.name!=='FIN'||f.values.loop!==loop.index||!orientation(f.values.sense)||t?.name!=='FIN'
       ||t.values.other!==f.index||t.values.sense===f.values.sense||t.values.edge!==e?.index
       ||e?.name!=='EDGE'||e.values.owner!==body||e.values.fin!==(f.values.sense==='+'?f.index:t.index))
   return fail('unbound reciprocal FIN');
  types.add(c?.name??'missing');
  F.push({f,t,e,c});
  i=f.values.forward;
 }
 if(i!==root||F.length<3)return fail('unclosed face loop');
 if(types.size!==1||!types.has('LINE'))return {face:face.index,segments:F.length,reason:'nonlinear boundary',curveTypes:[...types].sort()};
 const verts=[],ids=[],edges=[],controls={};
 let sharedIndex=-1;
 for(let j=0;j<F.length;j++){
  const {f,t,e,c}=F[j],prev=F[(j+F.length-1)%F.length].f,next=F[(j+1)%F.length].f;
  const a=N.get(t.values.vertex),b=N.get(f.values.vertex);
  if(f.values.backward!==prev.index||next.values.backward!==f.index||prev.values.vertex!==a?.index||a?.name!=='VERTEX'
       ||b?.name!=='VERTEX'||a.index===b.index||a.values.owner!==body||b.values.owner!==body)return fail('boundary endpoint incidence refused');
  const x=vec(N.get(a.values.point)?.values.pvec),y=vec(N.get(b.values.point)?.values.pvec);
  const o=vec(c.values.pvec),d=vec(c.values.direction);
  if(!x||!y||!o||!d||zero(d)||zero(sub(x,y)))return fail('missing literal bounded side');
  const checks=[dot(n,sub(o,p))===0n,dot(n,d)===0n,zero(cross(sub(x,o),d)),zero(cross(sub(y,o),d))];
  if(checks.some(x=>!x))
   return {...fail('boundary has inexact native support or endpoint'),refusedEdge:e.index,
           literalContainment:checks.slice(0,2),nativeEndpointContainment:checks.slice(2,4)};
  if(f.values.curve||t.values.curve)return fail('auxiliary FIN curve not checked');
  if(sgn(dot(sub(y,x),d))*orientation(c.values.sense)*orientation(f.values.sense)!==1)
   return {...fail('boundary LINE sense disagrees with FIN traversal'),refusedEdge:e.index};
  verts.push(x);ids.push(a.index);edges.push(e.index);
  if(e.index===shared){if(sharedIndex>=0)return fail('shared EDGE repeated');sharedIndex=j;}
 }
 if(sharedIndex<0||new Set(ids).size!==ids.length||new Set(verts.map(x=>x.join(':'))).size!==verts.length)
  return fail('missing shared edge or repeated vertex');
 const N0=n.findIndex(x=>x!==0n),axes=[(N0+1)%3,(N0+2)%3],pol=verts.map(v=>axes.map(k=>v[k])),size=pol.length;
 let trials=0;
 for(let j=0;j<size;j++)for(let k=j+1;k<size;k++){
  if(k===j+1||j===0&&k===size-1)continue;
  trials++;
  if(intersects(pol[j],pol[(j+1)%size],pol[k],pol[(k+1)%size]))return fail('nonadjacent boundary intersection');
 }
 for(let j=0;j<size;j++){
  const a=pol[(j+size-1)%size],b=pol[j],c=pol[(j+1)%size];
  if(orient(a,b,c)===0n&&(contains(a,b,c)||contains(b,c,a)))return fail('adjacent boundary overlap');
 }
 const area=pol.reduce((sum,a,j)=>{const b=pol[(j+1)%size];return sum+a[0]*b[1]-a[1]*b[0];},0n);
 if(!area)return fail('zero projected area');
 const winding=sgn(area)*sgn(n[N0]),faceWinding=orientation(face.values.sense)*orientation(support.values.sense);
 const sides=verts.map(x=>sgn(dot(n2,sub(x,p2))));
 const last=(sharedIndex+1)%size, expected=sides.filter((_,j)=>j!==sharedIndex&&j!==last);
 const onlySharedSegment=sides[sharedIndex]===0&&sides[last]===0&&expected.every(x=>x!==0&&x===expected[0]);
 return {face:face.index,loop:loop.index,segments:pol.length,nonadjacentPairs:trials,winding,faceWinding,windingAgreement:winding===faceWinding,
         endpoints:[ids[sharedIndex],ids[last]],otherPlaneSides:sides,onlySharedSegment,rawVertices:verts,rawWinding:pol,axes,area};
}
function inside(poly,point){
 let w=0;
 for(let j=0;j<poly.length;j++){
  const x=poly[j],y=poly[(j+1)%poly.length];
  if(contains(x,y,point))return false;
  const z=orient(x,y,point);
  if(x[1]<=point[1] && point[1]<y[1] && z>0n)w++;
  if(y[1]<=point[1] && point[1]<x[1] && z<0n)w--;
 }
 return Math.abs(w)===1;
}
function segmentDistant(c,a,b,r){
 const A=sub(c,a),B=sub(c,b),D=sub(b,a);
 const DD=dot(D,D),q=dot(A,D),rr=r*r;
 if(!DD)return false;
 if(q<=0n)return dot(A,A)>rr;
 if(q>=DD)return dot(B,B)>rr;
 const X=cross(A,D);
 return dot(X,X)>rr*DD;
}
function fullRing(N,body,loop,face,n,origin,n2,origin2,side,outer){
 const out={loop:loop.index};
 const fin=N.get(loop.values.fin),edge=N.get(fin?.values.edge),op=N.get(fin?.values.other);
 if(fin?.name!=='FIN'||fin.values.loop!==loop.index||fin.values.forward!==fin.index||fin.values.backward!==fin.index)
    return {...out,reason:'not a one-FIN ring'};
 if(edge?.name!=='EDGE'||edge.values.owner!==body||!orientation(fin.values.sense)||op?.name!=='FIN'
     ||op.values.other!==fin.index||op.values.edge!==edge.index||op.values.sense===fin.values.sense
     ||edge.values.fin!==(fin.values.sense==='+'?fin.index:op.index))
     return {...out,reason:'ring reciprocal EDGE ownership refused'};
 if(fin.values.vertex||op.values.vertex||fin.values.curve||op.values.curve)
     return {...out,reason:'ring uses endpoints or auxiliary FIN geometry'};
 const c=N.get(edge.values.curve);
 if(c?.name!=='CIRCLE')return {...out,reason:'not a literal CIRCLE'};
 const C=vec(c.values.centre),A=vec(c.values.normal),frameX=vec(c.values.x_axis);
 if(!C||!A||!frameX||dot(A,A)!==unit*unit||dot(frameX,frameX)!==unit*unit||dot(A,frameX)!==0n
     ||!(c.values.radius>0)||!Number.isFinite(c.values.radius))
     return {...out,reason:'ring frame refused'};
 const opLoop=N.get(op.values.loop),opFace=N.get(opLoop?.values.face);
 const opShell=N.get(opFace?.values.shell)??N.get(opFace?.values.front_shell);
 if(opLoop?.name!=='LOOP'||opFace?.name!=='FACE'||opFace.index===face.index||opShell?.values.body!==body)
     return {...out,reason:'ring opposite face ownership refused'};
 const r=exact(c.values.radius),winding=orientation(fin.values.sense)*orientation(c.values.sense)*sgn(dot(A,n));
 const normalParallel=zero(cross(A,n)),centreOnPlane=dot(n,sub(C,origin))===0n;
 const plane=normalParallel&&centreOnPlane;
 const windingHole=winding!==0&&winding===-outer.winding;
 const testRadius=z=>inside(outer.rawWinding,outer.axes.map(i=>C[i]))
  &&outer.rawVertices.every((a,j)=>segmentDistant(C,a,outer.rawVertices[(j+1)%outer.rawVertices.length],z));
 const contained=testRadius(r);
 const h=dot(n2,sub(C,origin2)),NN=dot(n,n),A2=dot(n2,n2),k=dot(n2,n);
 const away=sgn(h)===side&&h*h*NN>r*r*(A2*NN-k*k);
 return {...out,edge:edge.index,curve:c.index,plane,normalParallel,centreOnPlane,winding,windingHole,contained,away,
         controls:{wrongWindingPass:-winding===-outer.winding,wrongSidePass:sgn(h)===-side&&h*h*NN>r*r*(A2*NN-k*k),
                   radiusTimes1024Fits:testRadius(1024n*r)},C,r};
}
function domain(N,body,face,support,shared,other){
 if(face?.name!=='FACE'||support?.name!=='PLANE'||other?.name!=='PLANE')return {face:face?.index??null,reason:'not a planar face'};
 const p=vec(support.values.pvec),n=vec(support.values.normal),p2=vec(other.values.pvec),n2=vec(other.values.normal);
 const loops=[],seen=new Set();
 for(let q=face.values.loop;q;){
  const l=N.get(q);
  if(l?.name!=='LOOP'||l.values.face!==face.index||seen.has(q))return {face:face.index,reason:'unclosed owned loop list'};
  loops.push(l);seen.add(q);q=l.values.next;
 }
 function has(l){
  const visited=new Set(),f0=l.values.fin;
  for(let t=f0;t;){
   const f=N.get(t);
   if(f?.name!=='FIN'||f.values.loop!==l.index||visited.has(t))return false;
   if(f.values.edge===shared)return true;
   visited.add(t);t=f.values.forward;if(t===f0)break;
  }
  return false;
 }
 const candidates=loops.filter(has);
 if(candidates.length!==1)return {face:face.index,loops:loops.length,reason:'not one shared-edge loop'};
 const exterior=candidates[0],outer=polygon(N,body,face,exterior,support,shared,other);
 if(!outer.rawVertices)return {...outer,loops:loops.length};
 const {rawVertices,rawWinding,axes,area,...redacted}=outer,side=outer.otherPlaneSides.find(x=>x!==0);
 const H=loops.filter(l=>l!==exterior).map(l=>fullRing(N,body,l,face,n,p,n2,p2,side,outer));
 const conflicts=[];let pairs=0;
 for(let i=0;i<H.length;i++)for(let j=i+1;j<H.length;j++){
  if(!H[i].C||!H[j].C)continue;
  pairs++;
  const diff=sub(H[i].C,H[j].C),rr=H[i].r+H[j].r;
  if(dot(diff,diff)<=rr*rr)conflicts.push([H[i].loop,H[j].loop]);
 }
 const holes=H.map(({C,r,...rest})=>rest);
 return {...redacted,loops:loops.length,holes,pairs,conflicts,exactDomain:outer.onlySharedSegment&&outer.windingAgreement
     &&!conflicts.length&&holes.every(h=>h.plane&&h.windingHole&&h.contained&&h.away)};
}
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=W.get(h);if(!q)continue;W.delete(h);
 const A=L.archive(raw),part=A.exact('Config-'+q.config+'-Partition')??(q.config===0?A.exact('Partition'):null);
 const sections=P.sections(A.read(part),0,{inflate:inflateSync,inflateRaw:inflateRawSync});assert(!sections.error);
 const data=sections.out.find(x=>x.kind==='partition'),parsed=X.parse(Buffer.from(data.body),true);
 assert(!parsed.error&&parsed.terminated&&parsed.consumed===parsed.total);
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),proof=q.pair[0],p=proof.supports;
 assert.equal(proof.state,'base');assert.equal(L.bodies(parsed).find(x=>x.ptr===proof.body)?.member,1);
 const a=domain(N,proof.body,N.get(p[0].face),N.get(p[0].support),proof.edge,N.get(p[1].support));
 const b=domain(N,proof.body,N.get(p[1].face),N.get(p[1].support),proof.edge,N.get(p[0].support));
 const reverse=!!(a.endpoints&&b.endpoints&&a.endpoints[0]===b.endpoints[1]&&a.endpoints[1]===b.endpoints[0]);
 out.push({file:h,config:q.config,code:q.code,edge:proof.edge,faces:[a,b],reverse,
           sameOrder:!!(a.endpoints&&b.endpoints&&a.endpoints[0]===b.endpoints[0]&&a.endpoints[1]===b.endpoints[1]),
           exactFiniteSharedBoundary:Boolean(reverse&&a.exactDomain&&b.exactDomain)});
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file))));
