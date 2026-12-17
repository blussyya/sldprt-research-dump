'use strict';

// EXP-429. Join the stored triangle topology to the B-spline coarse cells.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const rd=x=>JSON.parse(zlib.gunzipSync(fs.readFileSync(x)));
const [root,maps,reader,refs,foot,step,out]=process.argv.slice(2).map(x=>path.resolve(x));
const steps=new Map(rd(step).filter(r=>r[7].adjustedStep).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[7].adjustedStep]));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const {extractDisplayLists}=require(path.join(reader,'src/display'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const refsMap=new Map(rd(refs).filter(r=>r[6][8].length).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[6][8]]));
const faceMap=new Map(rd(foot).filter(r=>r[9]&&r[7]===r[8]).map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r[8]]));
const files=new Set([...faceMap.keys()].map(x=>x.split(':')[0]));
const result=[],seen=new Set();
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
   const labels=new Set(f.edgeAnnotations.filter(x=>x.id).flatMap(x=>x.vertices));
   const xyz=i=>Array.from(f.vertices.slice(3*i,3*i+3)).join(',');
   const vert=new Map();
   for(let i=0;i<f.vertexCount;i++){
    const k=xyz(i);if(!vert.has(k))vert.set(k,[...uv[i],false]);
    if(labels.has(i))vert.get(k)[2]=true;
   }
   if(vert.size<1000)continue;
   const mid=[...vert].filter(([k,v])=>!v[2]);
   const long=nf.loops.flatMap(l=>l.coedges.map(c=>model.edges.get(c.edge))).filter(e=>e.curve.type==='bspline'&&e.curve.ctrl.length>100);
   const ox=Array.from({length:f.vertexCount},(_,i)=>xyz(i));
   const triangles=new Set(),idOf=new Map(ox.map((x,j)=>[x,j]));
   const tk=(a,b,c)=>[a,b,c].map(x=>idOf.get(x)).sort((a,b)=>a-b).join(',');
   const tt=[];
   for(let i=0;i<f.triangleIndices.length;i+=3){
    const trip=Array.from(f.triangleIndices.slice(i,i+3),p=>ox[p]);
    if(new Set(trip).size!==3)continue;
    tt.push(trip);
    triangles.add(tk(...trip));
   }
   const coveredFace=new Set(),cells=[];
   for(const e of long){
    const side=new Set(f.edgeAnnotations.filter(a=>a.id===e.displayId).flatMap(a=>a.vertices.map(p=>ox[p])));
    const mset=new Set(mid.map(([k])=>k));
    const sideList=[...side].map(k=>[k,vert.get(k)]);
    const cmp=(a,b)=>a[1][1]-b[1][1];
    let m=mid.slice().sort(cmp),p=sideList.sort(cmp);
    if(!m.length||!p.length)continue;
    const instrip=tt.filter(trip=>trip.every(k=>side.has(k)||mset.has(k))&&trip.some(k=>side.has(k))&&trip.some(k=>mset.has(k)));
    const h=steps.get([d,s.id,j,id].join(':'));
    if(!h)throw Error('step absent');
    const railOld=new Map();
    const midByN=new Map(m.map(([k,[u,v]])=>[Math.round(v/h),k]));
    for(const [k,[u,v]] of p){
     const grid=Math.round(v/h);
     if(Math.fround(h*grid)===v)railOld.set(grid,k);
    }
    const li=new Map(p.map(([k],i)=>[k,i]));
    const stats={indexedCells:0,withoutSubdivision:0,withSubdivision:0,tooManyBoundaryPoints:0,
                 onlyLowerDiagonal:0,onlyMiddleSwitch:0,onlyUpperDiagonal:0,ambiguous:0,notFound:0,
                 duplicateCellTriangles:0,coveredCellTriangles:0};
    for(const [n,k] of midByN){
     const t=midByN.get(n+1),l=railOld.get(n),r=railOld.get(n+1);
     if(!t||!l||!r)continue;
     const L=li.get(l),R=li.get(r);
     if(L>=R)throw Error('Unordered boundary anchors');
     const block=p.slice(L,R+1).map(([k])=>k);
     stats.indexedCells++;
     stats.withoutSubdivision+=block.length===2;
     stats.withSubdivision+=block.length===3;
     stats.tooManyBoundaryPoints+=block.length>3;
     const matched=[];
     for(let z=0;z<block.length;z++){
      const parts=[];
      for(let q=0;q<block.length-1;q++)parts.push(tk(q<z?k:t,block[q],block[q+1]));
      parts.push(tk(k,t,block[z]));
      if(parts.every(x=>triangles.has(x)))matched.push([z,parts]);
     }
     if(matched.length!==1){
      stats.ambiguous+=matched.length>1;
      stats.notFound+=matched.length===0;
      continue;
     }
     const [[z,parts]]=matched;
     stats.onlyLowerDiagonal+=z===0;
     stats.onlyUpperDiagonal+=z===block.length-1;
     stats.onlyMiddleSwitch+=z>0&&z<block.length-1;
     for(const a of parts){
      stats.duplicateCellTriangles+=coveredFace.has(a);
      coveredFace.add(a);
     }
     stats.coveredCellTriangles+=parts.length;
    }
    cells.push([e.displayId,m.length,p.length,instrip.length,stats]);
   }
   result.push([d,s.id,j,id,tt.length,triangles.size,coveredFace.size,cells]);
  }
 }
}

result.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]);
const raw=Buffer.from(JSON.stringify(result));
fs.writeFileSync(out,zlib.gzipSync(raw));
console.log(JSON.stringify({faces:result.map(r=>[r[0].slice(0,8),...r.slice(1)]),rangesSHA256:sha(raw)},null,2));
