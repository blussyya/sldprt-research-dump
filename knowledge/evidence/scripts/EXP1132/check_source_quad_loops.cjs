'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,source,depthReport,orientationReport]=process.argv.slice(2).filter(x=>!x.startsWith("--owner=")).map(x=>p.resolve(x));
const owner=Number(process.argv.find(x=>x.startsWith("--owner="))?.slice(8)??139);
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},T=1e-9;
const display=require(reader+'/src/display'),predictions=new Map(),pack=new DataView(new ArrayBuffer(4));
const orientation=orientationReport?
 new Map(JSON.parse(fs.readFileSync(orientationReport)).rows.map(r=>[r.file+':'+r.stream+':'+r.at,r.forward])):null;
let rawPart;
const f32=x=>{pack.setFloat32(0,x,true);return pack.getUint32(0,true);};
const pointKey=v=>v.map(x=>Math.fround(x)||0).join(':');
const group=v=>[...new Set(v.map(pointKey))].sort().join('|');
const loopTris=[2,3,1,1,3,0];
const depths=JSON.parse(fs.readFileSync(depthReport)),height=new Map(depths.map(x=>[x.stream,[x.nearLevel,x.farLevel]])),out=[];
const W=JSON.parse(fs.readFileSync(source)).rows.filter(r=>r.owner===owner&&r.primary.some(x=>x[2]==='line'));
for(const r of W){
 r.states=0;r.pairs=[];r.closedCount=0;r.unmatchedName=0;
 const H=height.get(r.stream);
 if(!H||H.length!==2||H[0]===H[1])throw Error('source depth missing');
 r.H=H;
}
function ring(N,F){
 const l=N.get(F.values.loop);
 if(!l||l.values.next)return null;
 const f=l.values.fin,R=[];
 for(let j=f;j;){
  const fin=N.get(j),ed=N.get(fin?.values.edge),other=N.get(fin?.values.other);
  const x=N.get(N.get(other?.values.vertex)?.values.point)?.values.pvec;
  const y=N.get(N.get(fin?.values.vertex)?.values.point)?.values.pvec;
  if(!x||!y||N.get(ed?.values.curve)?.name!=='LINE')return null;
  R.push([x,y]);
  j=fin.values.forward;
  if(j===f)break;
  if(R.length>=4)return null;
 }
 if(R.length!==4||R.some((a,i)=>G.dist(a[1],R[(i+1)%4][0])>T))return null;
 return R.map(e=>e[0]);
}
function align(a,b){
 const tests=[];
 for(let r of [0,1])for(let i=0;i<4;i++){
  const err=Math.max(...b.map((x,j)=>G.dist(x,a[(i+(r?-j:j)+4)%4])));
  tests.push([err,i,r]);
 }
 return tests.sort((a,b)=>a[0]-b[0])[0];
}
function test(nodes,rows,stage){
 const N=new Map(nodes.map(n=>[n.index,n])),last=new Map(),named=new Map();
 for(const n of nodes){
  if(n.type!==81)continue;
  const type=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(type==='LAST_BODY_MODIFYING_FEATURE_ID'&&v.length===1)last.set(n.values.owner,v[0]);
  if(type!=='FACE_ID_2001'||v.length<7||v[0]!==83)continue;
  const F=N.get(n.values.owner),S=N.get(F?.values.surface);
  if(F?.type!==14||S?.name!=='PLANE')continue;
  const body=N.get(F.values.shell||F.values.front_shell)?.values.body;
  const key=[v[1],v[2]>>>0,...v.slice(4,7)].join(':');
  if(!named.has(key))named.set(key,[]);
  named.get(key).push({F,body,S});
 }
 for(const q of rows){
  q.states++;
  const k=[q.owner,q.stamp,...q.keys].join(':'),faces=named.get(k)??[];
  if(!faces.length)q.unmatchedName++;
  for(const {F,body,S}of faces){
   if(last.get(body)!==q.owner)continue;
   const R=ring(N,F);
   if(!R)continue;
   q.closedCount++;
   const U=G.unit(q.normal),goal=(AB,h)=>G.add(AB,G.mul(U,h));
   for(const x of q.primary){
    if(x[2]!=='line')continue;
    const A=x[4],B=x[5],h0=q.H[0],h1=q.H[1];
    const Q=[goal(A,h0),goal(B,h0),goal(B,h1),goal(A,h1)];
    const C=[Q[0],Q[1],goal(B,-h1),goal(A,-h1)];
    let n=S.values.normal;
    if(F.values.sense=== '-')n=G.mul(n,-1);
    if(S.values.sense=== '-')n=G.mul(n,-1);
    const dir=G.dot(G.cross(G.sub(Q[1],Q[0]),G.sub(Q[2],Q[1])),n);
    const forward=orientation?.get(q.file+':'+q.stream+':'+x[3]);
    if(orientation&&forward===undefined)continue;
    const outward=orientation?forward===(h1>h0):dir>0;
    const order=outward?Q:[Q[1],Q[0],Q[3],Q[2]];
    const direct=Math.max(...R.map((r,i)=>G.dist(order[i],r)));
    const modelBits=loopTris.map(i=>R[i].map(f32));
    const predBits=loopTris.map(i=>order[i].map(f32));
    const nativeF32Exact=JSON.stringify(modelBits)===JSON.stringify(predBits);
    if(direct<=T){
     const k=group(order), f=F.values.node_id??F.index;
     if(!predictions.has(k))predictions.set(k,new Map());
     const sig=JSON.stringify(predBits);
     const P=predictions.get(k);
     if(!P.has(sig))P.set(sig,{p:predBits,ids:new Set(),records:new Set(),streams:new Set()});
     const V=P.get(sig); V.ids.add(f);V.records.add(q.stream+':'+q.at);V.streams.add(q.stream);
    }
    q.pairs.push({state:stage,face:F.values.node_id??F.index,body,source:x[3],matched:align(Q,R),
                  direct,nativeF32Exact,reversedDepth:align(C,R)[0],...(orientation?{nativeNormalControl:outward===(dir>0)}:{})});
   }
  }
 }
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,rel)),file=createHash('sha256').update(b).digest('hex');
 const Q=W.filter(q=>q.file===file);
 if(!Q.length)continue;
 rawPart=b;
 const ss=Object.fromEntries(Object.entries(P.streams(b,codec)).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k))),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz'))));
 for(const i of new Set(Q.map(q=>q.stream))){
  const r=Q.filter(q=>q.stream===i),name=ix.streams[i].name;
  const sections=P.sections(ss[name.replace(/-ResolvedFeatures$/,'-Partition')],0,codec).out;
  for(const [j,q]of sections.entries()){
   if(q.kind!=='partition')continue;
   const bytes=Buffer.from(q.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   test(parsed.nodes,r,[j,null]);
   if(sections[j+1]?.kind==='deltas')delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>test([...live.values()],r,[j,g.id]));
  }
 }
}
for(const q of W)out.push({file:q.file,stream:q.stream,at:q.at,states:q.states,noName:q.unmatchedName,
                           loops:q.closedCount,checks:q.pairs});
const displayResult=display.parseSLDPRT(rawPart,codec.inflateRaw,codec.inflate);
const observed=displayResult.faces;
const displayChecks=[], closest=[];
const de=x=>{pack.setUint32(0,x,true);return pack.getFloat32(0,true);};
const eligiblePredictions=[...predictions.entries()].flatMap(([k,A])=>[...A.values()].map(x=>({V:x.p.map(v=>v.map(de)),x})));
let eligibleDisplay=0;
for(const f of observed){
 if(f.triangleIndices.length!==6)continue;
 const V=[...f.triangleIndices].map(i=>Array.from(f.vertices.slice(3*i,3*i+3)));
 if(new Set(V.map(pointKey)).size!==4)continue;
 eligibleDisplay++;
 const VI=[...new Map(V.map(x=>[pointKey(x),x])).values()];
 const xerr=P=>{
  const Y=[...new Map(P.V.map(x=>[pointKey(x),x])).values()];
  if(Y.length!==4)return Infinity;
  const closest=VI.map(x=>Y.map((y,j)=>[G.dist(x,y),j]).sort((a,b)=>a[0]-b[0])[0]);
  if(new Set(closest.map(x=>x[1])).size!==4)return Infinity;
  return Math.max(...closest.map(x=>x[0]));
 };
 const E=eligiblePredictions.map(p=>[xerr(p),p]).sort((a,b)=>a[0]-b[0]);
 if(E.length&&Number.isFinite(E[0][0]))closest.push(E[0][0]);
 const candidates=predictions.get(group(V));
 if(!candidates?.size)continue;
 const rawId=f.metadata?.rawId??null;
 const M=[...candidates.values()]; const exact=M.filter(x=>JSON.stringify(x.p)===JSON.stringify(V.map(v=>v.map(f32))));
 const order=M.filter(x=>JSON.stringify(x.p.map(v=>v.map(n=>n===0x80000000?0:n)))===
                         JSON.stringify(V.map(v=>v.map(x=>f32(x)===0x80000000?0:f32(x)))));
 displayChecks.push({rawId,candidates:M.length,ids:M.flatMap(x=>[...x.ids]),ordered:order.length,exact:exact.length,
                     eligibleStreams:[...new Set(M.flatMap(x=>[...x.streams]))],
                     records:M.flatMap(x=>[...x.records])});
}
console.log(JSON.stringify({native:out,displayChecks,predictedCornerSets:predictions.size,
 display:{...displayResult.stats,errors:displayResult.errors,eligibleDisplay,nearest:closest.length?Math.min(...closest):null,
          within20nm:closest.filter(r=>r<=20e-9).length}},null,1));
