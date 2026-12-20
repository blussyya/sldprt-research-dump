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
function polygon(N,body,face,support,shared,other){
 const fail=reason=>({face:face?.index??null,reason});
 if(face?.name!=='FACE'||support?.name!=='PLANE'||other?.name!=='PLANE')return fail('non-plane face');
 const loop=N.get(face.values.loop);
 if(loop?.name!=='LOOP'||loop.values.face!==face.index)return fail('not one owned loop');
 if(loop.values.next){
  const all=new Set();let cur=loop.index;
  while(cur){
   const l=N.get(cur);
   if(l?.name!=='LOOP'||l.values.face!==face.index||all.has(cur))return fail('unclosed owned loop chain');
   all.add(cur);cur=l.values.next;
  }
  return {face:face.index,loops:all.size,reason:'more than one owned loop'};
 }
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
  if(dot(n,sub(o,p))!==0n||dot(n,d)!==0n||!zero(cross(sub(x,o),d))||!zero(cross(sub(y,o),d)))
   return fail('boundary has inexact native support or endpoint');
  if(f.values.curve||t.values.curve)return fail('auxiliary FIN curve not checked');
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
         endpoints:[ids[sharedIndex],ids[last]],otherPlaneSides:sides,onlySharedSegment};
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
 const a=polygon(N,proof.body,N.get(p[0].face),N.get(p[0].support),proof.edge,N.get(p[1].support));
 const b=polygon(N,proof.body,N.get(p[1].face),N.get(p[1].support),proof.edge,N.get(p[0].support));
 const reverse=!!(a.endpoints&&b.endpoints&&a.endpoints[0]===b.endpoints[1]&&a.endpoints[1]===b.endpoints[0]);
 out.push({file:h,config:q.config,code:q.code,edge:proof.edge,faces:[a,b],reverse,
           exactFiniteSharedBoundary:reverse&&a.onlySharedSegment&&b.onlySharedSegment&&a.windingAgreement&&b.windingAgreement});
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file))));
