'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const src=path.join(path.resolve(process.argv[2]),'src'),p=fs.readFileSync(process.argv[3]);
const P=require(path.join(src,'parasolid/partition')),N=require(path.join(src,'brep/native'));
const D=require(path.join(src,'display')),G=require(path.join(src,'geom/eval'));
const native=N.build(P.readBody(p).parsed),f=native.faces.find(r=>r.displayId===46&&r.surface.type==='torus');
const one=f.loops.find(l=>l.coedges.length===1).coedges[0],edge=native.edges.get(one.edge);
const local=native.faces.filter(q=>q.loops.some(l=>l.coedges.some(c=>c.edge===edge.id)));
const d=D.parseSLDPRT(p,zlib.inflateRawSync,zlib.inflateSync).faces;
const faces=d.map((x,i)=>{
 const r=x.edgeAnnotations.filter(a=>a.id===edge.displayId),s=new Set();
 for(const a of r)for(const q of a.vertices)s.add(Array.from(x.vertices.slice(3*q,3*q+3)).join(','));
 return {i,faces:d.length,type:x.metadata?.typeTag,offset:x.offset,r:r.length,s};
}).filter(r=>r.s.size>0);
const distance=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const matches=(a,b)=>{
 const one=[...a.s].filter(x=>!b.s.has(x));
 const two=[...b.s].map(x=>x.split(',').map(Number));
 const gaps=one.map(k=>{
  const p=k.split(',').map(Number);
  return Math.min(...two.map(q=>distance(p,q)));
 });
 return [a.i,b.i,a.s.size-one.length,...gaps];
};
const out={nativeFaces:local.map(f=>({id:f.displayId,type:f.surface.type,major:f.surface.R,minor:f.surface.r,
                                      loops:f.loops.map(l=>[l.coedges.length,!!l.vertex])})),source:edge.displayId,
          displayFaces:faces.map(({s,...r})=>({...r,distinct:s.size})),
          matches:faces.flatMap((r,i)=>faces.slice(i+1).map(q=>matches(r,q)))};
console.log(JSON.stringify(out));
