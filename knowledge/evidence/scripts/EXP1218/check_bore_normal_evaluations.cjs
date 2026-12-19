'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,holdout]=process.argv.slice(2).map(x=>p.resolve(x));
const D=require(reader+'/src/display'),G=require(reader+'/src/geom/eval'),P=require(reader+'/src/parasolid/partition');
const XT=require(reader+'/src/parasolid/xt'),H=require(reader+'/src/container/history');
const U=require(reader+'/src/container/modern'),{build}=require(reader+'/src/brep/native');
const {interval}=require(reader+'/src/brep/compare');
const HOLD=new Map();
for(const row of JSON.parse(fs.readFileSync(holdout)).rows){
 if(!row.pass || ![5000,7000,9000].includes(row.writer))continue;
 if(!HOLD.has(row.h))HOLD.set(row.h,new Map());
 HOLD.get(row.h).set(row.displayIndex,row);
}
const tau=2*Math.PI, E=1e-9, H0=1e-12, ANG=4e-5, counts={}, rows=[],seen=new Set();
const wrap=(x,n)=>((x%n)+n)%n;
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}

const base=c=>c?.type==='trimmed'?base(c.basis):c;
function fullRing(lp,M){
  const parts=[];
  const rings=lp.coedges.map(q=>{const e=M.edges.get(q.edge);return base(e?.curve)?.type==='circle'?interval(e,M.vertices):null;});
  if(!rings.length||rings.some(q=>q?.c?.type!=='circle'))return null;
  const C=rings[0].c, x=C.x,y=G.cross(C.n,x);
  for(const R of rings){
    const c=R.c,w=R.t1-R.t0;
    if(G.dist(c.c,C.c)>E||Math.abs(c.r-C.r)>E||G.norm(G.cross(c.n,C.n))>H0||w<=H0||w>tau+E)return null;
    const u=G.dot(c.n,C.n)>0?R.t0:R.t1,d=G.sub(G.curvePoint(c,u),C.c);
    const a=wrap(Math.atan2(G.dot(d,y),G.dot(d,x)),tau);
    if(w>=tau-E)parts.push([0,tau]);
    else if(a+w<=tau)parts.push([a,a+w]);
    else parts.push([a,tau],[0,a+w-tau]);
  }
  let end=0;
  for(const [a,b]of parts.sort((x,y)=>x[0]-y[0])){
    if(Math.abs(a-end)>E)return null;
    end=b;
  }
  return Math.abs(end-tau)<=E?C:null;
}
function source(face,M){
  const s=face.surface;
  if(face.sameSense||s?.type!=='cylinder'||face.loops.length!==2)return null;
  const rings=face.loops.map(q=>fullRing(q,M));
  if(rings.some(q=>!q||Math.abs(q.r-s.r)>E||G.norm(G.cross(q.n,s.a))>H0||
                 G.norm(G.cross(G.sub(q.c,s.p),s.a))>E))return null;
  rings.sort((a,b)=>G.dot(G.sub(a.c,s.p),s.a)-G.dot(G.sub(b.c,s.p),s.a));
  const levels=rings.map(q=>G.dot(G.sub(q.c,s.p),s.a));
  if(levels[1]-levels[0]<E)return null;
  return {face:face.id,p:s.p,a:s.a,x:s.x,y:G.cross(s.a,s.x),r:s.r,levels,rings};
}
function nativeParts(raw,S){
  const names=Object.keys(S);
  const keys=names.filter(k=>/(?:^|\/)(?:Config-\d+-)?Partition$/.test(k)).sort();
  const shapes=[];
  for(const name of keys){
    const block=P.sections(S[name],0).out.find(v=>v.kind==='partition');
    if(!block)continue;
    const m=XT.parse(Buffer.from(block.body),true);
    if(m.error)continue;
    let M;
    try{M=build(m);}catch{continue;}
    for(const f of M.faces){
      const q=source(f,M);
      if(q)shapes.push(q);
    }
  }
  return shapes;
}
function railMesh(q,F){
  if(F.stripLengths.length!==1||F.vertices.length<18)return null;
  const n=(F.vertices.length/3-2)/2;
  if(!Number.isInteger(n)||n<3||F.triangleIndices.length!==6*n)return null;
  const points=[];
  const components=[new Set(),new Set()];
  let phase=0;
  for(let j=0;j<F.vertices.length;j+=3){
    const p=Array.from(F.vertices.slice(j,j+3)),d=G.sub(p,q.p),t=G.dot(d,q.a);
    const eps=Math.max(2e-9,2e-7*Math.max(...p.map(Math.abs)),q.r*3e-5);
    const r=Math.hypot(G.dot(d,q.x),G.dot(d,q.y));
    const [a,b]=q.levels.map(x=>Math.abs(t-x));
    if(Math.min(a,b)>eps||Math.abs(r-q.r)>eps||Math.abs(a-b)<eps)return null;
    const angle=Math.atan2(G.dot(d,q.y),G.dot(d,q.x));
    const step=Math.round(angle*n/tau),rail=a<b?0:1;
    const residual=Math.abs(angle-step*tau/n);
    phase=Math.max(phase,residual);
    const k=wrap(step,n);
    components[rail].add(k);
    points.push([rail,k]);
  }
  if(phase>ANG||components.some(r=>r.size!==n))return null;
  for(let j=2;j<points.length;j++){
    if(points[j][0]!==points[j-2][0]||points[j][0]===points[j-1][0]||
       wrap(points[j][1]-points[j-2][1],n)!==1)return null;
  }
  return {n,first:points[0],second:points[1],phase};
}

function phase(k,t,n,older,rail,mode){
  const step=tau/n,low=older&&rail===0,seed=low?n-1:0, raw=t-(low?1:0);
  if(mode==='strictSectorSeam'||mode==='strictOlderLowOnly'||mode==='strictUpperOnly'){
    if(mode==='strictOlderLowOnly'&&!low||mode==='strictUpperOnly'&&rail===0)return tau*k/n;
    const q=t+seed;
    return tau*(q>n?q-n:q)/n;
  }
  if(mode==='strictRadianSeam'){
    const a=tau*(t+seed)/n;
    return a>tau?a-tau:a;
  }
  if(mode==='strictSectorSeamStep'){
    const q=t+seed;
    return step*(q>n?q-n:q);
  }

  if(mode==='step')return step*k;
  if(mode==='signed')return tau*(k>n/2?k-n:k)/n;
  if(mode==='unwrapped')return tau*raw/n;
  if(mode==='unwrappedStep')return step*raw;
  if(mode==='positiveUnwrapped')return tau*(t+seed)/n;
  if(mode==='positiveUnwrappedStep')return step*(t+seed);
  if(mode.startsWith('accumulated')){
    let a=mode==='accumulatedSigned'&&low?-step:seed*step;
    for(let i=0;i<t;i++){
      a+=step;
      if(mode==='accumulatedReduced'&&a>=tau)a-=tau;
    }
    return a;
  }
  return tau*k/n;
}

function stripScore(q,f,n,writer){
  const old=writer<8000,variants={};
  for(const mode of ['direct','step','signed','analyticCardinal','unwrapped','unwrappedStep','positiveUnwrapped','positiveUnwrappedStep','accumulatedSigned','accumulatedPositive','accumulatedReduced','angleRoundTrip','rimF32Backproject','strictSectorSeam','strictOlderLowOnly','strictUpperOnly','strictRadianSeam','strictSectorSeamStep','rimBasisSigned','rimBasisWrapped','rimBasisRaw','rimBasisRoundedStations','rimBasisProjection','unwrappedCopiedEnd','strictSeamCopiedEnd','binary64RimDifference','binary64AxisDifference','binary64AxisProjection','binary64UnitAxisProjection','binary64ChartBackproject','binary64NativeCentreDifference']){
    for(const normalForm of mode==='direct'?['inward','inwardPositiveZero','unitInwardPositiveZero','outward']:['inwardPositiveZero']){
      const tag=mode+'/'+normalForm;
      let exact=0,zeroSignOnly=0,nonexact=0,maxError=0;
      for(let t=0;t<=n;t++)for(const rail of [0,1]){
        const j=t*2+rail,k=wrap(t-(old&&rail===0?1:0),n);
        let a=phase(k,t,n,old,rail,mode);
        if(mode==='unwrappedCopiedEnd'||mode==='strictSeamCopiedEnd'){
          const tt=t===n?0:t,kk=wrap(tt-(old&&rail===0?1:0),n);
          a=phase(kk,tt,n,old,rail,mode==='unwrappedCopiedEnd'?'unwrapped':'strictSectorSeam');
        }
        if(mode==='angleRoundTrip')a=Math.atan2(Math.sin(a),Math.cos(a));
        const [c,s]=mode==='analyticCardinal'&&4*k%n===0?[[1,0],[0,1],[-1,0],[0,-1]][4*k/n]:[Math.cos(a),Math.sin(a)];
        let u=G.add(G.mul(q.x,c),G.mul(q.y,s));
        if(mode.startsWith('rimBasis')){
          const R=q.rings[rail],X=R.x,Y=G.cross(R.n,X);
          const sign=G.dot(R.n,q.a)>0?1:-1;
          const phase0=Math.atan2(G.dot(X,q.y),G.dot(X,q.x));
          let d=sign*(a-phase0);
          if(mode==='rimBasisWrapped'||mode==='rimBasisSigned'){
            d=wrap(d,tau);
            if(mode==='rimBasisSigned'&&d>Math.PI)d-=tau;
          }
          if(mode==='rimBasisProjection')d=Math.atan2(G.dot(u,Y),G.dot(u,X));
          if(mode==='rimBasisRoundedStations'){
            const phaseIndex=Math.round(phase0*n/tau);
            if(Math.abs(phase0-phaseIndex*tau/n)<=1e-12)d=wrap((k-phaseIndex)*sign,n)*tau/n;
          }
          u=G.add(G.mul(X,Math.cos(d)),G.mul(Y,Math.sin(d)));
        }
        if(mode.startsWith('binary64')){
          const R=q.rings[rail],centre=mode==='binary64NativeCentreDifference'?G.add(q.p,G.mul(q.a,q.levels[rail])):R.c;
          const point=G.add(centre,G.add(G.mul(q.x,R.r*c),G.mul(q.y,R.r*s)));
          const Q=mode==='binary64UnitAxisProjection'?G.unit(q.a):q.a;
          const v=G.sub(point,q.p);
          if(mode==='binary64RimDifference'||mode==='binary64NativeCentreDifference')u=G.unit(G.sub(point,centre));
          else if(mode==='binary64AxisDifference')u=G.unit(G.sub(point,G.add(q.p,G.mul(Q,G.dot(v,Q)))));
          else if(mode==='binary64ChartBackproject')u=G.unit(G.add(G.mul(q.x,G.dot(v,q.x)),G.mul(q.y,G.dot(v,q.y))));
          else u=G.unit(G.sub(v,G.mul(Q,G.dot(v,Q))));
        }
        if(mode==='rimF32Backproject'){
          const nativeCentre=q.rings[rail].c, p=G.add(nativeCentre,G.mul(u,q.rings[rail].r)).map(Math.fround);
          const d=G.sub(p,nativeCentre);
          u=G.unit(G.sub(d,G.mul(q.a,G.dot(d,q.a))));
        }
        if(normalForm!=='outward')u=G.mul(u,-1);
        if(normalForm.startsWith('unit'))u=G.unit(u);
        if(normalForm.endsWith('PositiveZero'))u=u.map(x=>x===0?0:x);
        const v=u.map(Math.fround),w=Array.from(f.normals.subarray(3*j,3*j+3));
        for(const [i,x]of v.entries()){
          if(Object.is(x,w[i]))exact++;
          else if(x===0&&w[i]===0)zeroSignOnly++;
          else nonexact++;
        }
        maxError=Math.max(maxError,G.norm(G.sub(v,w)));
      }
      variants[tag]=[exact,zeroSignOnly,nonexact,maxError];
    }
  }
  const expected=2*(n+1)*3;
  const rails=new Map(),stationComparison={positions:0,normalDifferences:0,nonzeroDifferences:0,maxNormalResidual:0,stationDifferences:[],endpointDifferences:[]};
  for(let t=0;t<n;t++)for(const rail of [0,1]){
    const k=wrap(t-(old&&rail===0?1:0),n),i=2*t+rail,v=Array.from(f.normals.subarray(3*i,3*i+3));
    if(!rails.has(k)){rails.set(k,v);continue;}
    const u=rails.get(k);
    stationComparison.positions++;
    stationComparison.normalDifferences+=v.some((x,j)=>!Object.is(x,u[j]));
    stationComparison.nonzeroDifferences+=v.some((x,j)=>x!==u[j]);
    if(v.some((x,j)=>!Object.is(x,u[j])))stationComparison.stationDifferences.push([k,G.norm(G.sub(v,u))]);
    stationComparison.maxNormalResidual=Math.max(stationComparison.maxNormalResidual,G.norm(G.sub(v,u)));
  }
  for(const rail of [0,1]){
    const a=Array.from(f.normals.subarray(rail*3,rail*3+3)), b=Array.from(f.normals.subarray((2*n+rail)*3,(2*n+rail)*3+3));
    if(a.some((x,i)=>!Object.is(x,b[i])))stationComparison.endpointDifferences.push([rail,G.norm(G.sub(a,b))]);
  }
  const pos={};
  for(const centre of ['nativeRings','nativeAxis'])for(const mode of ['binary64Radial','float32WorldRadial','unitFloat32WorldRadial']){
    const tag=centre+'/'+mode;
    let exact=0,errors=0,maxError=0;
    for(let t=0;t<=n;t++)for(const rail of [0,1]){
      const j=t*2+rail,k=wrap(t-(old&&rail===0?1:0),n),a=tau*k/n;
      const o=centre==='nativeRings'?q.rings[rail].c:G.add(q.p,G.mul(q.a,q.levels[rail]));
      const radius=centre==='nativeRings'?q.rings[rail].r:q.r;
      let u=G.add(G.mul(q.x,Math.cos(a)),G.mul(q.y,Math.sin(a)));
      if(mode==='unitFloat32WorldRadial')u=G.unit(u);
      if(mode!=='binary64Radial')u=u.map(Math.fround);
      const v=G.add(o,G.mul(u,radius)).map(Math.fround),w=Array.from(f.vertices.subarray(3*j,3*j+3));
      for(const [i,x]of v.entries())if(Object.is(x,w[i]))exact++;else errors++;
      maxError=Math.max(maxError,G.norm(G.sub(v,w)));
    }
    pos[tag]=[exact,errors,maxError];
  }
  return {expected,variants,pos,stationComparison};
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!file.toLowerCase().endsWith('.sldprt'))continue;
  const raw=fs.readFileSync(p.join(root,file)),h=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(!HOLD.has(h)||seen.has(h))continue;
  seen.add(h);
  let S;
  try{S=P.streams(raw);}catch{bump('unsupportedContainer');continue;}
  const names=Object.keys(S),save=H.saved(names,k=>S[k]),legacy=U.isOLE2(raw);
  const version=U.displayListsVersion(S)??(legacy?(save.version??save.history.at(-1)?.version):null);
  if(!version){bump('unclassifiedHeader');continue;}
  const shapes=nativeParts(raw,S);
  if(!shapes.length)continue;
  const F=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
  if(!F.faces.length)continue;
  const q0=[];
  for(const q of shapes){
    const candidates=[];
    for(const [index,f]of F.faces.entries()){
      if(!HOLD.get(h).has(index))continue;
      const a=railMesh(q,f);
      if(a)candidates.push([index,a]);
    }
    if(candidates.length===1)q0.push([q.face,...candidates[0],q]);
    if(candidates.length>1)bump('ambiguousCacheMatches');
  }
  const chosen=new Map();
  for(const [face,idx,a,q] of q0){
    if(!chosen.has(idx)){chosen.set(idx,[face,a,q]);continue;}
    const old=chosen.get(idx);
    if(old && (a.n!==old[1].n || a.first.join(':')!==old[1].first.join(':') ||
               a.second.join(':')!==old[1].second.join(':')))chosen.set(idx,null);
  }
  if(chosen.size)bump('filesWithMatchedCylinders');
  for(const [idx,item]of chosen){
    if(item===null){bump('nonidenticalSourceWitnesses');continue;}
    const [face,a,q]=item;
    const low=version>=8000?0:a.n-1;
    const pass=a.first[0]===0&&a.first[1]===low&&a.second[0]===1&&a.second[1]===0;
    if(!pass||q.face!==HOLD.get(h).get(idx).face)continue;
    const check=stripScore(q,F.faces[idx],a.n,version);
    rows.push({h,face,displayIndex:idx,writer:version,n:a.n,...check});
    bump('compared');
    bump('comparedNormalComponents',check.expected);
    for(const [k,v]of Object.entries(check.stationComparison))if(typeof v==='number'&&k!=='maxNormalResidual')bump('pairedRail '+k,v);
    for(const [name,[exact,sign,other]]of Object.entries(check.variants)){
      bump(name+' complete',+(exact===check.expected));
      bump(name+' numeric',+(exact+sign===check.expected));
      bump(name+' wrongNonzero',other);
      bump(name+' mismatchedZeroSign',sign);
    }
    for(const [name,[exact,errors]]of Object.entries(check.pos)){
      bump(name+' wholePositions',+(exact===check.expected));
      bump(name+' positionComponentsLost',errors);
    }

  }
}
console.log(JSON.stringify({counts,rows},null,1));
