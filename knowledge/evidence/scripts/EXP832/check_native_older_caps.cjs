'use strict';

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_older_clipped_profiles.py'),root,maps,'-']));
const X=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const norm=(a)=>Math.hypot(...a);
const distance=(a,b)=>norm(sub(a,b));
const yz=(v)=>[v[1],v[2]];
const tau=2*Math.PI;
const angleWrap=(a)=>((a+Math.PI)%tau+tau)%tau-Math.PI;
const basis=e=>{let c=e.curve;while(c?.type==='trimmed')c=c.basis;return c;};
const E=new Map([[11391,[434,123,[[374,4,0,2],[371,4,0,2]]]],
                 [11285,[455,124,[[759,3,1,2],[780,3,1,2],[374,1,1,1],[371,1,1,1]]]]]);

function attrs(V){
 const N=new Map(V.nodes.map(q=>[q.index,q])),a=new Map(),f=new Map();
 for(const q of V.nodes){
  if(q.type!==81)continue;
  const name=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  if(name!=='ATOM_ID_2001'&&name!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const w=q.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(w.length===1)(name==='ATOM_ID_2001'?a:f).set(q.values.owner,w[0]);
 }
 return [a,f];
}

function compareEdge(M,id,shape,level,shift){
 const e=M.edges.get(id),C=basis(e);
 const W=(e.v??[]).map(k=>M.vertices.get(k)?.p);
 if(W.length!==2||W.some(v=>!v))return null;
 const candidates=[];
 for(const [key,u,v,c] of shape){
  const U=[u[1]+shift[0],u[2]+shift[1]],V=[v[1]+shift[0],v[2]+shift[1]];
  let frac,err;
  if(c){
   if(C.type!=='circle'||Math.abs(Math.abs(C.n[0])-1)>A)continue;
   const H=[c[1]+shift[0],c[2]+shift[1]],r=distance(U,H);
   const a=w=>Math.atan2(w[1]-H[1],w[0]-H[0]),a0=a(U),width=angleWrap(a(V)-a0);
   if(Math.abs(width)<=A)continue;
   frac=W.map(w=>angleWrap(a(yz(w))-a0)/width);
   err=Math.max(distance(yz(C.c),H),Math.abs(C.c[0]-level),Math.abs(C.r-r),
                ...W.map(w=>Math.abs(distance(yz(w),H)-r)));
  }else{
   if(C.type!=='line')continue;
   const D=sub(V,U),N=norm(D);
   err=Math.max(...W.map(w=>{const Y=sub(yz(w),U);return Math.abs(D[0]*Y[1]-D[1]*Y[0])/N;}));
   frac=W.map(w=>dot(D,sub(yz(w),U))/(N*N));
  }
  err=Math.max(err,...W.map(w=>Math.abs(w[0]-level)));
  if(err<=T)candidates.push({key,frac,maxMetres:err,finite:frac.every(v=>v>=-A&&v<=1+A)});
 }
 if(candidates.length>1)throw Error('ambiguous projected cap edge');
 return candidates[0]??null;
}

function measure(V,g,expect){
 if(topology(V).errors.length)throw Error('native topology');
 const M=build(V),[atoms,mod]=attrs(V),[owner,atom,wanted]=expect;
 const all=M.faces.filter(q=>atoms.get(q.body)===atom&&mod.get(q.body)===owner);
 if(!all.length)throw Error('native owner missing');
 const C=K.cases.find(q=>q.extrude===owner),base=K.cases.find(q=>q.sketch===261);
 if(base.origin[0]!==0||C.origin[0]!== (owner===434?0:base.depth/2))throw Error('wrong sketch plane');
 const half=base.depth/2;
 const caps=all.filter(q=>q.surface.type==='plane'&&Math.abs(Math.abs(q.surface.n[0])-1)<=A&&
                           Math.abs(Math.abs(q.surface.p[0])-half)<=T);
 if(caps.length!==wanted.length)throw Error('unexpected cap count');
 const rows=[];
 for(const [face,n,ext,unknown] of wanted){
  const f=caps.find(q=>q.id===face);
  if(f?.loops.length!==1)throw Error('wrong cap');
  const L=f.loops[0].coedges.map(q=>q.edge),level=Math.sign(f.surface.p[0])*half;
  const compared=L.map(edge=>({edge,hit:compareEdge(M,edge,C.shape,level,[0,0])}));
  const finite=compared.filter(q=>q.hit?.finite).length,extensions=compared.filter(q=>q.hit&&!q.hit.finite).length;
  if(finite!==n||extensions!==ext||L.length!==n+ext+unknown)
   throw Error('unexpected profile clip at '+face);
  const shifted=L.filter(edge=>compareEdge(M,edge,C.shape,level,[1e-6,3e-6])!==null).length;
  const wrongLevel=L.filter(edge=>compareEdge(M,edge,C.shape,2*level,[0,0])!==null).length;
  if(shifted||wrongLevel)throw Error('shifted source or depth fit');
  rows.push({face,sign:Math.sign(level),finite,extensions,unassigned:unknown,edges:compared,shifted,wrongLevel});
 }
 return {state:g.id,owner,atom,caps:rows};
}

let seen=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(seen||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(b).digest('hex');
  if(h!==K.file)continue;
  seen=true;
  const s=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[K.stream];
  const F=P.streams(b),sections=P.sections(F[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0),out=[];
  if(sections.error)throw Error('partition framing');
  for(const [j,part] of sections.out.entries()){
   const next=sections.out[j+1];
   if(part.kind!=='partition'||next?.kind!=='deltas')continue;
   const bytes=Buffer.from(part.body),parsed=X.parse(bytes,true);
   if(parsed.error)throw Error('partition parse');
   const q=delta(Buffer.from(next.body),{bytes,parsed},X,(g,live)=>{
    if(E.has(g.id))out.push(measure({...parsed,nodes:[...live.values()]},g,E.get(g.id)));
   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native replay '+JSON.stringify(q.error??q.mismatch));
  }
  if(out.length!==E.size||new Set(out.map(o=>o.state)).size!==E.size)throw Error('missing target states');
  const caps=out.flatMap(q=>q.caps),keys=caps.flatMap(q=>q.edges).filter(q=>q.hit);
  console.log(JSON.stringify({states:out,finite:caps.reduce((n,q)=>n+q.finite,0),
    extensions:caps.reduce((n,q)=>n+q.extensions,0),unassigned:caps.reduce((n,q)=>n+q.unassigned,0),
    maxMetres:Math.max(...keys.map(q=>q.hit.maxMetres))}));
 }
}
if(!seen)throw Error('missing fixture');
