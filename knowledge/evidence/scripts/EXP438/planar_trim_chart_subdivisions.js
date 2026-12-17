'use strict';

// EXP-438. Separate native chart anchors and grid subdivisions at the planar trims.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const rd=x=>JSON.parse(zlib.gunzipSync(fs.readFileSync(x)));
const [root,maps,reader,refs,foot,step,out]=process.argv.slice(2).map(x=>path.resolve(x));
const steps=new Map(rd(step).filter(r=>r[7].adjustedStep).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[7].exactInterval]));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const {extractDisplayLists}=require(path.join(reader,'src/display'));
const {curveProject,curveRange,surfaceEval,surfaceRange}=require(path.join(reader,'src/geom/eval'));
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
   const H=steps.get([d,s.id,j,id].join(':'));
   if(!H)continue;const h=H.lo+(H.hi-H.lo)*(id===259?168:6)/200;
   const native=nf.loops.flatMap(l=>l.coedges.map(c=>model.edges.get(c.edge)));
   const s0=nf.surface, [[U0,U1],[V0,V1]]=surfaceRange(s0),U=[U0,(U0+U1)/2,U1];
   const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
   const sub=(a,b)=>a.map((x,j)=>x-b[j]);
   const pp=(u,v)=>surfaceEval(s0,u,v).p;
   const sf=nf.surface,[[umin,umax],[vmin,vmax]]=surfaceRange(sf);
   const startMid=pp((umin+umax)/2,vmin).map(Math.fround).join(',');
   const startTests=native.filter(e=>e.curve.type==='line').map(e=>[e.displayId,f.edgeAnnotations.filter(x=>x.id===e.displayId)
       .some(x=>x.vertices.some(i=>Array.from(f.vertices.slice(3*i,3*i+3)).join(',')===startMid))]);
   for(const e of native.filter(x=>x.curve.type==='intersection')){
    const P0=e.curve.surfaces.find(x=>x.type==='plane');
    const F=q=>dot(sub(q,P0.p),P0.n);
    const Q=new Map();
    for(const l of f.edgeAnnotations.filter(x=>x.id===e.displayId))for(const p0 of l.vertices){
     const q=Array.from(f.vertices.slice(3*p0,3*p0+3));Q.set(q.join(','),[q,uv[p0]]);
    }
    const points=[...Q.values()].sort((a,b)=>a[1][0]-b[1][0]);
    const targets=points.map(([p,[u,v]],j)=>({j,axis:u===.5?'U':Math.fround(Math.round(v/h)*h)===v?'V':''})).filter(x=>x.axis);
    const anchored=points.filter(([p,[u,v]],j)=>!targets.some(x=>x.j===j));
    const counts={},tests=[];
    for(const t of targets){
     const i=t.axis==='V'?1:0,dir=t.axis==='V'?-1:1;
     const [x,kv]=points[t.j];
     const a=anchored.findLastIndex(([q,r])=>r[i]*dir<kv[i]*dir);
     if(a<0||a+1===anchored.length)throw Error('No cap anchors');
     const [p0,u0]=anchored[a],[p1,u1]=anchored[a+1];
     const gamma=(kv[i]-u0[i])/(u1[i]-u0[i]);
     const pos=p0.map((x,j)=>x+gamma*(p1[j]-x)),error=Math.hypot(...sub(x,pos)),
           delta=Math.abs(kv[1-i]-(u0[1-i]+gamma*(u1[1-i]-u0[1-i])));
     const c=counts[t.axis]??(counts[t.axis]={n:0,exact:0,linear1nm:0,maxError:0,maxParamError:0});
     c.n++; c.exact+=pos.map(Math.fround).join(',')===x.join(',');c.linear1nm+=error<=1e-9;
     c.maxError=Math.max(c.maxError,error);c.maxParamError=Math.max(c.maxParamError,delta);
     const target=t.axis==='V'?Math.round(kv[1]/h)*h:.5;
     const ex=y=>t.axis==='V'?pp(y,target):pp(target,y);
     let uL=Math.min(u0[1-i],u1[1-i]),uH=Math.max(u0[1-i],u1[1-i]);
     const sign=Math.sign(F(ex(uL)));
     for(let j=0;j<60;j++){const m=(uL+uH)/2;if(Math.sign(F(ex(m)))===sign)uL=m;else uH=m;}
     const qP=ex((uL+uH)/2),F0=F(qP);
     const N0=sub(p1,p0),sN=dot(N0,N0);
     const g=dot(sub(qP,p0),N0)/sN;
     const PP=p0.map((x,j)=>x+g*N0[j]);const dp=Math.hypot(...sub(x,PP));
     const op=t.axis==='V'?kv[0]:kv[1];
     const qS=ex(op),gS=dot(sub(qS,p0),N0)/sN,PG=p0.map((x,j)=>x+gS*N0[j]);
     const actual=dot(sub(x,p0),N0)/sN;
     const chordError=Math.hypot(...sub(x,p0.map((x,j)=>x+actual*N0[j])));
     for(const [key,value] of Object.entries({gridPositions:1,chordWithin1nm:Number(chordError<=1e-9),nativeExact:Number(PP.map(Math.fround).join(',')===x.join(',')),savedUVExact:Number(PG.map(Math.fround).join(',')===x.join(','))})){
       c[key]=(c[key]??0)+value;
     }
     c.chordErrorMetres=Math.max(c.chordErrorMetres??0,chordError);
     c.nativeProjectedErrorMetres=Math.max(c.nativeProjectedErrorMetres??0,dp);
     c.savedUVProjectedErrorMetres=Math.max(c.savedUVProjectedErrorMetres??0,Math.hypot(...sub(x,PG)));
     tests.push([t.axis,t.j,a]);
    }
    const chart=e.curve.chart;
    const exact=chart.filter(p=>Q.has(p.map(Math.fround).join(','))).length;
    const nearest=chart.map(p=>Math.min(...[...Q.values()].map(([q])=>Math.hypot(...sub(q,p)))));
    result.push([d,s.id,j,id,e.displayId,{positions:Q.size,gridTargets:targets.length,
     anchorCandidates:anchored.length,nativeChart:chart.length,chartExact:exact,chartWithin1um:nearest.filter(d=>d<=1e-6).length,
     chartMaxErrorMetres:Math.max(...nearest),planeMaxErrorMetres:Math.max(...[...Q.values()].map(([q])=>Math.abs(F(q)))),
     startTests,counts,tests}]);
   }
  }
 }
}

result.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]||a[4]-b[4]);
const raw=Buffer.from(JSON.stringify(result));
fs.writeFileSync(out,zlib.gzipSync(raw));
console.log(JSON.stringify({faces:result.map(r=>[r[0].slice(0,8),...r.slice(1,5),{...r[5],tests:r[5].tests.length}]),rangesSHA256:sha(raw)},null,2));
