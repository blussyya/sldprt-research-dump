'use strict';

// Compare shared rectangle samples with finite chart lines, native arcs and cached rays.
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,reader,intervals]=process.argv.slice(2).map(x=>path.resolve(x));
const D=require(reader+'/src/display'),P=require(reader+'/src/parasolid/partition');
const XT=require(reader+'/src/parasolid/xt'),{build}=require(reader+'/src/brep/native');
const {edgePath}=require(reader+'/src/brep/volume');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {add,sub,mul,dot,cross,norm,dist,curvePoint,curveProject,surfaceDistance}=require(reader+'/src/geom/eval');
const wanted=new Map(), counts={}, rows=[];
const source=JSON.parse(fs.readFileSync(intervals,'utf8'));
for(const q of source.cases){
  if(!wanted.has(q.part))wanted.set(q.part,[]);
  wanted.get(q.part).push(q);
}
const tally=(k,n=1)=>{counts[k]=(counts[k]??0)+n};
const lo=pts=>[0,1,2].map(k=>Math.min(...pts.map(p=>p[k])));
const hi=pts=>[0,1,2].map(k=>Math.max(...pts.map(p=>p[k])));
const unit=p=>mul(p,1/norm(p));
const key=ids=>ids.slice().sort((a,b)=>a-b).join(':');
const base=e=>e?.type==='trimmed'?base(e.basis):e;
function rectangle(f,M){
  if(f?.surface?.type!=='plane'||f.loops.length!==1||f.loops[0].coedges.length!==4)return null;
  const E=f.loops[0].coedges.map(q=>({e:M.edges.get(q.edge),sense:q.sense}));
  if(E.some(q=>base(q.e?.curve)?.type!=='line'||q.e.v?.length!==2))return null;
  const A=E.map(({e,sense})=>sense?e.v.slice():e.v.slice().reverse());
  if(A.some((p,j)=>p[1]!==A[(j+1)%4][0]))return null;
  const v=A.map(p=>M.vertices.get(p[0])?.p);
  if(v.some(p=>!p)||new Set(A.map(p=>p[0])).size!==4)return null;
  const u=sub(v[1],v[0]),w=sub(v[3],v[0]),L=norm(u),W=norm(w);
  if(Math.min(L,W)<1e-5||Math.abs(dot(u,w))/(L*W)>1e-10||
    dist(add(add(v[0],u),w),v[2])>1e-10)return null;
  return {v,edge:E.map(q=>q.e.id),l:lo(v),h:hi(v),u:unit(u),w:unit(w),n:unit(cross(u,w)),L,W};
}
function snapshot(F){
  const v=[];
  for(let i=0;i<F.vertices.length;i+=3)v.push(Array.from(F.vertices.slice(i,i+3)));
  if(v.length<4||v.length>10000||F.triangleIndices.length<6||!v.every(p=>p.every(Number.isFinite)))return null;
  const use=[...new Set(F.triangleIndices)];
  if(use.some(i=>!v[i]))return null;
  const used=use.map(i=>v[i]);
  return {v,used,l:lo(used),h:hi(used),t:F.triangleIndices};
}
function classify(R,S){
  const e=Math.max(2e-9,2e-7*Math.max(...R.v.flat().map(Math.abs)),1e-7*Math.max(R.L,R.W));
  if(S.l.some((q,i)=>Math.abs(q-R.l[i])>e||Math.abs(S.h[i]-R.h[i])>e))return null;
  if(R.v.some(q=>!S.used.some(p=>dist(p,q)<=e)))return null;
  let area=0,n=0,interior=0,between=0;
  const extra=[];
  for(const p of S.used){
    const d=sub(p,R.v[0]),u=dot(d,R.u),w=dot(d,R.w);
    if(Math.abs(dot(d,R.n))>e||u< -e||u>R.L+e||w< -e||w>R.W+e)return null;
    const atU=Math.min(Math.abs(u),Math.abs(u-R.L))<=e;
    const atW=Math.min(Math.abs(w),Math.abs(w-R.W))<=e;
    if(!atU&&!atW)interior++;
    else if(atU!==atW){
      between++;
      const j=atU?(Math.abs(u)<Math.abs(u-R.L)?3:1):(Math.abs(w)<Math.abs(w-R.W)?0:2);
      extra.push({p,side:j,e});
    }
  }
  const edges=new Map(), tris=new Set();
  for(let j=0;j<S.t.length;j+=3){
    const ids=Array.from(S.t.slice(j,j+3));
    const [p,q,r]=ids.map(i=>S.v[i]);
    const a=norm(cross(sub(q,p),sub(r,p)))/2;
    if(a<=1e-18)continue;
    const word=key(ids);
    if(tris.has(word))return null;
    tris.add(word);
    for(let k=0;k<3;k++){
      const pair=key([ids[k],ids[(k+1)%3]]);
      edges.set(pair,(edges.get(pair)??0)+1);
    }
    area+=a;n++;
  }
  if(n<2||Math.abs(area-R.L*R.W)>Math.max(1e-12,R.L*R.W*2e-6)||
     [...edges.values()].some(c=>c>2))return null;
  for(const [edge,N]of edges){
    if(N!==1)continue;
    const [p,q]=edge.split(':').map(i=>sub(S.v[Number(i)],R.v[0]));
    const ends=[[dot(p,R.u),dot(q,R.u),R.L],[dot(p,R.w),dot(q,R.w),R.W]];
    if(!ends.some(([a,b,d])=>Math.abs(a)<=e&&Math.abs(b)<=e||
                                 Math.abs(a-d)<=e&&Math.abs(b-d)<=e))return null;
  }
  return {triangles:n,interior,between,extra};
}
const near=(p,q,e)=>dist(p,q)<=e;
const exact=(p,q)=>p.every((x,k)=>Object.is(x,q[k]));
const supported=new Set(['plane','cylinder','sphere','cone','torus']);
function onSurface(s,p,eps){
  const d=surfaceDistance(s,p)?.d;
  return Number.isFinite(d)&&Math.abs(d)<=eps;
}
function inArc(T,t,tol){
  const lo=Math.min(T.t0,T.t1),hi=Math.max(T.t0,T.t1);
  if(T.c.type!=='line'){
    while(t<lo-tol)t+=2*Math.PI;
    while(t>hi+tol&&t-2*Math.PI>=lo-tol)t-=2*Math.PI;
  }
  return t>=lo-tol&&t<=hi+tol;
}
function shared(R,extra,visual,owned,face,cache,M,old,boreSamples){
  const {p,side,e}=extra;
  const edge=R.edge[side];
  const a=R.v[side],b=R.v[(side+1)%4];
  const d=unit(sub(b,a));
  const adj=owned.filter(q=>q.id!==face.id&&supported.has(q.surface?.type)&&
        q.loops.some(l=>l.coedges.some(q=>q.edge===edge)));
  const chart=[];
  let chartShifted=0;
  const cacheRays=[];
  const bounds=[];
  const boundaryDonors=[];
  const nativeRimSectors=[];
  let shiftedBounds=0;
  let shiftedCacheRay=0;
  for(const f of adj){
    if(f.surface.type!=='plane')continue;
    const N=f.surface.n, x=f.surface.x, y=cross(N,x);
    const refs=f.loops.flatMap(l=>l.coedges.flatMap(({edge})=>{
      const node=M.edges.get(edge);
      if(!node)return [];
      const ref=node.v?.map(i=>[i,M.vertices.get(i)?.p,'vertex']).filter(x=>x[1])??[];
      const c=base(node.curve);
      if(c?.type==='circle'||c?.type==='ellipse'){
        const kind=c.type;
        ref.push([edge,c.c,kind+'Centre']);
        const T=edgePath(node,M.vertices);
        for(let k=0;k<8;k++){
          const t=k*Math.PI/4;
          if(inArc(T,t,1e-8))ref.push([edge,curvePoint(c,t),kind+(k%2?'Diagonal':'Cardinal')+k]);
        }
      }
      return ref;
    }));
    const axes=[['x',x],['y',y]];
    for(const [j,r]of [[0,[1,0,0]],[1,[0,1,0]],[2,[0,0,1]]]){
      const u=sub(r,mul(N,dot(r,N)));
      if(norm(u)>1e-8)axes.push(['world'+j,unit(u)]);
    }
    for (const [i,origin,kind]of refs){
      if(near(origin,a,e)||near(origin,b,e))continue;
      const pn=dot(sub(origin,a),N);
      if(Math.abs(pn)>e)continue;
      for(const [tag,U]of axes){
        const den=dot(cross(d,U),N);
        if(Math.abs(den)<1e-8)continue;
        const t=dot(cross(sub(origin,a),U),N)/den;
        if(t<=e||t>=dist(a,b)-e)continue;
        const predicted=add(a,mul(d,t));
        const err=dist(predicted,p);
        chartShifted+=Number(dist(predicted,add(p,mul(d,1e-6)))<=e);
        if(err<=e)chart.push([f.id,i,kind,tag,err,exact(predicted.map(Math.fround),p)]);
      }
    }
  }
  const result=[];
  const length=dist(a,b), at=dot(sub(p,a),d);
  const mid=add(a,mul(sub(b,a),0.5)).map(Math.fround);
  const closeMid=near(mid,p,e), exactMid=exact(mid,p);
  const interiorVertex=Array.from(M.vertices).filter(([,v])=>near(v.p,p,e)).map(([i])=>i);
  const history=[];
  let historicalShift=0;
  for(const [state,pts]of old){
    const hit=pts.filter(([,v])=>near(v,p,e)).map(([i])=>i);
    if(hit.length)history.push([state,hit]);
    historicalShift+=pts.some(([,v])=>near(v,add(p,mul(d,1e-6)),e));
  }
  const candidateOrigins=adj.flatMap(f=>f.loops.flatMap(l=>l.coedges.flatMap(
    q=>M.edges.get(q.edge)?.v??[])));
  const proposals=[];
  const seen=new Set(candidateOrigins);
  for(const id of seen){
    const v=M.vertices.get(id)?.p;
    if(!v||near(v,a,e)||near(v,b,e))continue;
    const t=dot(sub(v,a),d);
    if(t>e&&t<length-e)proposals.push([id,t]);
  }
  proposals.sort((p,q)=>p[1]-q[1]);
  const unique=proposals.filter((q,i)=>i===0||q[1]-proposals[i-1][1]>e);
  const predicted=unique.length===1?add(a,mul(d,unique[0][1])).map(Math.fround):null;
  const hitProposals=proposals.filter(q=>Math.abs(q[1]-at)<=e).map(q=>q[0]);
  const shiftProposals=proposals.filter(q=>Math.abs(q[1]-at-1e-6)<=e).length;
  const fractions=[];
  for(let n=2;n<=16;n++)for(let m=1;m<n;m++){
    if(Math.abs(m*length/n-at)<=e)fractions.push([m,n]);
  }
  const allExact=[];
  let shifted=0;
  for(const [j,F]of visual){
    if(j===cache)continue;
    if(!F.used.some(x=>near(x,a,e))||!F.used.some(x=>near(x,b,e)))continue;
    if(F.used.some(q=>exact(q,p)))allExact.push(j);
    if(!F.used.some(q=>near(q,p,e)))continue;
    const meaningful=F.used.some(q=>norm(cross(sub(q,a),d))>20*e);
    if(!meaningful || F.used.every(q=>Math.abs(dot(sub(q,a),R.n))<=e))continue;
    for(const q of adj){
      if(!F.used.every(x=>onSurface(q.surface,x,e)))continue;
      const bit=F.used.some(x=>exact(p,x));
      const displaced=add(p,mul(d,1e-6));
      shifted+=Number(F.used.some(x=>near(displaced,x,e)));
      const residual=F.used.reduce((min,x)=>Math.min(min,dist(x,p)),Infinity);
      result.push([q.id,j,q.surface.type,bit,residual]);
      if(q.surface.type!=='plane')continue;
      const N=q.surface.n,x=q.surface.x,y=cross(N,x);
      const trimmed=q.loops.flatMap(l=>l.coedges.map(({edge})=>{
        const E=M.edges.get(edge);
        if(!E||!['line','circle','ellipse'].includes(base(E.curve)?.type))return null;
        try{return [edge,edgePath(E,M.vertices)];}catch{return null;}
      }));
      const positionsOnEdge=(f,axis)=>{
        if(!['line','circle','ellipse'].includes(f.c.type))return [];
        if(!Number.isFinite(f.t0)||!Number.isFinite(f.t1))return [];
        const lo=Math.min(f.t0,f.t1),hi=Math.max(f.t0,f.t1);
        const point=t=>dot(sub(curvePoint(f.c,t),q.surface.p),axis);
        const positions=[point(lo),point(hi)];
        if(f.c.type==='line')return positions;
        const x=unit(f.c.x),y=unit(cross(f.c.n,x));
        const b=f.c.type==='circle'?1:f.c.r2, a=f.c.type==='circle'?1:f.c.r1;
        const t=Math.atan2(b*dot(y,axis),a*dot(x,axis));
        for(let k=-4;k<=8;k++){
          const u=t+k*Math.PI;
          if(u>lo&&u<hi)positions.push(point(u));
        }
        return positions;
      };
      if(trimmed.every(Boolean))for(const [tag,U]of [['x',x],['y',y]]){
        if(Math.abs(dot(U,d))>1e-8)continue;
        const axis=tag==='x'?y:x;
        const ab=trimmed.flatMap(([,f])=>positionsOnEdge(f,axis));
        if(!ab.length||!ab.every(Number.isFinite))continue;
        const lower=Math.min(...ab),upper=Math.max(...ab),span=upper-lower;
        if(span<=e)continue;
        const value=dot(sub(p,q.surface.p),axis);
        const fraction=(value-lower)/span;
        const fractions=[];
        for(let n=2;n<=256;n++){
          const j=Math.round(fraction*n);
          if(j<=0||j>=n)continue;
          if(Math.abs(lower+j*span/n-value)<=e)fractions.push([j,n]);
          if(Math.abs(lower+j*span/n-dot(sub(add(p,mul(d,1e-6)),q.surface.p),axis))<=e)shiftedBounds++;
        }
        const refTypes=[...new Set(trimmed.map(([,t])=>t.c.type))];
        bounds.push({tag,firstFraction:fractions[0]??null,loops:q.loops.length,refTypes});
      }
      for(const [index,point]of F.used.entries()){
        if(norm(cross(sub(point,a),d))<20*e)continue;
        for(const [tag,U]of [['x',x],['y',y]]){
          const den=dot(cross(d,U),N);
          if(Math.abs(den)<1e-8)continue;
          const t=dot(cross(sub(point,a),U),N)/den;
          if(t<=e||t>=dist(a,b)-e)continue;
          const predicted=add(a,mul(d,t));
          const error=dist(predicted,p);
          shiftedCacheRay+=Number(dist(predicted,add(p,mul(d,1e-6)))<=e);
          if(error>e)continue;
          cacheRays.push([q.id,j,index,tag,error,exact(predicted.map(Math.fround),p)]);
          for(const r of trimmed){
            if(!r)continue;
            const [edge,T]=r;
            const {c,t0,t1}=T;
            if(!Number.isFinite(t0)||!Number.isFinite(t1))continue;
            const proj=curveProject(c,point);
            if(proj.d>e||!inArc(T,proj.t,1e-6))continue;
            const t=proj.t;
            boundaryDonors.push([q.id,j,index,tag,edge,c.type,proj.d]);
            if(c.type!=='circle')continue;
            const ns=[...new Set(boreSamples.filter(x=>Math.abs(x[0]-c.r)<=1e-9).map(x=>x[1]))];
            for(const n of ns){
              const k=Math.round(t*n/(2*Math.PI)), at=k*2*Math.PI/n;
              const donor=curvePoint(c,at);
              if(dist(donor,point)>e||!inArc(T,at,1e-6))continue;
              const u=dot(cross(sub(donor,a),U),N)/den;
              const source=add(a,mul(d,u)), res=dist(source,p);
              if(res<=e)nativeRimSectors.push([edge,index,tag,n,k,res,exact(source.map(Math.fround),p)]);
            }
          }
        }
      }
    }
  }
  return {edge,possibleNeighbourIds:adj.map(q=>q.id),hits:result,otherExactCaches:allExact,shifted,
    source:{chart,chartShifted,bounds,shiftedBounds,cacheRays,boundaryDonors,nativeRimSectors,shiftedCacheRay,historicalStates:old.length,history,historicalShift,interiorVertex,closeMid,exactMid,projections:unique.length,hitProposals,shiftProposals,
            uniquelyPredicted:predicted?near(predicted,p,e):false,predictedBits:predicted?exact(predicted,p):false,
            firstFraction:fractions[0]??null}};
}
function historicalVertices(payload){
  const prior=[];
  const blocks=P.sections(payload,0).out;
  for(const [i,head]of blocks.entries()){
    if(head.kind!=='partition'||blocks[i+1]?.kind!=='deltas')continue;
    const bytes=Buffer.from(head.body),parsed=XT.parse(bytes,true);
    if(parsed.error)continue;
    const local=[];
    const check=delta(Buffer.from(blocks[i+1].body),{bytes,parsed},XT,(g,active)=>{
      const pts=[];
      for(const n of active.values()){
        if(n.type!==18)continue;
        const point=active.get(n.values.point);
        if(point?.type===29&&point.values.pvec?.length===3)pts.push([n.values.node_id,point.values.pvec]);
      }
      if(pts.length)local.push([[i,g.id],pts]);
    });
    if(!check.error&&!Object.keys(check.mismatch??{}).length)prior.push(...local);
    else tally('uncheckedReplayGroups');
  }
  tally('historicalStatesWithVertices',prior.length);
  return prior;
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!file.toLowerCase().endsWith('.sldprt'))continue;
  const raw=fs.readFileSync(path.join(root,file));
  const h=createHash('sha256').update(raw).digest('hex').slice(0,8);
  const batch=wanted.get(h);
  if(!batch)continue;
  wanted.delete(h);
  const S=P.streams(raw), data=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
  const visual=data.faces.map((f,i)=>[i,snapshot(f)]).filter(x=>x[1]);
  const parts=new Map(),earlier=new Map();
  for(const q of batch){
    const name=q.partition;
    if(!parts.has(name)){
      const payload=S[name]??S[name.split('/').at(-1)]??null;
      const block=payload?P.sections(payload,0).out.find(x=>x.kind==='partition'):null;
      const norm=block?XT.parse(Buffer.from(block.body),true):null;
      let M=null;
      if(norm&&!norm.error)try{M=build(norm)}catch{}
      parts.set(name,M);
    }
    const M=parts.get(name),owned=M?.faces.filter(f=>f.body===q.body)??[];
    const block={part:h,partition:name,body:q.body,writer:q.writer,rectangles:0,unmatched:0,ambiguous:0,matches:[]};
    for(const face of owned){
      const r=rectangle(face,M);
      if(!r)continue;
      block.rectangles++;
      const matches=[];
      for(const [j,F]of visual){
        const x=classify(r,F);
        if(x)matches.push({cache:j,...x});
      }
      if(matches.length!==1){block[matches.length?'ambiguous':'unmatched']++;continue;}
      const {cache,extra,...data}=matches[0];
      if(extra.length&&!earlier.has(name)){
        const payload=S[name]??S[name.split('/').at(-1)];
        earlier.set(name,historicalVertices(payload));
      }
      block.matches.push({face:face.id,cache,...data,
        extra:extra.map(x=>shared(r,x,visual,owned,face,cache,M,earlier.get(name),q.shape))});
    }
    tally('groups');tally('readableBodies',+Boolean(owned.length));tally('nativeRectangles',block.rectangles);
    tally('exactRectangleFootprints',block.matches.length);
    tally('moreThanTwoTriangles',block.matches.filter(x=>x.triangles>2).length);
    tally('interiorSamples',block.matches.filter(x=>x.interior).length);
    const t=block.matches.flatMap(r=>r.extra);
    tally('extraBoundarySamples',t.length);
    tally('uniqueOtherNativeSupport',t.filter(q=>q.hits.length===1).length);
    tally('uniqueOtherNativeBits',t.filter(q=>q.hits.length===1&&q.hits[0][3]).length);
    tally('otherExactCaches',t.filter(q=>q.otherExactCaches.length).length);
    tally('shiftedPositionsMatched',t.filter(q=>q.shifted).length);
    for(const k of ['historicalStates','closeMid','exactMid','uniquelyPredicted','predictedBits','firstFraction'])
      tally(k,t.filter(q=>q.source[k]).length);
    for(const k of ['chart','chartShifted','cacheRays','boundaryDonors','nativeRimSectors','shiftedCacheRay','history','historicalShift','interiorVertex','hitProposals','shiftProposals'])
      tally(k,t.filter(q=>q.source[k].length??q.source[k]).length);
    rows.push(block);
  }
}
if(wanted.size)throw Error('fixture missing');
rows.sort((a,b)=>a.part.localeCompare(b.part)||a.partition.localeCompare(b.partition)||a.body-b.body||a.writer-b.writer);
console.log(JSON.stringify({counts,rows},null,1));
