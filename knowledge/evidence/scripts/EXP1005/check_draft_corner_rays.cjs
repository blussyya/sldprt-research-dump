'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,args]=process.argv.slice(2).map(x=>p.resolve(x)),codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval'));
const W=new Map(JSON.parse(fs.readFileSync(args)).rows.filter(q=>!q.direct&&q.slopeRatioWhenDifferent!==null&&Math.abs(q.slopeRatioWhenDifferent-Math.SQRT2)<=2e-15)
 .map(q=>[q.file,q]));
const hash=b=>createHash('sha256').update(b).digest('hex');
const {sub,dot,cross,unit,norm,mul,dist}=G,T=1e-9,A=1e-11;
const R=[];
for(const f of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(f))continue;
 const bytes=fs.readFileSync(p.join(root,f)),h=hash(bytes),q=W.get(h);
 if(!q)continue;
 W.delete(h);
 const owner=h.startsWith('361e7dbb')?386:57;
 const basis=h.startsWith('361e7dbb')?[0,1,0]:[0,0,1];
 const all=P.streams(bytes,codec),m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 const key=m.streams[q.stream].name.replace(/ResolvedFeatures$/,'Partition'),display=all[m.streams[q.stream].name];
 const point=a=>[0,8,16].map(o=>display.readDoubleLE(q.at+a+o));
 const draws=[sub(point(56),point(80)),sub(point(104),point(128))];
 const drawH=Math.abs(dot(draws[1],unit(draws[0]))),drawL=norm(draws[1]);
 const pivot=point(80),tip=point(104);
 const lineError=(a,b)=>Math.min(dist(a,pivot)+dist(b,tip),dist(b,pivot)+dist(a,tip));
 const r={file:h,stream:q.stream,owner,basis,nativeStates:0,unbuildableStates:0,displayRayLengthMetres:drawL,displayAxialLengthMetres:drawH,
  theta:q.typedAngleRadians,apparent:q.angleBetweenRaysRadians,supports:[]};
 R.push(r);
 const slope=x=>Math.atan2(norm(cross(x,basis)),Math.abs(dot(x,basis)));
 function inspect(x,state){
  r.nativeStates++;
  let M;
  try{M=build(x);}catch{r.unbuildableStates++;return;}
  const use=new Map();
  for(const f of M.faces){
   if(f.surface.type!=='plane')continue;
   const n=f.surface.n;
   if(Math.abs(Math.asin(Math.abs(dot(n,basis)))-q.typedAngleRadians)>A)continue;
   for(const l of f.loops)for(const e of l.coedges){
    if(!use.has(e.edge))use.set(e.edge,[]);
    use.get(e.edge).push(f);
   }
  }
  for(const [id,F]of use){
   if(F.length!==2)continue;
   const e=M.edges.get(id);
   if(!e.v)continue;
   const c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
   if(c.type!=='line')continue;
   const ns=F.map(f=>f.surface.n),horizontal=ns.map(v=>unit(sub(v,mul(basis,dot(v,basis)))));
   const d=Math.abs(dot(horizontal[0],horizontal[1]));
   if(d>A)continue;
   const [x,y]=e.v.map(i=>M.vertices.get(i).p),v=sub(y,x),height=Math.abs(dot(v,basis)),len=norm(v);
   const theta=slope(unit(v));
   const angleErr=Math.abs(theta-q.angleBetweenRaysRadians),measured=unit(draws[1]);
   const delta=mul(basis,1e-6);
   const vErr=Math.min(dist(v,draws[1]),dist(mul(v,-1),draws[1]));
   const vParallel=1-Math.abs(dot(unit(v),measured));
   r.supports.push({state,edge:id,faces:F.map(f=>f.id),orthogonalSideNormalError:d,
    apparentRadians:theta,apparentErrorRadians:angleErr,worldLengthMetres:len,axialLengthMetres:height,
    firstRayParallelToPull:Math.abs(norm(cross(unit(draws[0]),basis)))<=A,
    vectorErrorMetres:vErr,parallelError:vParallel,endpointErrorMetres:lineError(x,y),
    shiftedEndpointErrorMetres:lineError(sub(x,delta),sub(y,delta)),
    axialShiftControl:Math.abs(height-(drawH+T*1000))<=T,
    singleSideSlopeControl:angleErr<=A&&Math.abs(theta-q.typedAngleRadians)<=A,
    rayLengthErrorMetres:Math.abs(len-drawL),axialLengthErrorMetres:Math.abs(height-drawH),withinLength:Math.abs(len-drawL)<=T});
  }
 }
 const blocks=P.sections(all[key],0).out;
 for(const [i,s]of blocks.entries()){
  if(s.kind!=='partition')continue;
  const b=Buffer.from(s.body),x=XT.parse(b,true);
  if(x.error)continue;
  inspect(x,i+':head');
  if(blocks[i+1]?.kind!=='deltas')continue;
  const d=delta(Buffer.from(blocks[i+1].body),{bytes:b,parsed:x},XT,(g,live)=>inspect({...x,nodes:[...live.values()]},i+':'+g.id));
  if(d.error)r.deltaError=d.error;
 }
}
if(W.size)throw Error('Missing fixture');
for(const r of R){
 const c=r.supports,matched=c.filter(x=>x.apparentErrorRadians<=A&&x.withinLength);
 r.counts={cornerEdges:c.length,cornerStates:new Set(c.map(x=>x.state)).size,
  exactLengthAngle:matched.length,matchingStates:new Set(matched.map(x=>x.state)).size,
  matchingHeads:matched.filter(x=>x.state.endsWith(':head')).length,
  worldEndpointMatches:matched.filter(x=>x.endpointErrorMetres<=2*T).length,
  worldVectorMatches:matched.filter(x=>x.vectorErrorMetres<=T).length,
  axialShiftControl:c.filter(x=>x.apparentErrorRadians<=A&&x.axialShiftControl).length,
  singleSideSlopeControl:c.filter(x=>x.singleSideSlopeControl).length};
}
console.log(JSON.stringify(R,null,1));
