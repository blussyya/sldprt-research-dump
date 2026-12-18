'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(s=>p.resolve(s));
const tests=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_sheet_cut_supports.py'),root,maps],
                                   {env:{...process.env,NATIVE:'1'}}));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs'),G=require(reader+'/src/geom/eval');
const {add,sub,dot,mul,dist,norm}=G,T=1e-9;
const checks=[
 {before:650,after:649,support:[133,129],bores:[612,658]},
 {before:649,after:'final',support:[513,517],bores:[725,771]},
];
const face=(M,id)=>M.faces.find(x=>x.id===id);
const outward=f=>mul(f.surface.n,f.sameSense?1:-1);

function lineLoops(M,F){
 return F.loops.filter(l=>l.coedges.every(c=>M.edges.get(c.edge).curve.type==='line'))
 .map(l=>l.coedges.map(c=>M.edges.get(c.edge).v.map(i=>M.vertices.get(i).p)));
}
function loopError(a,b){
 assert.equal(a.length,b.length);
 const n=a.length,best=[];
 const d=(a,b)=>Math.min(Math.max(dist(a[0],b[0]),dist(a[1],b[1])),Math.max(dist(a[0],b[1]),dist(a[1],b[0])));
 for(const s of [1,-1])for(let j=0;j<n;j++)best.push(Math.max(...a.map((v,i)=>d(v,b[(j+n+s*i)%n]))));
 return Math.min(...best);
}
function toSegment(P,[a,b]){
 const V=sub(b,a),t=Math.min(1,Math.max(0,dot(sub(P,a),V)/dot(V,V)));
 return dist(P,add(a,mul(V,t)));
}
function pose(v){
 const a=[0,1,2].map(j=>[v[j],v[j+3],v[j+6]]);
 return {w:p=>dot(a[2],p)+v[11],normal:a[2],u:a[0]};
}
function measure(q,k,cache,before,after){
 const J=before, K=after;
 const [F]=cache.faces;assert.equal(cache.faces.length,1);
 const [O,I]=k.support.map(id=>face(J,id)),[C,D]=k.support.map(id=>face(K,id));
 assert([O,I,C,D].every(f=>f?.surface.type==='plane'));
 assert(O.body===I.body&&C.body===D.body);
 const [rect]=lineLoops(cache,F),[x]=lineLoops(J,O),[y]=lineLoops(J,I);
 const [u]=lineLoops(K,C),[v]=lineLoops(K,D);
 assert([rect,x,y,u,v].every(x=>x.length===4));
 const N=outward(O),A=q.native.A,B=q.native.B;
 const shift=sub(B,A);
 const supportError=loopError(rect,x),outerRetention=loopError(x,u),innerRetention=loopError(y,v);
 assert(Math.max(supportError,outerRetention,innerRetention)<T);
 assert(O.loops.length===1&&I.loops.length===1&&C.loops.length===3&&D.loops.length===3);
 assert(dist(outward(I),mul(N,-1))<1e-12);
 assert(dist(shift,mul(N,-q.stock))<T);
 const near=(p,l)=>Math.min(...l.map(e=>toSegment(p,e)));
 const exterior=near(A,x),interior=near(B,y);
 assert(exterior<T&&interior<T);
 assert(near(add(A,mul(N,1e-6)),x)>T&&near(add(B,mul(N,1e-6)),y)>T);
 assert(near(A,y)>T&&near(B,x)>T);
 const p=pose(q.native.poses.at(-1));
 assert(dist(N,p.normal)<1e-12);
 assert(Math.abs(p.w(A))<T&&Math.abs(p.w(B)+q.stock)<T);
 const ports=[A,B],edgesU=rect.flat().map(v=>dot(v,p.u)),lo=Math.min(...edgesU),hi=Math.max(...edgesU);
 const radiusFree=(port,unit)=>{
  const [x,y]=q.dimensionLabels.map(([,v])=>v*unit),u0=dot(port,p.u);
  return [add(port,mul(p.u,lo+x-u0)),add(port,mul(p.u,hi-y-u0))];
 };
 const predicted=ports.map(P=>radiusFree(P,.0254)),metricControl=ports.map(P=>radiusFree(P,.001));
 const result=[],used=[new Set(),new Set()];
 for(const who of k.bores){
  assert(!face(J,who));
  const H=face(K,who);
  assert.equal(H.surface.type,'cylinder');
  assert(Math.abs(Math.abs(dot(H.surface.a,N))-1)<1e-12);
  const edges=[...new Set(H.loops.flatMap(l=>l.coedges.map(c=>c.edge)))].map(j=>K.edges.get(j));
  assert.equal(edges.length,2);
  const rims=[];
  for(const E of edges){
   assert(E.curve.type==='circle'&&E.v===null);
   const j=[C,D].findIndex(F=>F.loops.some(l=>l.coedges.length===1&&l.coedges[0].edge===E.id));
   assert(j!==-1);
   const level=p.w(E.curve.c),expected=j===0?0:-q.stock;
   assert(Math.abs(level-expected)<T&&Math.abs(E.curve.r-H.surface.r)<T);
   const ev=j===0?A:B,d=sub(E.curve.c,ev),span=dot(d,p.u);
   const transverse=norm(sub(d,mul(p.u,span)));
   const errors=predicted[j].map(C=>dist(E.curve.c,C)),hit=errors.findIndex(v=>v<=T);
   assert(hit>=0&&errors[1-hit]>T&&!used[j].has(hit));
   used[j].add(hit);
   const wrong=Math.min(...metricControl[j].map(C=>dist(E.curve.c,C)));
   assert(wrong>T);
   assert(transverse<T&&Math.abs(span)>.001);
   rims.push({edge:E.id,cap:[C.id,D.id][j],levelError:Math.abs(level-expected),
              referenceAxialSeparation:Math.abs(span),referenceTransverseError:transverse,
              centrePredictionError:errors[hit],metricUnitsControl:wrong});
  }
  assert.equal(new Set(rims.map(l=>l.cap)).size,2);
  const diameter=2*H.surface.r;
  assert(Math.abs(diameter/.0254-.17)<=.005);
  result.push({face:who,diameter,rims});
 }
 assert(used.every(v=>v.size===2));
 const {native,...fields}=q;
 return {...fields,earlier:k.before,later:k.after,capPair:k.support,supportError,outerRetention,innerRetention,
          referenceErrors:[exterior,interior],sheetThickness:Math.abs(dot(shift,N)),
          d2ThicknessMismatch:Math.abs(q.d2-q.stock),bores:result};
}

const result=[];
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name));
 if(createHash('sha256').update(raw).digest('hex')!==tests[0].file)continue;
 const A=P.streams(raw),R=P.sections(A['Contents/Config-0-Partition'],0).out;
 const B=A['Contents/Config-0-ResolvedFeatures'];
 const caps=tests.map(q=>{
  const s=P.sections(B,q.support).out[0];assert(s.kind==='plain');
  const t=XT.parse(s.body,true);
  assert(!t.error&&topology(t).errors.length===0);
  return build(t);
 });
 const bytes=Buffer.from(R[0].body),parsed=XT.parse(bytes,true),sets=new Map();
 function keep(key,X,G){
  assert(!X.error&&topology(X).errors.length===0);
  sets.set(key,{g:G,M:build(X)});
 }
 keep('final',parsed,null);
 const rest=delta(Buffer.from(R[1].body),{bytes,parsed},XT,(g,v)=>{
  if([649,650].includes(g.id))keep(g.id,{...parsed,nodes:[...v.values()]},g);
 });
 assert(!rest.error&&!Object.keys(rest.mismatch??{}).length,rest.error);
 for(const [i,k] of checks.entries()){
  const {M:J}=sets.get(k.before),{M:K,g}=sets.get(k.after);
  assert((g?.to??rest.first)===k.before);
  result.push(measure(tests[i],k,caps[i],J,K));
 }
 break;
}
assert.equal(result.length,2);
console.log(JSON.stringify(result,null,2));
