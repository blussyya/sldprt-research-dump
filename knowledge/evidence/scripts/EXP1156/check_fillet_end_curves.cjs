'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,children,groups,witness,radii]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'),{interval}=require(reader+'/src/brep/compare'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const json=x=>JSON.parse(fs.readFileSync(x));
const exportCharts=process.argv.includes('--emit-strip-charts');
const exportNativeFrame=process.argv.includes('--emit-native-cylinder-frame');
const exportNativeEnds=process.argv.includes('--emit-native-end-intervals');
if(exportNativeEnds&&!(exportCharts&&exportNativeFrame))throw Error('native end intervals require both chart flags');
const C=json(children),E=json(groups),N=json(witness), W=new Map(),scope=new Map();
const ck=(file,stream,at)=>[file,stream,at].join(':');
const radi=new Map(json(radii).rows.map(r=>[ck(r.file,r.stream,r.parent),r.value]));
const keys=new Map(C.rows.map(r=>[ck(r.file,r.stream,r.at),r.words[2][0]]));
const original=new Map(C.groups.map(q=>[ck(q.file,q.stream,q.parent),q]));
for(const q of N)for(const w of q.witnesses)for(const x of w.checks){
 if(x.complete.length!==1||x.shiftedKeys.length)continue;
 const k=ck(q.file,q.stream,x.at);
 if(!scope.has(k))scope.set(k,[]);
 scope.get(k).push({fins:x.complete[0].fin,edge:x.complete[0].edge,atom:w.atom,archive:w.comparing,curve:x.complete[0].curve});
}
for(const q of E.groups){
 const radius=radi.get(ck(q.file,q.stream,q.parent));if(radius===undefined)continue;
 const g=original.get(ck(q.file,q.stream,q.parent)),ks=g.children.map(x=>keys.get(ck(q.file,q.stream,x[0])));
 const tests=q.rows.map((e,i)=>({i,rows:scope.get(ck(q.file,q.stream,e.at))??[]})).filter(r=>r.rows.length===1)
 .map(({i,rows:[r]})=>({...r,i,expected:ks[i]}));
 if(!tests.length)continue;
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push({stream:q.stream,code:q.code,parent:q.parent,owner:q.owner,stamp:g.stamp,keys:ks,radius,tests});
}

function named(model){
 const N=new Map(model.nodes.map(n=>[n.index,n])),bodies=new Map(),faces=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const k=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  const owner=N.get(n.values.owner);
  if(k==='ATOM_ID_2001'&&owner?.name==='BODY'){
   const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(v.length===1){
    if(!bodies.has(v[0]))bodies.set(v[0],[]);
    bodies.get(v[0]).push(n.values.owner);
   }
  }
  if(k==='FACE_ID_2001'&&owner?.type===14){
   const b=N.get(owner.values.shell||owner.values.front_shell)?.values.body;
   const v=N.get(n.values.fields[2])?.values?.values;
   if(v?.[0]!==72||v.length<5||!b)continue;
   if(!faces.has(b))faces.set(b,[]);
   faces.get(b).push({face:owner.values.node_id??owner.index,owner:v[1],stamp:v[2]>>>0,key:v[4]});
  }
 }
 return {bodies,faces};
}

const base=c=>c?.type==='trimmed'?base(c.basis):c;
function vertices(M,face){
 return [...new Set(face.loops.flatMap(l=>l.coedges.flatMap(e=>M.edges.get(e.edge)?.v??[])))]
         .map(id=>M.vertices.get(id)?.p).filter(Boolean);
}
function predict(t,q,A,B){
 const a=A.meta.bodies.get(t.atom),b=B.meta.bodies.get(t.atom);
 if(a?.length!==1||b?.length!==1)return {reason:'body'};
 const earlier=A.model.edges.get(t.edge),c=base(earlier?.curve);
 if(c?.type!=='line')return {reason:'not-line'};
 const walls=t.fins.map(id=>A.faces.get(id)?.surface);
 if(walls.some(f=>f?.type!=='plane'))return {reason:'not-two-planes'};
 const pa=earlier.v?.map(v=>A.model.vertices.get(v)?.p).filter(Boolean)??[];
 if(pa.length!==2)return {reason:'no-endpoints'};
 const t0=G.unit(G.sub(pa[1],pa[0]));
 const [n1,n2]=t.fins.map((id,j)=>G.mul(walls[j].n,A.faces.get(id).sameSense?1:-1));
 const cos=G.dot(n1,n2),turn=G.dot(G.cross(n1,n2),t0);
 if(Math.abs(turn)<1e-7||1+cos<1e-7)return {reason:'parallel-planes'};
 const polarity=turn>0?-1:1;
 const center=(r,sign)=>G.add(pa[0],G.mul(G.add(n1,n2),r*sign/(1+cos)));
 const labels=(B.meta.faces.get(b[0])??[]).filter(r=>r.owner===q.owner&&r.stamp===q.stamp&&r.key===t.expected);
 if(labels.length!==1)return {reason:'later-key-not-unique',faces:labels.length};
 const f=B.faces.get(labels[0].face),S=f?.surface;
 if(S?.type!=='cylinder')return {reason:'later-surface-not-cylinder',surface:S?.type};
 const distance=(r,sign)=>G.norm(G.cross(G.sub(S.p,center(r,sign)),t0));
 const c0=center(q.radius,polarity), c1=G.add(c0,G.sub(pa[1],pa[0]));
 const lines=[...new Set(f.loops.flatMap(l=>l.coedges.map(e=>e.edge)))].map(id=>{
  const e=B.model.edges.get(id),c=base(e?.curve),vs=e?.v?.map(v=>B.model.vertices.get(v)?.p);
  return {id,c,vs};
 }).filter(x=>x.c?.type==='line'&&x.vs?.length===2&&x.vs.every(Boolean));
 const nearby=q.tests.filter(k=>k.atom===t.atom&&k.archive.join(':')===t.archive.join(':'));
 const knownEdges=new Set(nearby.map(k=>k.edge));
 function mateRail(e,wall){
  const M=nearby.filter(r=>r.edge===e&&r.fins.includes(wall));
  if(M.length!==1)return;
  const [m]=M,E=A.model.edges.get(e);
  if(base(E?.curve)?.type!=='line'||E.v?.length!==2)return;
  const V=E.v.map(x=>A.model.vertices.get(x)?.p);
  if(!V.every(Boolean))return;
  const F=m.fins.map(v=>A.faces.get(v));
  if(F.some(v=>v?.surface?.type!=='plane'))return;
  const [a,b]=F.map(v=>G.mul(v.surface.n,v.sameSense?1:-1)),N=m.fins[0]===wall?a:b;
  const dir=G.unit(G.sub(V[1],V[0])),turn=G.dot(G.cross(a,b),dir),den=1+G.dot(a,b);
  if(Math.abs(turn)<1e-7||den<1e-7)return;
  const r=(turn>0?-1:1)*q.radius;
  const center=G.add(V[0],G.mul(G.add(a,b),r/den));
  return {dir,p:G.sub(center,G.mul(N,r))};
 }
 function mateCircle(e,wall,vertex){
  const matches=nearby.filter(r=>r.edge===e&&r.fins.includes(wall));
  if(matches.length!==1)return;
  const [m]=matches,E=A.model.edges.get(e),C=base(E?.curve);
  if(C?.type!=='circle')return;
  const F=m.fins.map(id=>A.faces.get(id)),W=F.find(x=>x.id===wall),V=F.find(x=>x.id!==wall);
  if(W.surface.type!=='plane'||V.surface.type!=='cylinder')return;
  const S=V.surface;
  if(G.norm(G.cross(C.n,S.a))>1e-9||G.norm(G.cross(C.n,W.surface.n))>1e-9||
     G.norm(G.cross(G.sub(S.p,C.c),C.n))>1e-9||Math.abs(S.r-C.r)>1e-9)return;
  const vp=A.model.vertices.get(vertex)?.p;
  if(!vp)return;
  const N=G.unit(G.sub(vp,C.c));
  const d=G.mul(G.cross(C.n,N),E.sameSense?1:-1);
  const norm=F.map(v=>G.mul(v.id===wall?v.surface.n:N,v.sameSense?1:-1));
  const turn=G.dot(G.cross(...norm),d);
  if(Math.abs(turn)<1e-7)return;
  const sign=(turn>0?-1:1)*(V.sameSense?1:-1),r=C.r+q.radius*sign;
  if(r<=0)return;
  return {center:C.c,r};
 }
 const predicted=[];
 const endPlanes=[];
 const rails=[n1,n2].map((n,j)=>{
  const points=[c0,c1].map(v=>G.sub(v,G.mul(n,q.radius*polarity)));
  const wf=A.faces.get(t.fins[j]);
  const index=wf.loops.flatMap(l=>l.coedges).filter(e=>e.edge===t.edge);
  function adjacent(v){
   if(index.length!==1)return [];
   const loop=wf.loops.find(l=>l.coedges.some(e=>e===index[0])).coedges;
   const ix=loop.indexOf(index[0]);
   const neighbours=[loop[(ix+loop.length-1)%loop.length],loop[(ix+1)%loop.length]];
   return [...new Set(neighbours.filter(e=>e.edge!==t.edge&&A.model.edges.get(e.edge)?.v?.includes(v)).map(e=>e.edge))];
  }
  return lines.flatMap(({id,c,vs})=>{
   const distance=G.norm(G.cross(G.sub(c.p,points[0]),t0)),parallel=G.norm(G.cross(c.d,t0));
   if(distance>1e-9||parallel>1e-9)return [];
   const forward=Math.max(G.dist(points[0],vs[0]),G.dist(points[1],vs[1]));
   const reverse=Math.max(G.dist(points[0],vs[1]),G.dist(points[1],vs[0]));
   const ordered=G.dot(G.sub(vs[1],vs[0]),t0)>=0?vs:[vs[1],vs[0]];
   const ends=points.map((point,k)=>{
    const E=adjacent(earlier.v[k]),probes=[],corners=[],curves=[],arcCorners=[];
    for(const e of E){
     const mate=mateRail(e,wf.id);
     if(!mate){
      const circ=mateCircle(e,wf.id,earlier.v[k]);
      if(!circ)continue;
      const v=G.sub(point,circ.center),dot=G.dot(v,t0),disc=dot*dot-G.dot(v,v)+circ.r*circ.r;
      if(disc<0)continue;
      const u=-dot+Math.sqrt(disc),w=-dot-Math.sqrt(disc);
      if(Math.abs(u-w)>1e-9&&Math.abs(Math.abs(u)-Math.abs(w))<=1e-9)continue;
      const advance=Math.abs(u)<=Math.abs(w)?u:w;
      arcCorners.push({edge:e,advance,error:G.dist(G.add(point,G.mul(t0,advance)),ordered[k])});
      continue;
     }
     const den=G.dot(G.cross(t0,mate.dir),n);
     if(Math.abs(den)<=1e-7)continue;
     const advance=G.dot(G.cross(G.sub(mate.p,point),mate.dir),n)/den;
     corners.push({edge:e,advance,error:G.dist(G.add(point,G.mul(t0,advance)),ordered[k])});
    }
    for(const e of E)for(const g of A.faces.values()){
     if(g.id===wf.id||g.body!==wf.body||!g.loops.some(l=>l.coedges.some(a=>a.edge===e)))continue;
     const S=g.surface;
     if(S.type==='cylinder'||S.type==='sphere'){
      const op=S.type==='cylinder'?G.sub(point,S.p):G.sub(point,S.c);
      const o=S.type==='cylinder'?G.sub(op,G.mul(S.a,G.dot(op,S.a))):op;
      const d=S.type==='cylinder'?G.sub(t0,G.mul(S.a,G.dot(t0,S.a))):t0;
      const aa=G.dot(d,d),bb=G.dot(o,d),cc=G.dot(o,o)-S.r*S.r;
      const delta0=bb*bb-aa*cc;
      if(aa<=1e-14||delta0<0)continue;
      const u=(-bb+Math.sqrt(delta0))/aa,v=(-bb-Math.sqrt(delta0))/aa;
      if(Math.abs(u-v)>1e-9&&Math.abs(Math.abs(u)-Math.abs(v))<=1e-9)continue;
      const advance=Math.abs(u)<=Math.abs(v)?u:v;
      curves.push({edge:e,face:g.id,family:S.type,selected:knownEdges.has(e),advance,
                   error:G.dist(G.add(point,G.mul(t0,advance)),ordered[k])});
      continue;
     }
     if(S.type!=='plane')continue;
     const rate=G.dot(S.n,t0);
     if(Math.abs(rate)<=1e-7)continue;
     const u=G.dot(S.n,G.sub(S.p,point))/rate;
     const P=G.add(point,G.mul(t0,u));
     probes.push({edge:e,face:g.id,selected:knownEdges.has(e),advance:u,error:G.dist(P,ordered[k])});
    }
    const useSet=[corners,arcCorners,probes].find(x=>x.length===1),use=useSet?.[0];
    if(!endPlanes[j])endPlanes[j]=[];
    if(useSet===probes)endPlanes[j][k]=A.faces.get(use.face)?.surface;
    if(!predicted[j])predicted[j]=[];
    predicted[j][k]=G.add(point,G.mul(t0,use?.advance??0));
    return {sourceError:G.dist(point,ordered[k]),sourceAxisShift:G.dot(G.sub(ordered[k],point),t0),probes,corners,curves,arcCorners};
   });
   return [{edge:id,distance,parallel,endError:Math.min(forward,reverse),ends}];
  });
 });
 const other=[...new Set(f.loops.flatMap(l=>l.coedges.map(x=>x.edge)))].map(id=>B.model.edges.get(id))
  .filter(e=>e?.v?.length===2&&e.v.every(x=>B.model.vertices.has(x)));
 const cuts=[];
 const arcs=[0,1].map(k=>{
  if(rails.some(r=>r.length!==1)||predicted.length!==2)return {reason:'rail-not-unique'};
  const P=predicted.map(x=>x[k]);
  const axial=P.map(x=>G.dot(G.sub(x,c0),t0));
  const plane=endPlanes.map(r=>r?.[k]);
  const valid=plane.length===2&&plane.every(Boolean)&&G.norm(G.cross(plane[0].n,plane[1].n))<=1e-9&&
    Math.abs(G.dot(G.sub(plane[1].p,plane[0].p),plane[0].n))<=1e-9&&Math.abs(G.dot(plane[0].n,t0))>1e-7;
  if(!valid&&Math.abs(axial[0]-axial[1])>1e-9)return {reason:'different-axial-endpoints',distance:Math.abs(axial[0]-axial[1])};
  const n=valid?plane[0].n:t0;
  const denom=G.dot(n,t0);
  const ellipse=G.norm(G.cross(n,t0))>1e-9;
  const h=valid?G.dot(G.sub(plane[0].p,c0),n)/denom:(axial[0]+axial[1])/2;
  const center=G.add(c0,G.mul(t0,h));
  cuts[k]={normal:n,height:h};
  const R=P.map(x=>{
   const w=G.sub(x,center);
   return G.unit(G.sub(w,G.mul(t0,G.dot(w,t0))));
  });
  const sweep=Math.atan2(G.norm(G.cross(...R)),G.dot(...R));
  if(sweep<=1e-9||sweep>=Math.PI-1e-9)return {reason:'degenerate-sweep'};
  const project=(w)=>{
   const d=G.mul(w,q.radius);
   return G.add(center,G.sub(d,G.mul(t0,G.dot(n,d)/denom)));
  };
  const midRad=G.unit(G.add(...R)),expected=project(midRad),majorControl=project(G.mul(midRad,-1));
  const witness=[0,.25,.5,.75,1].map(t=>project(G.unit(G.add(G.mul(R[0],Math.sin((1-t)*sweep)),G.mul(R[1],Math.sin(t*sweep))))));
  const hits=[];
  const close=[];
  for(const e of other){
   const v=e.v.map(i=>B.model.vertices.get(i).p);
   const endpoints=Math.min(...[v,[v[1],v[0]]].map(x=>Math.max(G.dist(P[0],x[0]),G.dist(P[1],x[1]))));
   if(endpoints>1e-9)continue;
   const C=base(e.curve);
   close.push(C?.type);
   if(C?.type!==(ellipse?'ellipse':'circle'))continue;
   const I=interval(e,B.model.vertices);
   const mid=G.curvePoint(I.c,(I.t0+I.t1)/2);
   if(ellipse){
    const trial=witness.map(v=>G.curveProject(C,v));
    const radii=[C.r1,C.r2].sort((a,b)=>a-b);
    const ant=G.curveProject(C,majorControl);
    const native=Math.max(...trial.map(x=>x.d));
    const inside=(t)=>{const q=((t-I.t0)%G.TAU+G.TAU)%G.TAU;return q<=I.t1-I.t0+1e-6||G.TAU-q<=1e-6};
    hits.push({edge:e.id,endpoints,center:G.dist(center,C.c),axis:G.norm(G.cross(n,C.n)),
               radius:Math.max(Math.abs(q.radius-radii[0]),Math.abs(q.radius/Math.abs(denom)-radii[1])),
               projectedSamples:native,allInside:trial.every(x=>inside(x.t)),oppositeInside:inside(ant.t)});
    continue;
   }
   hits.push({edge:e.id,endpoints,center:G.dist(center,C.c),axis:G.norm(G.cross(t0,C.n)),
              radius:Math.abs(q.radius-C.r),sweep:Math.abs(sweep-(I.t1-I.t0)),
              midpoint:G.dist(expected,mid),oppositeMidpoint:G.dist(majorControl,mid)});
  }
  return {sweep,family:ellipse?'ellipse':'circle',typesAtPredictedEnds:close,arcs:hits};
 });
 // Keep the selected circle's interval separate from the earlier FIN sweep.
 const nativeEnds=exportNativeEnds?arcs.map(a=>{
  if(a.arcs?.length!==1)return null;
  const e=B.model.edges.get(a.arcs[0].edge),I=interval(e,B.model.vertices);
  if(I?.c?.type!=='circle')return null;
  return {c:{n:I.c.n},start:I.t0,end:I.t1};
 }):null;
 const fixtureChart=exportCharts?{displayId:f.displayId,chart:{axis:t0,origin:c0,u:G.mul(n1,-polarity),
  v:G.mul(n2,-polarity),radius:q.radius,cuts,...(exportNativeFrame?{native:{axis:S.a,x:S.x,origin:S.p,radius:S.r,...(exportNativeEnds?{ends:nativeEnds}:{})}}:{}),basis:{turn:turn>0?1:-1,
  finSenses:t.fins.map(id=>A.faces.get(id).sameSense)}}}:{};
 return {face:f.id,...fixtureChart,loopSizes:f.loops.map(l=>l.coedges.length),turn,cos,rails,arcs,radiusError:Math.abs(S.r-q.radius),
         axisError:distance(q.radius,polarity),parallel:G.norm(G.cross(S.a,t0)),
         opposite:distance(q.radius,-polarity),larger:distance(q.radius+1e-6,polarity),
         smaller:distance(q.radius-1e-6,polarity)};
}

const out=[];
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(b).digest('hex'),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const maps0=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),SS=P.streams(b,codec);
 for(const stream of new Set(Q.map(q=>q.stream))){
  const a=Q.filter(q=>q.stream===stream),name=maps0.streams.find(s=>s.id===stream).name;
  const raw=SS[name.replace(/-ResolvedFeatures$/,'-Partition')]??SS[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  const sections=P.sections(raw,0,codec).out;
  const wanted=new Set(a.flatMap(q=>q.tests.flatMap(t=>[t.archive[0]+':'+t.archive[1],t.archive[0]+':'+t.archive[2]])));
  const frames=new Map();
  function read(m,k){
   if(!wanted.has(k))return;
   try{
    const model=build(m);
    frames.set(k,{model,meta:named(m),faces:new Map(model.faces.map(f=>[f.id,f]))});
   }catch(e){frames.set(k,null);}
  }
  for(const [i,v]of sections.entries()){
   if(v.kind!=='partition'||!v.body)continue;
   const bytes=Buffer.from(v.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   read(parsed,i+':null');
   if(sections[i+1]?.kind!=='deltas')continue;
   const r=delta(Buffer.from(sections[i+1].body),{bytes,parsed},XT,(g,V)=>{
    const k=i+':'+g.id;
    if(wanted.has(k))read({...parsed,nodes:[...V.values()]},k);
   });
   if(r.error||Object.keys(r.mismatch??{}).length)
    for(const k of frames.keys())if(k.startsWith(i+':'))frames.delete(k);
  }
  for(const q of a){
   const {tests,...meta}=q;
   const checked=tests.map(t=>{
    const [i,after,before]=t.archive,A=frames.get(i+':'+before),B=frames.get(i+':'+after);
    return {i:t.i,edge:t.edge,expected:t.expected,result:A&&B?predict(t,q,A,B):{reason:'no-replay'}};
   });
   out.push({file:h,...meta,checked});
  }
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify(out,null,1));
