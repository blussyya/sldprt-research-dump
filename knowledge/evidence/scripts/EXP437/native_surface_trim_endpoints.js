'use strict';

// EXP-437. Evaluate the native surface at the long-edge trim vertices.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const rd=x=>JSON.parse(zlib.gunzipSync(fs.readFileSync(x)));
const [root,maps,reader,refs,foot,step,out]=process.argv.slice(2).map(x=>path.resolve(x));
const steps=new Map(rd(step).filter(r=>r[7].adjustedStep).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),[r[7].exactInterval.lo,r[7].exactInterval.hi]]));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const {extractDisplayLists}=require(path.join(reader,'src/display'));
const {curveProject,curvePoint,curveRange,surfaceEval,surfaceRange}=require(path.join(reader,'src/geom/eval'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const refsMap=new Map(rd(refs).filter(r=>r[6][8].length).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[6][8]]));
const faceMap=new Map(rd(foot).filter(r=>r[9]&&r[7]===r[8]).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[8]]));
const files=new Set([...faceMap.keys()].map(x=>x.split(':')[0]));
const seen=new Set(),result=[];
const bits=new DataView(new ArrayBuffer(4));
function f32key(p){
 bits.setFloat32(0,p,false);
 const x=bits.getUint32(0,false);
 return x>=0x80000000 ? (0xffffffff-x) : (0x80000000+x);
}
for(const dir of ['test files new','test files original','test files online'])for(const file of fs.readdirSync(path.join(root,dir),{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,dir,file)),d=sha(raw);
 if(!files.has(d)||seen.has(d))continue;
 seen.add(d);
 const m=rd(path.join(maps,d+'.json.gz')),s=m.streams.find(r=>r.type==='DisplayLists__ZLB'),all=P.streams(raw),model=build(P.readBody(raw).parsed);
 for(const [j,part] of s.parts.entries()){
  const b=Buffer.concat(part.chunks.map(([a,z])=>zlib.inflateSync(all[s.name].subarray(a+8,z))));
  for(const f of extractDisplayLists(b,true).faces){
   const off=refsMap.get([d,s.id,j,f.geometryEnd].join(':'));if(!off)continue;
   const id=faceMap.get([d,s.id,j,off[1][1]].join(':'));if(id==null)continue;
   const nf=model.faces.find(r=>r.displayId===id);if(nf?.surface.type!=='bspline')continue;
   const uv=Array.from({length:f.vertexCount},(_,i)=>off.map(([x])=>b.readFloatLE(x+16+4*i)));
   const interval=steps.get([d,s.id,j,id].join(':'));
   if(!interval)continue;
   const [lo,hi]=interval,index=({259:168,265:6})[id];
   if(index===undefined)throw Error('Unknown held face');
   const h=lo+(hi-lo)*index/200;
   const native=[...new Set(nf.loops.flatMap(x=>x.coedges.map(c=>c.edge)))].map(i=>model.edges.get(i))
       .filter(e=>e.curve.type==='bspline'&&e.curve.ctrl.length>=100);
   const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
   const sub=(a,b)=>a.map((x,j)=>x-b[j]);
   const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
   const tau=Math.PI*2,delta=tau/24;
   const wrap=x=>x-tau*Math.round(x/tau);
   const blend=(a,b,t)=>a.map((x,j)=>x+(b[j]-x)*t);
   const faceResult={postHocStepIndex:index,boundaries:[]};
   const XYZ=i=>Array.from(f.vertices.slice(3*i,3*i+3));
   const xyzkey=p=>p.join(',');
   const seenBoundary=new Set(f.edgeAnnotations.filter(x=>x.id).flatMap(x=>x.vertices.map(i=>xyzkey(XYZ(i)))));
   const interior=new Map();
   for(let i=0;i<f.vertexCount;i++){
    const p=XYZ(i);
    if(!seenBoundary.has(xyzkey(p)))interior.set(xyzkey(p),uv[i]);
   }
   const surf=nf.surface,[[u0,u1],[v0,v1]]=surfaceRange(surf),mid=(u0+u1)/2;
   const planes=nf.loops.flatMap(l=>l.coedges.map(c=>model.edges.get(c.edge).curve))
      .filter(x=>x.type==='intersection'&&x.surfaces.includes(surf))
      .flatMap(x=>x.surfaces.filter(p=>p.type==='plane'));
   if(planes.length!==1)throw Error('Missing planar trim');
   const [plane]=planes;
   const fCut=v=>dot(sub(surfaceEval(surf,mid,v).p,plane.p),plane.n);
   let vL=v0,vR=v1;
   const sign=Math.sign(fCut(v0));
   if(sign===Math.sign(fCut(v1))||!sign)throw Error('Missing trim bracket');
   for(let i=0;i<60;i++){
    const m=(vL+vR)/2;
    if(Math.sign(fCut(m))===sign)vL=m;else vR=m;
   }
   const trim=(vL+vR)/2,midSummary={predicted:0,observed:interior.size,xyzExact:0,uvExact:0};
   for(let k=1;v0+k*h<trim;k++){
    const v=v0+k*h,q=surfaceEval(surf,mid,v).p.map(Math.fround),uv=interior.get(xyzkey(q));
    midSummary.predicted++;
    midSummary.xyzExact+=!!uv;
    midSummary.uvExact+=Number(uv&&uv[0]===Math.fround(mid)&&uv[1]===Math.fround(v))||0;
   }
   faceResult.interior=midSummary;
   for(const e of native){
    const neigh=model.faces.filter(ff=>ff!==nf&&ff.loops.some(l=>l.coedges.some(c=>model.edges.get(c.edge)===e)));
    if(neigh.length!==1||neigh[0].surface.type!=='cylinder')continue;
    const S=neigh[0].surface,Y=cross(S.a,S.x),c=e.curve;
    const ang=p=>{const r=sub(p,S.p);return Math.atan2(dot(r,Y),dot(r,S.x));};
    const ends=e.v.map(v=>model.vertices.get(v).p).map(p=>[curveProject(c,p).t,p]).sort((a,b)=>a[0]-b[0]);
    const [start]=curveRange(c),[[a,P0],[z,P1]]=ends;
    const dist=(P,Q)=>Math.hypot(...sub(P,Q));
    const nativeSide=[u0,u1].sort((u,v)=>dist(surfaceEval(surf,u,a).p,P0)-dist(surfaceEval(surf,v,a).p,P0))[0];
    const e0=surfaceEval(surf,nativeSide,a).p,e1=surfaceEval(surf,nativeSide,z).p;
    const grid=[[a,e0]];
    for(let k=Math.ceil((a-start)/h);start+k*h<z;k++){
     const t=start+k*h;
     if(t>a+1e-14)grid.push([t,curvePoint(c,t)]);
    }
    grid.push([z,e1]);
    const observed=new Map(),coarse=new Map(),subdivisions=new Map();
    for(const label of f.edgeAnnotations){
     if(label.id!==e.displayId)continue;
     for(const i of label.vertices){
      const p=Array.from(f.vertices.slice(i*3,i*3+3)),key=p.join(',');
      observed.set(key,p);
      const [u]=uv[i];
      if(Math.min(Math.abs(u),Math.abs(u-1))<=1e-10){coarse.set(key,p);}
      else{subdivisions.set(key,p);}
     }
    }
    for(const k of coarse.keys())subdivisions.delete(k);
    const F=[...subdivisions.values()];
    const harmonic=(arr,k)=>Math.hypot(arr.reduce((z,a)=>z+Math.cos(a*k),0),
                                     arr.reduce((z,a)=>z+Math.sin(a*k),0))/arr.length;
    const angles=F.map(ang),base=[...coarse.values()].map(ang);
    const nativeCoarse=new Set(grid.map(([t,p])=>xyzkey(p.map(Math.fround))));
    const gridExact=[...nativeCoarse].filter(k=>coarse.has(k)).length;
    const fullExact=[...nativeCoarse].filter(k=>observed.has(k)).length;
    const ranked=Array.from({length:96},(_,i)=>[i+1,harmonic(angles,i+1)])
                      .sort((a,b)=>b[1]-a[1]);
    const phaseError=Math.max(...angles.map(q=>Math.abs(q-Math.round(q/delta)*delta)));
    const phases=[];
    for(const phase of [0]){
     const tot={},matched={},misses=[],collapsed=[];
     for(const [i,[ta,A]] of grid.entries()){
      if(i===grid.length-1)break;
      const [tb,B]=grid[i+1],aa=ang(A),bb=aa+wrap(ang(B)-aa),high=Math.max(aa,bb),low=Math.min(aa,bb);

      for(let k=Math.ceil((low-phase)/delta);phase+k*delta<high;k++){
       const theta=k*delta+phase;
       if(theta<=low+1e-12||theta>=high-1e-12)continue;
       const radial=r=>r.map((v,j)=>v-dot(r,S.a)*S.a[j]);
       const rA=radial(sub(A,S.p)),rB=radial(sub(B,S.p)),D=sub(rB,rA);
       const P=S.x.map((x,j)=>S.r*(x*Math.cos(theta)+Y[j]*Math.sin(theta)));
       const W=sub(P,rA),t=dot(W,D)/dot(D,D);
       const Af=A.map(Math.fround),Bf=B.map(Math.fround);
       const aF=radial(sub(Af,S.p)),bF=radial(sub(Bf,S.p)),DF=sub(bF,aF);
       const tF=dot(sub(P,aF),DF)/dot(DF,DF);
       const f=Math.fround,radA=rA.map(f),radB=rB.map(f),df=sub(radB,radA).map(f),v0=sub(P.map(f),radA).map(f);
       const dotF=(x,y)=>f(x.reduce((sum,u,j)=>f(sum+f(u*y[j])),0));
       const single=f(dotF(v0,df)/dotF(df,df));
       const method=blend(A,B,t);
       const qKey=method.map(Math.fround).join(',');
       if(qKey===Af.join(',')||qKey===Bf.join(',')){
        collapsed.push([i,k,Math.min(t,1-t)]);
        continue;
       }
       const D3=sub(B,A),l=dot(D3,S.a),d3sq=dot(D3,D3),fAng=(theta-aa)/(bb-aa);
       const p1=t+(fAng-t)*l*l/d3sq;
       const ref=sub(P,rA);
       const p2=(dot(ref,D)+fAng*l*l)/d3sq;
       const rlen=dot(D,D),ratio=l*l/rlen;
       const later=P.map((x,j)=>x+(dot(sub(A,S.p),S.a)+fAng*l)*S.a[j]+S.p[j]);
       const p3=dot(sub(later,A),D3)/d3sq;
       const zF=dot(sub(Bf,Af),S.a);
       const aaF=ang(Af),bbF=aaF+wrap(ang(Bf)-aaF);
       const thetaF=aaF+wrap(theta-aaF),fAngF=(thetaF-aaF)/(bbF-aaF);
       const p4=tF+(fAngF-tF)*zF*zF/dot(sub(Bf,Af),sub(Bf,Af));
       const p5=t + (fAng-t)*l*l/rlen;
       const kappa=-t*(1-t)*l*l/(6*S.r);
       const ek=dot(P,D)/(S.r*rlen);
       const p6=t+kappa*ek;
       const methods={radialProjection:method,helixProjection:blend(A,B,p1),combinedProjection:blend(A,B,p2),
                      rotateAxial:blend(A,B,p3),roundedEnds3D:blend(Af,Bf,p4),radialDenominator:blend(A,B,p5),taylor:blend(A,B,p6)};
       for(const [type,r] of Object.entries(methods)){
        const total=tot[type]??(tot[type]={predicted:0,exact:0,near10nm:0,near100nm:0,near1um:0,maxError:0});
        const q=r.map(Math.fround);
        total.predicted++;total.exact+=subdivisions.has(q.join(','));
        let best=Infinity,pair;
        for(const p of F){const d=Math.hypot(...sub(p,q));if(d<best){best=d;pair=p;}}
        total.near10nm+=best<=1e-8;total.near1nm=(total.near1nm??0)+Number(best<=1e-9);total.near100nm+=best<=1e-7;total.near1um+=best<=1e-6;total.maxError=Math.max(total.maxError,best);
        if(best>1e-7 && type==='radialProjection')misses.push([i,k,Math.min(t,1-t),best]);
        if(best>0&&best<=1e-7){
         const changed=q.map((x,j)=>Math.abs(f32key(x)-f32key(pair[j])));
         total.differentCoords=(total.differentCoords??0)+changed.filter(v=>v).length;
         total.oneUlpPositions=(total.oneUlpPositions??0)+Number(changed.filter(v=>v).length===1&&Math.max(...changed)===1);
         total.maxUlp=Math.max(total.maxUlp??0,...changed);
        }
        if(best<=1e-7){
         (matched[type]??=new Set()).add(pair.join(','));
         total.maxErrorAmong100nmMatches=Math.max(total.maxErrorAmong100nmMatches??0,best);
        }
       }
      }
     }
     for(const [type,c] of Object.entries(tot))c.uniqueObservedWithin100nm=matched[type]?.size??0;
     phases.push([phase,tot,misses,collapsed]);
    }
    faceResult.boundaries.push({edge:e.displayId,adjacentCylinder:neigh[0].displayId,
     coarseObserved:coarse.size,coarsePredicted:nativeCoarse.size,gridExact,fullExact,
     topologicalStartExact:observed.has(xyzkey(P0.map(Math.fround))),
     topologicalEndExact:observed.has(xyzkey(P1.map(Math.fround))),
     surfaceStartExact:observed.has(xyzkey(e0.map(Math.fround))),
     surfaceEndExact:observed.has(xyzkey(e1.map(Math.fround))),
     subdivisionsObserved:subdivisions.size,subdivisionsPredicted:phases[0][1].helixProjection.predicted,
     subdivisionsExact:phases[0][1].helixProjection.exact,
     subdivisionsNear1nm:phases[0][1].helixProjection.near1nm});
   }
   result.push([d,s.id,j,id,faceResult]);
  }
 }
}

result.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]);
const raw=Buffer.from(JSON.stringify(result));
fs.writeFileSync(out,zlib.gzipSync(raw));
console.log(JSON.stringify({faces:result.map(r=>[r[0].slice(0,8),...r.slice(1)]),rangesSHA256:sha(raw)},null,2));
