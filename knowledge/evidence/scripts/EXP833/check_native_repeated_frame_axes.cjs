'use strict';

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_repeated_legacy_frames.py'),root,maps,'original','-']));
const X=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const add=(a,b)=>a.map((v,j)=>v+b[j]);
const mul=(a,t)=>a.map(v=>v*t);
const norm=(a)=>Math.hypot(...a);
const R=new Map([[411,[9121,9124,9241]],[928,[6241,6255]],[1455,[6449,6465]],[935,[6826,6844,9824]]]);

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

function cross(V,M,q){
 const [atoms,mod]=attrs(V),[O,P,Q,F,...others]=q.world,U=mul(sub(P,O),1/norm(sub(P,O)));
 const len=q.length,r=q.radius;
 const dline=(v,o,a)=>{const w=sub(v,o);return norm(sub(w,mul(a,dot(w,a))));};
 const control=mul(q.normal,1e-6);
 const surfaceMatches=(o,radius)=>M.faces.filter(f=>{
  const S=f.surface;
  return S.type==='cylinder'&&Math.abs(S.r-radius)<=T&&Math.abs(Math.abs(dot(S.a,U))-1)<=A&&dline(S.p,o,U)<=T;
 });
 const H=surfaceMatches(O,r);
 const misses=[surfaceMatches(add(O,control),r).length,surfaceMatches(O,r+1e-6).length];
 if(misses.some(Boolean))throw Error('shifted support matched');
 const [first,...ids]=R.get(q.owner);
 if(H.length!==ids.length||H.some(f=>!ids.includes(f.id)))throw Error('wrong cylindrical support family');
 const anchor=[],extra=[];
 let axialPointError=0,widthError=0;
 for(const f of H){
  const S=f.surface,C=[...new Set(f.loops.flatMap(L=>L.coedges.map(v=>v.edge)))];
  const rings=[];
  for(const i of C){
   const e=M.edges.get(i),c=e.curve;
   if(c.type!=='circle'||Math.abs(c.r-r)>T||Math.abs(Math.abs(dot(c.n,U))-1)>A||dline(c.c,O,U)>T)
    continue;
   const s=dot(sub(c.c,O),U);
   rings.push([i,s,s/len]);
   if(norm(sub(c.c,O))<=T){
    if(i!==first)throw Error('duplicate origin ring');
    anchor.push([i,f.id,norm(sub(c.c,O)),Math.abs(c.r-r)]);
   }
  }
  if(rings.length!==2)throw Error('two end rings expected');
  const pe=Math.max(...[O,P,...others].map(v=>dline(v,S.p,S.a)));
  const we=Math.max(Math.abs(dline(Q,S.p,S.a)-r),Math.abs(dline(F,S.p,S.a)-r),Math.abs(S.r-r));
  if(pe>T||we>T||Math.abs(dot(S.a,q.normal))>A)throw Error('source profile mismatches cylinder');
  axialPointError=Math.max(axialPointError,pe);
  widthError=Math.max(widthError,we);
  rings.sort((a,b)=>a[1]-b[1]);
  extra.push({face:f.id,atom:atoms.get(f.body),modifier:mod.get(f.body),rings,nonCircleTrimEdges:C.length-2});
 }
 if(anchor.length!==1)throw Error('missing unique source origin ring');
 const spans=extra.map(q=>q.rings.map(v=>v[1])).sort((a,b)=>a[0]-b[0]);
 if(q.owner===935){
  if(!(Math.abs(spans[0][0])<=T&&Math.abs(spans[0][1]-spans[1][0])<=T&&Math.abs(spans[1][1]-len)<=T&&
       new Set(extra.map(q=>q.atom)).size===2))throw Error('source span failed to partition across bodies');
 } else if(Math.abs(spans[0][0])>T||!(spans[0][1]<len-T))throw Error('clipped anchor span not found');
 if(q.owner===411&&!(spans[1][0]>len))throw Error('collinear copy must lie beyond source');
 const matchingVertices=[...M.vertices.values()].filter(v=>q.world.some(w=>norm(sub(v.p,w))<=T)).length;
 if(matchingVertices)throw Error('profile control coincides with native boundary vertex');
 return {sketch:q.owner,maxMetres:Math.max(axialPointError,widthError,anchor[0][2],anchor[0][3]),
         sourceLengthMetres:len,sourceRadiusMetres:r,axisPointCount:4,radialPointCount:2,
         originRing:anchor[0],surfaces:extra,shiftedSupportMatches:misses,matchingVertices};
}

let found=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(found||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(b).digest('hex');
  if(h!==K.file)continue;
  found=true;
  const stream=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[K.stream];
  const files=P.streams(b),parts=P.sections(files[stream.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(parts.error)throw Error('partition framing');
  const rows=[];
  for(const [j,s] of parts.out.entries()){
   const d=parts.out[j+1];
   if(s.kind!=='partition'||d?.kind!=='deltas')continue;
   const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
   if(parsed.error)throw Error('partition parse');
   const q=delta(Buffer.from(d.body),{bytes,parsed},X,(g,live)=>{
    if(g.id!==10615)return;
    const V={...parsed,nodes:[...live.values()]};
    if(topology(V).errors.length)throw Error('native topology');
    const M=build(V);
    rows.push(...K.cases.map(q=>cross(V,M,q)));
   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native replay '+JSON.stringify(q.error??q.mismatch));
  }
  if(rows.length!==4||new Set(rows.map(r=>r.sketch)).size!==4)throw Error('missing native witness rows');
  console.log(JSON.stringify({state:10615,rows,maxMetres:Math.max(...rows.map(q=>q.maxMetres))}));
 }
}
if(!found)throw Error('missing fixture');
