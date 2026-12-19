'use strict';

const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const zlib = require('node:zlib');
const [root, maps, reader, evidence] = process.argv.slice(2).map(x => path.resolve(x));
const P = require(reader+'/src/parasolid/partition');
const X = require(reader+'/src/parasolid/xt');
const {topology} = require(reader+'/src/parasolid/topology');
const {build} = require(reader+'/src/brep/native');
const {dot,sub,cross,norm} = require(reader+'/src/geom/eval');

const T = 1e-9; // Metres, also used for projected trim-box overlap.
const A = 1e-12;
const wanted = new Map();
const out = [];

for (const row of JSON.parse(fs.readFileSync(evidence)).rows) {
 const lengths = row[8].filter(x => x[2]);
 if (!lengths.length) continue;
 if (!wanted.has(row[0])) wanted.set(row[0], []);
 wanted.get(row[0]).push([row[1],row[2],lengths]);
}

function faceRange(M, f, ax) {
 const V = new Set();
 for (const loop of f.loops) {
  if (loop.vertex != null) V.add(loop.vertex);
  for (const it of loop.coedges) {
   for (const i of M.edges.get(it.edge)?.v ?? []) if (i != null) V.add(i);
  }
 }
 const points = [...V].map(i => M.vertices.get(i)?.p).filter(Boolean);
 if (points.length < 3) return null;
 return ax.map(v => {
  let lo=Infinity,hi=-Infinity;
  for (const p of points) {
   const x=dot(p,v);
   lo=Math.min(x,lo); hi=Math.max(x,hi);
  }
  return [lo,hi];
 });
}

function overlaps(first, second) {
 return !!first && !!second && first.every(([a,b],i) =>
   Math.min(b,second[i][1])-Math.max(a,second[i][0]) > T);
}

function signed(p,f) {
 return f.sameSense ? p : p.map(v => -v);
}

function search(M, value) {
 const bodies = Map.groupBy(M.faces.filter(x => x.body && x.surface), x => x.body);
 let examinedBody=0, cappedBody=0;
 const series = [value,value-1e-6,value+1e-6];
 const results = series.map(() => ({plane:0,cylinder:0,bothBody:0}));
 for (const faces of bodies.values()) {
  const planes = faces.filter(x => x.surface.type==='plane');
  const cylinders = faces.filter(x => x.surface.type==='cylinder');
  if (planes.length>512 || cylinders.length>512) { cappedBody++; continue; }
  examinedBody++;
  const pairs = series.map(() => ({plane:0,cylinder:0}));
  for (const [i,first] of planes.entries()) {
   const base = first.surface;
   const d = signed(base.n,first);
   const axes = [base.x,cross(base.n,base.x)];
   let box;
   for (let j=i+1;j<planes.length;j++) {
    const second=planes[j], other=second.surface;
    if (dot(d,signed(other.n,second)) > -1 + A) continue;
    const dist = Math.abs(dot(d,sub(base.p,other.p)));
    const matches=series.map(x => Math.abs(dist-x)<=T);
    if (!matches.some(Boolean)) continue;
    if (box===undefined) box=faceRange(M,first,axes);
    if (!overlaps(box,faceRange(M,second,axes))) continue;
    for (let k=0;k<series.length;k++) pairs[k].plane+=Number(matches[k]);
   }
  }
  for (const [i,first] of cylinders.entries()) {
   const base=first.surface;
   for (let j=i+1;j<cylinders.length;j++) {
    const second=cylinders[j], other=second.surface;
    if (first.sameSense===second.sameSense||Math.abs(dot(base.a,other.a))<1-A||
        norm(cross(sub(base.p,other.p),base.a))>T) continue;
    const dist=Math.abs(base.r-other.r);
    for (let k=0;k<series.length;k++) pairs[k].cylinder+=Number(Math.abs(dist-series[k])<=T);
   }
  }
  for (let k=0;k<series.length;k++) {
   results[k].plane+=pairs[k].plane;
   results[k].cylinder+=pairs[k].cylinder;
   results[k].bothBody+=Number(pairs[k].plane>0&&pairs[k].cylinder>0);
  }
 }
 return {examinedBody,cappedBody,results};
}

for (const file of fs.readdirSync(root,{recursive:true}).sort()) {
 if (!/\.sldprt$/i.test(file)) continue;
 const raw=fs.readFileSync(path.join(root,file));
 const sha=crypto.createHash('sha256').update(raw).digest('hex');
 if (!wanted.has(sha)) continue;
 const rows=wanted.get(sha);
 wanted.delete(sha);
 const ix=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,sha+'.json.gz'))));
 const data=P.streams(raw);
 for (const [i,code,lengths] of rows) {
  const n=ix.streams[i].name;
  const config=data[n];
  const partition=data[n+'-Partition'];
  if (!config || !partition) {
   out.push({sha,i,code,skip:'no same-configuration partition'});
   continue;
  }
  const first=P.sections(partition,0).out.find(x=>x.kind==='partition');
  if (!first) {
   out.push({sha,i,code,skip:'no primary partition'});
   continue;
  }
  try {
   const native=X.parse(Buffer.from(first.body),true);
   if (native.error||topology(native).errors.length) {
    out.push({sha,i,code,skip:'primary native topology'});
    continue;
   }
   const M=build(native);
   for (const [,offset] of lengths) {
    const value=Buffer.from(config).readDoubleLE(offset);
    if (!(value>0)) {
     out.push({sha,i,code,offset,skip:'nonpositive candidate'});
     continue;
    }
    out.push({sha,i,code,offset,...search(M,value)});
   }
  } catch (_) {
   out.push({sha,i,code,skip:'primary native reader'});
  }
 }
}
if (wanted.size) throw Error('Missing fixture hashes: '+wanted.size);
out.sort((a,b)=>a.sha.localeCompare(b.sha)||a.i-b.i||(a.offset??0)-(b.offset??0));
console.log(JSON.stringify(out));
