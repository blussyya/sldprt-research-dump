'use strict';

// EXP-432. Predict the shared edge subdivisions from the cylinder's angular grid.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const rd=x=>JSON.parse(zlib.gunzipSync(fs.readFileSync(x)));
const [root,maps,reader,refs,foot,step,out]=process.argv.slice(2).map(x=>path.resolve(x));
const steps=new Map(rd(step).filter(r=>r[7].adjustedStep).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[7].adjustedStep]));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const {extractDisplayLists}=require(path.join(reader,'src/display'));
const {curveProject,curvePoint,curveRange,surfaceEval,surfaceRange}=require(path.join(reader,'src/geom/eval'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const refsMap=new Map(rd(refs).filter(r=>r[6][8].length).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[6][8]]));
const faceMap=new Map(rd(foot).filter(r=>r[9]&&r[7]===r[8]).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[8]]));
const files=new Set([...faceMap.keys()].map(x=>x.split(':')[0]));
const seen=new Set(),result=[];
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
   const h=steps.get([d,s.id,j,id].join(':'));
   if(!h)continue;
   const native=[...new Set(nf.loops.flatMap(x=>x.coedges.map(c=>c.edge)))].map(i=>model.edges.get(i))
       .filter(e=>e.curve.type==='bspline'&&e.curve.ctrl.length>=100);
   const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
   const sub=(a,b)=>a.map((x,j)=>x-b[j]);
   const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
   const tau=Math.PI*2,delta=tau/24;
   const wrap=x=>x-tau*Math.round(x/tau);
   const blend=(a,b,t)=>a.map((x,j)=>x+(b[j]-x)*t);
   for(const e of native){
    const neigh=model.faces.filter(ff=>ff!==nf&&ff.loops.some(l=>l.coedges.some(c=>model.edges.get(c.edge)===e)));
    if(neigh.length!==1||neigh[0].surface.type!=='cylinder')continue;
    const S=neigh[0].surface,Y=cross(S.a,S.x),c=e.curve;
    const ang=p=>{const r=sub(p,S.p);return Math.atan2(dot(r,Y),dot(r,S.x));};
    const ends=e.v.map(v=>model.vertices.get(v).p).map(p=>[curveProject(c,p).t,p]).sort((a,b)=>a[0]-b[0]);
    const [start]=curveRange(c),[[a,e0],[z,e1]]=ends;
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
    const ranked=Array.from({length:96},(_,i)=>[i+1,harmonic(angles,i+1)])
                      .sort((a,b)=>b[1]-a[1]);
    const phaseError=Math.max(...angles.map(q=>Math.abs(q-Math.round(q/delta)*delta)));
    const phases=[];
    for(const phase of [0,delta/2]){
     const tot={},matched={};
     for(const [i,[ta,A]] of grid.entries()){
      if(i===grid.length-1)break;
      const [tb,B]=grid[i+1],aa=ang(A),bb=aa+wrap(ang(B)-aa),high=Math.max(aa,bb),low=Math.min(aa,bb);

      for(let k=Math.ceil((low-phase)/delta);phase+k*delta<high;k++){
       const theta=k*delta+phase;
       if(theta<low+1e-12)continue;
       const t1=(theta-aa)/(bb-aa);
       const YY=S.x.map((x,j)=>Y[j]*Math.cos(theta)-x*Math.sin(theta));
       const a0=dot(sub(A,S.p),YY),a1=dot(sub(B,S.p),YY),t2=a0/(a0-a1);
       const fa=ang(A.map(Math.fround)), fb=fa+wrap(ang(B.map(Math.fround))-fa);
       const t3=(theta-fa)/(fb-fa);
       let lowT=ta,hiT=tb;const sign=Math.sign(wrap(ang(A)-theta));
       for(let q=0;q<36;q++){
        const m=(lowT+hiT)/2;
        if(Math.sign(wrap(ang(curvePoint(c,m))-theta))===sign)lowT=m;else hiT=m;
       }
       const t4=((lowT+hiT)/2-ta)/(tb-ta);
       const p=curvePoint(c,(lowT+hiT)/2),dV=sub(B,A);
       const t5=dot(sub(p,A),dV)/dot(dV,dV);
       const methods={angle:blend(A,B,t1),ray:blend(A,B,t2),f32Angle:blend(A.map(Math.fround),B.map(Math.fround),t3),
                      nativeCut:blend(A,B,t4),nativeProjected:blend(A,B,t5)};
       for(const [type,r] of Object.entries(methods)){
        const total=tot[type]??(tot[type]={predicted:0,exact:0,near10nm:0,near100nm:0,near1um:0,maxError:0});
        const q=r.map(Math.fround);
        total.predicted++;total.exact+=subdivisions.has(q.join(','));
        let best=Infinity,pair;
        for(const p of F){const d=Math.hypot(...sub(p,q));if(d<best){best=d;pair=p;}}
        total.near10nm+=best<=1e-8;total.near100nm+=best<=1e-7;total.near1um+=best<=1e-6;total.maxError=Math.max(total.maxError,best);
        if(best<=1e-7){
         (matched[type]??=new Set()).add(pair.join(','));
         total.maxErrorAmong100nmMatches=Math.max(total.maxErrorAmong100nmMatches??0,best);
        }
       }
      }
     }
     for(const [type,c] of Object.entries(tot))c.uniqueObservedWithin100nm=matched[type]?.size??0;
     phases.push([phase,tot]);
    }
    result.push([d,s.id,j,id,e.displayId,neigh[0].displayId,{
     coarse:coarse.size,subdivisions:subdivisions.size,nativeGrid:grid.length,
     strongestHarmonic:ranked[0],coarseHarmonic24:harmonic(base,24),maxPhaseErrorRadians:phaseError,
     methodsByPhase:phases}]);
   }
  }
 }
}

result.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]||a[4]-b[4]);
const raw=Buffer.from(JSON.stringify(result));
fs.writeFileSync(out,zlib.gzipSync(raw));
console.log(JSON.stringify({edges:result.map(r=>[r[0].slice(0,8),...r.slice(1)]),rangesSHA256:sha(raw)},null,2));
