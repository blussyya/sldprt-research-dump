'use strict';

// EXP-421. Test the complete coarse boundary lattice from a calibrated step.
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const [root,maps,reader,steps,footers,out]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(path.join(reader,'src/parasolid/partition'));
const {build}=require(path.join(reader,'src/brep/native'));
const {curveProject,curvePoint,curveRange}=require(path.join(reader,'src/geom/eval'));
const {extractDisplayLists}=require(path.join(reader,'src/display'));
const hash=v=>crypto.createHash('sha256').update(v).digest('hex');
const load=p=>JSON.parse(zlib.gunzipSync(fs.readFileSync(p)));
const expect=new Map(), labels=new Map(), wanted=new Set();
for(const [d,i,j,off,f,shape,n,r] of load(steps)){
  if(!r.results||!r.exactInterval)continue;
  const next=r.results.filter(x=>x.checked);
  if(next.length!==1)throw Error('Expected one entirely held-back edge');
  expect.set([d,i,j,off,f].join(':'),[next[0].edge,r.adjustedStep]);
  wanted.add(d);
}
for(const [d,i,j,c,p,at,kind,value,native,complete] of load(footers)){
  if(complete&&value===native)labels.set([d,i,j,native].join(':'),true);
}
const f32=p=>p.map(Math.fround);
const key=p=>p.join(',');
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
function toward(q,a,b){
  const d=sub(b,a),xx=dot(d,d);
  if(!xx)return Infinity;
  const t=dot(sub(q,a),d)/xx;
  if(t<0||t>1)return Infinity;
  return Math.hypot(...sub(q,a.map((x,j)=>x+d[j]*t)));
}
const seen=new Set(),rows=[];
for(const dir of ['test files new','test files original','test files online']){
  for(const rel of fs.readdirSync(path.join(root,dir),{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,dir,rel)),d=hash(raw);
    if(!wanted.has(d)||seen.has(d))continue;
    seen.add(d);
    const map=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,d+'.json.gz'))));
    const s=map.streams.find(x=>x.type==='DisplayLists__ZLB'),all=P.streams(raw);
    const model=build(P.readBody(raw).parsed);
    for(const [j,sec] of s.parts.entries()){
      const data=Buffer.concat(sec.chunks.map(([a,z])=>zlib.inflateSync(all[s.name].subarray(a+8,z))));
      for(const f of extractDisplayLists(data,true).faces){
        const pref=[d,s.id,j,f.geometryEnd].join(':')+':';
        for(const [k,[id,h]] of [...expect]){
          if(!k.startsWith(pref))continue;
          expect.delete(k);
          const faceNumber=+k.slice(pref.length);
          if(!labels.has([d,s.id,j,faceNumber].join(':')))throw Error('Unverified face label');
          const face=model.faces.find(x=>x.displayId===faceNumber);
          const edgeId=face.loops.flatMap(l=>l.coedges.map(x=>x.edge))
                             .find(n=>model.edges.get(n).displayId===id);
          const edge=model.edges.get(edgeId),c=edge.curve;
          const start=curveRange(c)[0],ends=edge.v.map(i=>model.vertices.get(i).p);
          const uv=ends.map(p=>curveProject(c,p));
          if(uv.some(x=>x.d>1e-6))throw Error('Unverified endpoint projection');
          const sorted=uv.map((v,j)=>[v.t,ends[j]]).sort((a,b)=>a[0]-b[0]);
          const [[low,p0],[high,p1]]=sorted;
          if(!(high>low)||h<=0)throw Error('Invalid native range or step');
          const grid=[f32(p0)];
          for(let n=Math.ceil((low-start)/h);start+n*h<high;n++){
            if(n>100000)throw Error('Excessive sample count');
            if(start+n*h>low+1e-14)grid.push(f32(curvePoint(c,start+n*h)));
          }
          grid.push(f32(p1));
          const own=new Map(grid.map(p=>[key(p),p]));
          const observed=new Map();
          for(const label of f.edgeAnnotations){
            if(label.id!==id)continue;
            for(const i of label.vertices){
              const p=Array.from(f.vertices.slice(3*i,3*i+3));
              observed.set(key(p),p);
            }
          }
          // Compare stored positions, counting each set once.
          let predictedExact=0,missingExactButNear1um=0,observedOffGrid=0,offGridNear100nm=0,offGridNear1um=0,maxChordMetres=0;
          for(const [k,p] of own){
            if(observed.has(k)){predictedExact++;continue;}
            for(const r of observed.values()){
              if(Math.hypot(...sub(r,p))>1e-6)continue;
              missingExactButNear1um++;
              break;
            }
          }
          const pairs=grid.slice(1).map((q,i)=>[grid[i],q]);
          for(const [k,p] of observed){
            if(own.has(k))continue;
            observedOffGrid++;
            let best=Infinity;
            for(const [a,b] of pairs)best=Math.min(best,toward(p,a,b));
            offGridNear100nm+=best<=1e-7;
            offGridNear1um+=best<=1e-6;
            maxChordMetres=Math.max(maxChordMetres,best);
          }
          rows.push([d,s.id,j,faceNumber,id,{predicted:own.size,observed:observed.size,predictedExact,missingExactButNear1um,
                     observedOffGrid,offGridNear100nm,offGridNear1um,maxChordMetres}]);
        }
      }
    }
  }
}
if(expect.size)throw Error('Missing expected display face');
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]);
const bytes=Buffer.from(JSON.stringify(rows));
fs.writeFileSync(out,zlib.gzipSync(bytes));
console.log(JSON.stringify({checks:rows.map(r=>[r[0].slice(0,8),...r.slice(1)]),rangesSHA256:hash(bytes)},null,2));
