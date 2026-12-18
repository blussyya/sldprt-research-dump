'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,args]=process.argv.slice(2).map(x=>p.resolve(x));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval'));
const {dot,cross,norm,add,dist}=G,T=1e-9,A=1e-11;
const S=JSON.parse(fs.readFileSync(args)).filter(q=>q.hasRectangle),sha=S[0].file;
assert(S.every(q=>q.file===sha&&q.version===7000));
const source=fs.readdirSync(root,{recursive:true}).filter(x=>/\.sldprt$/i.test(x)).map(x=>p.join(root,x))
 .find(x=>createHash('sha256').update(fs.readFileSync(x)).digest('hex')===sha);
const streams=P.streams(fs.readFileSync(source),codec);
const m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));

function attrs(r){
 const N=new Map(r.nodes.map(n=>[n.index,n])),attrs={};
 for(const n of r.nodes.filter(n=>n.type===81&&N.get(n.values.owner)?.type===12)){
  const name=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(name))continue;
  const values=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(values.length===1)(attrs[n.values.owner]??={})[name]=values[0];
 }
 return attrs;
}

const out=[];
for(const key of [...new Set(S.map(q=>q.stream))]){
 const b=Buffer.from(streams[m.streams[key].name]);
 const Q=S.filter(q=>q.stream===key).map(q=>{
  const a=q.first;
  assert(b[a-1]===1&&b[q.second-1]===1&&b.subarray(a,a+104).equals(b.subarray(q.second,q.second+104)));
  const v=Array.from({length:13},(_,j)=>b.readDoubleLE(a+8*j));
  assert(v[12]===1);
  const rows=[0,3,6].map(i=>v.slice(i,i+3)),f={a,rows,cols:rows[0].map((_,i)=>rows.map(r=>r[i])),v:v.slice(9,12)};
  return {q,f,origin:f.rows.map(r=>-dot(r,f.v)),allShift:f.cols[2].map(v=>v*1e-6),
   stats:{file:sha,stream:key,atom:q.atom,owner:q.owner,at:f.a,width:104,states:0,ownStates:0,
          matchingOrigins:[],matchingOwnOrigins:[],planesMeetingAtOrigin:[],shiftControl:0,
          nearestUnshifted:null}};
 });
 const nativeKey=m.streams[key].name.replace(/ResolvedFeatures$/,'Partition');
 const blocks=P.sections(streams[nativeKey],0).out;
 function inspect(x,k,state){
  const M=build(x),by=new Map(),labels=attrs(x);
  for(const f of M.faces){
   if(!by.has(f.body))by.set(f.body,{vertices:new Map(),faces:[]});
   const B=by.get(f.body);
   B.faces.push(f);
   for(const loop of f.loops)for(const coedge of loop.coedges){
    for(const i of M.edges.get(coedge.edge).v??[])B.vertices.set(i,M.vertices.get(i).p);
   }
  }
  for(const z of Q){
   const {q,f,origin,allShift,stats}=z;
   stats.states++;
   if(Object.values(labels).some(r=>r.ATOM_ID_2001===q.atom&&r.LAST_BODY_MODIFYING_FEATURE_ID===q.owner))stats.ownStates++;
   for(const [id,B]of by){
    const L=labels[id]??{},atom=L.ATOM_ID_2001??null,owner=L.LAST_BODY_MODIFYING_FEATURE_ID??null;
    const j=[k,state,id,atom,owner],single=[];
    for(const [v,pt]of B.vertices){
     const e=dist(pt,origin),ext=dist(pt,add(origin,allShift));
     if(stats.nearestUnshifted===null||e<stats.nearestUnshifted[0])stats.nearestUnshifted=[e,...j,v];
     if(ext<=T)stats.shiftControl++;
     if(e>T)continue;
     const hit=[...j,v,e];
     stats.matchingOrigins.push(hit);
     if(atom===q.atom&&owner===q.owner)stats.matchingOwnOrigins.push(hit);
     single.push(v);
    }
    if(!single.length)continue;
    const choices=f.cols.map(n=>B.faces.filter(r=>r.surface.type==='plane'&&norm(cross(n,r.surface.n))<=A
     &&Math.abs(dot(n,r.surface.p)-dot(n,origin))<=T&&r.loops.some(T=>T.coedges.some(e=>
       (M.edges.get(e.edge).v??[]).some(v=>single.includes(v))))).map(r=>r.id));
    if(choices.every(a=>a.length))stats.planesMeetingAtOrigin.push([...j,single,choices]);
   }
  }
 }
 for(const [i,s]of blocks.entries()){
  if(s.kind!=='partition')continue;
  const raw=Buffer.from(s.body),x=XT.parse(raw,true);
  inspect(x,i,'head');
  if(blocks[i+1]?.kind!=='deltas')continue;
  const d=delta(Buffer.from(blocks[i+1].body),{bytes:raw,parsed:x},XT,(g,L)=>inspect({...x,nodes:[...L.values()]},i,g.id));
  assert(!d.error);
 }
 out.push(...Q.map(z=>z.stats));
}
console.log(JSON.stringify(out,null,1));
