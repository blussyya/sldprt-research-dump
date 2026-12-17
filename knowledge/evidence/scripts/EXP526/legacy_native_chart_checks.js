'use strict';

const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const [root,maps,reader,expanded,footers]=process.argv.slice(2).map(x=>path.resolve(x));
const R=require(reader);
const P=require(path.join(reader,'src/parasolid/partition'));
const G=require(path.join(reader,'src/geom/eval'));
const {extractDisplayLists}=require(path.join(reader,'src/display'));
const hash=x=>crypto.createHash('sha256').update(x).digest('hex');
const read=x=>JSON.parse(zlib.gunzipSync(fs.readFileSync(x)));
const inc=(o,k,n=1)=>o[k]=(o[k]||0)+n;

const words=new Map(read(footers).filter(r=>r[5]!==null)
  .map(r=>[[r[0],r[1],r[2],r[4]].join(':'),r]));
const wanted=new Map();
for(const [sha,i,j,code,a,z,q,ranges] of read(expanded)){
  const first=ranges.find(r=>r[2]==='firstScalars');
  const second=ranges.find(r=>r[2]==='secondScalars');
  if(!first||!second)continue;
  if(!wanted.has(sha))wanted.set(sha,[]);
  wanted.get(sha).push([i,j,a,z,first[0]+16,second[0]+16,ranges.at(-1)[1]]);
}

function finitePoint(s,u,v,mode){
  if(s.type==='cone'&&mode==='axial')v/=Math.cos(s.angle);
  try{
    const p=G.surfaceEval(s,u,v).p;
    return p.every(Number.isFinite)?p:null;
  }catch(e){return null;}
}

function errors(s,U,V,X,n,swapped,mode,shift){
  const ds=[];
  for(let i=0;i<n;i++){
    const j=(i+shift)%n,u=U.readFloatLE(4*j),v=V.readFloatLE(4*j);
    const p=finitePoint(s,swapped?v:u,swapped?u:v,mode);
    if(!p)return null;
    ds.push(Math.hypot(p[0]-X[3*i],p[1]-X[3*i+1],p[2]-X[3*i+2]));
  }
  ds.sort((a,b)=>a-b);
  return [ds.at(-1),ds[ds.length>>1]];
}

function pointUV(face,model,mesh,U,V,stats){
  let fins=0;
  for(const loop of face.loops)for(const co of loop.coedges){
    const e=model.edges.get(co.edge);
    if(!e?.v||e.v.length!==2||e.v.some(k=>k===null))continue;
    const pts=e.v.map(k=>model.vertices.get(k)?.p);
    if(pts.some(p=>!p))continue;
    const pcs=(e.pcurves||[]).filter(pc=>pc.face===face.id);
    for(const pc of pcs){
      const raw=pc.curve;
      const c=raw.type==='trimmed'?raw.basis:raw;
      if(c.type!=='spcurve')continue;
      let exact;
      try{
        const [lo,hi]=G.curveRange(c.c2);
        exact=[G.curvePoint(c.c2,lo),G.curvePoint(c.c2,hi)];
      }catch(e){continue;}
      if(exact.some(x=>!x.every(Number.isFinite)))continue;
      let tested=0;
      for(const p of pts){
        const indices=[];
        const n=mesh.vertexCount;
        for(let i=0;i<n;i++){
          const x=mesh.vertices;
          if(Math.hypot(x[3*i]-p[0],x[3*i+1]-p[1],x[3*i+2]-p[2])<=1e-6)indices.push(i);
        }
        if(!indices.length)continue;
        // A seam can give the same saved XYZ more than once. Check every such row.
        const uv=indices.map(j=>[U.readFloatLE(4*j),V.readFloatLE(4*j)]);
        const shifted=indices.map(j=>[U.readFloatLE(4*((j+1)%n)),V.readFloatLE(4*((j+1)%n))]);
        const swapped=uv.map(([u,v])=>[v,u]);
        const match=(pair,tol)=>exact.some(x=>pair.some(y=>Math.hypot(x[0]-y[0],x[1]-y[1])<=tol));
        inc(stats,'endpointsCompared');
        inc(stats,'endpointsStoredAt1e6',Number(match(uv,1e-6)));
        inc(stats,'endpointsStoredAt1e5',Number(match(uv,1e-5)));
        inc(stats,'endpointsSwappedAt1e6',Number(match(swapped,1e-6)));
        inc(stats,'endpointsShiftedAt1e6',Number(match(shifted,1e-6)));
        tested++;
      }
      fins+=Number(tested>0);
    }
  }
  return fins;
}

const records=[],byCode={},bySurface={};
for(const folder of ['test files new','test files original','test files online']){
  for(const rel of fs.readdirSync(path.join(root,folder),{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
    const bytes=fs.readFileSync(path.join(root,folder,rel)),sha=hash(bytes);
    const work=wanted.get(sha);
    if(!work?.length)continue;
    wanted.delete(sha);
    const map=read(path.join(maps,sha+'.json.gz'));
    const code=map.version, stats=byCode[code]??(byCode[code]={});
    const N=R.brep.model(R.readBrep(bytes).parsed), streams=P.streams(bytes);
    const edgeFaces=new Map(), knownFaces=new Map(), boundaries=new Map();
    for(const f of N.faces){
      const edges=new Set(f.loops.flatMap(l=>l.coedges.map(co=>N.edges.get(co.edge)?.displayId)).filter(Number.isInteger));
      if(!knownFaces.has(f.displayId))knownFaces.set(f.displayId,[]);
      knownFaces.get(f.displayId).push(f);
      boundaries.set(f,edges);
      for(const k of edges){
        if(!edgeFaces.has(k))edgeFaces.set(k,new Set());
        edgeFaces.get(k).add(f);
      }
    }
    const sections=new Map();
    for(const [i,j,a,z,up,vp,last] of work){
      const key=i+':'+j;
      if(!sections.has(key))sections.set(key,[]);
      sections.get(key).push([a,z,up,vp,last]);
    }
    for(const [key,rows] of sections){
      const [i,j]=key.split(':').map(Number),s=map.streams.find(s=>s.id===i);
      if(s.type!=='DisplayLists__ZLB'){inc(stats,'otherFormat',rows.length);continue;}
      const b=Buffer.concat(s.parts[j].chunks.map(([p,q])=>zlib.inflateSync(streams[s.name].subarray(p+8,q))));
      const display=new Map(extractDisplayLists(b,true).faces.map(f=>[f.geometryEnd,f]));
      for(const [a,z,up,vp,last] of rows){
        inc(stats,'displayRecords');
        const f=display.get(z);
        if(!f||f.offset!==a){inc(stats,'withoutSameMesh');continue;}
        const n=f.vertexCount;
        const U=b.subarray(up,up+4*n),V=b.subarray(vp,vp+4*n);
        const labels=[...new Set(f.edgeAnnotations.map(e=>e.id).filter(Boolean))];
        const found=labels.filter(k=>edgeFaces.has(k));
        let owner=null;
        if(found.length>=2){
          let poss=[...edgeFaces.get(found[0])];
          for(const k of found.slice(1))poss=poss.filter(g=>edgeFaces.get(k).has(g));
          if(poss.length===1)owner=poss[0];
        }
        const literal=words.get([sha,i,j,last].join(':'));
        const number=literal?.[7];
        const guesses=new Set(knownFaces.get(number)||[]);
        if(owner)guesses.add(owner);
        inc(stats,'edgeOwner',Number(Boolean(owner)));
        inc(stats,'wholeBoundaryOwner',Number(owner&&labels.length===found.length&&found.length===boundaries.get(owner).size));
        if(owner){
          const st=bySurface[owner.surface.type]??(bySurface[owner.surface.type]={});
          inc(st,'facesWithOwner');
          const count=pointUV(owner,N,f,U,V,st);
          inc(st,'finsCompared',count);
          inc(st,'facesWithComparableFins',Number(count>0));
          inc(stats,'footerNumberAgrees',Number(owner.displayId===number));
        }
        let tested=[];
        for(const g of guesses){
          for(const mode of (g.surface.type==='cone'?['standard','axial']:['standard'])){
            for(const swap of [false,true]){
              const value=errors(g.surface,U,V,f.vertices,n,swap,mode,0);
              if(!value)continue;
              const shifted=errors(g.surface,U,V,f.vertices,n,swap,mode,1);
              tested.push([g.displayId,g.surface.type,g===owner,mode,swap,value,shifted]);
            }
          }
        }
        tested.sort((r,s)=>r[5][0]-s[5][0]);
        if(tested.length){
          inc(stats,'surfaceEvaluated');
          inc(stats,'bestFullFaceWithin1um',Number(tested[0][5][0]<=1e-6));
          inc(stats,'independentOwnerFullFaceWithin1um',Number(tested[0][5][0]<=1e-6&&tested[0][2]));
          inc(stats,'shiftedFullFaceWithin1um',Number(tested[0][6]?.[0]<=1e-6));
        }
        records.push([sha.slice(0,8),i,j,code,a,z,owner?.displayId??null,number??null,tested]);
      }
    }
  }
}
if(wanted.size)throw Error('Missing fixtures: '+wanted.size);
records.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[4]-b[4]);
console.log(JSON.stringify({byCode,bySurface,records},null,2));
