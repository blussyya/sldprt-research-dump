'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader,classes]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_cyclic_cap_paths.py'),root,maps,classes,'-']));
const X=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dot=(a,b)=>a.reduce((v,w,j)=>v+w*b[j],0);
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const dist=(a,b)=>Math.hypot(...sub(a,b));
const norm=(a)=>Math.hypot(...a);
const scale=(a,s)=>a.map(v=>v*s);
const unit=(a)=>scale(a,1/norm(a));
const zaxis=[0,0,1];

function atoms(P){
 const N=new Map(P.nodes.map(n=>[n.index,n])),body=new Map(),mode=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const tag=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(tag))continue;
  const v=n.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(v.length===1)(tag==='ATOM_ID_2001'?body:mode).set(n.values.owner,v[0]);
 }
 return [body,mode];
}

function makeProfile(d,normal){
 const [O]=K.plane;
 const level=dot(O,normal)+d;
 const point=([x,y])=>[x,y,(level-normal[0]*x-normal[1]*y)/normal[2]];
 return K.profile.map(([id,a,b,c])=>({id,a:point(a),b:point(b),c:c?point(c):null,
   radius:c?dist(a,c):null}));
}

function checkEdge(M,e,q,n){
 if(!e?.v||e.v.some(i=>!i))return Infinity;
 const [a,b]=e.v.map(i=>M.vertices.get(i).p);
 const ends=Math.min(Math.max(dist(a,q.a),dist(b,q.b)),Math.max(dist(b,q.a),dist(a,q.b)));
 if(ends>T)return Infinity;
 const C=e.curve;
 if(!q.c)return C.type==='line'?ends:Infinity;
 const want=unit([n[0],n[1],-(n[0]**2+n[1]**2)/n[2]]);
 if(C.type!=='ellipse'||Math.abs(Math.abs(dot(n,C.n))-1)>A||Math.abs(Math.abs(dot(want,C.x))-1)>A)
  return Infinity;
 return Math.max(ends,dist(C.c,q.c),Math.abs(C.r1-q.radius/Math.abs(n[2])),Math.abs(C.r2-q.radius));
}

function onCaps(M,F,Q,n){
 const loops=[];
 for(const f of F){
  if(f.surface.type!=='plane'||Math.abs(Math.abs(dot(f.surface.n,n))-1)>A)continue;
  for(const L of f.loops){
   const W=L.coedges.map(q=>q.edge);
   if(W.length!==Q.length)continue;
   for(const w of [W,[...W].reverse()])for(let k=0;k<w.length;k++){
    const ids=w.slice(k).concat(w.slice(0,k));
    const errors=ids.map((id,j)=>checkEdge(M,M.edges.get(id),Q[j],n));
    if(Math.max(...errors)<=T)
      loops.push({face:f.id,ids,errors,finDirection:w===W?1:-1});
   }
  }
 }
 return loops;
}
const edges=f=>new Set(f.loops.flatMap(l=>l.coedges.map(v=>v.edge)));
function sideScore(f,q){
 const S=f.surface;
 if(q.c){
  if(S.type!=='cylinder'||Math.abs(Math.abs(dot(S.a,zaxis))-1)>A)return Infinity;
  return Math.max(dist(S.p.slice(0,2),q.c.slice(0,2)),Math.abs(S.r-q.radius));
 }
 if(S.type!=='plane'||Math.abs(S.n[2])>A)return Infinity;
 return Math.max(Math.abs(dot(sub(q.a,S.p),S.n)),Math.abs(dot(sub(q.b,S.p),S.n)));
}

let found=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(raw).digest('hex');
  if(h!==K.file||found)continue;
  found=true;
  const all=P.streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  const s=map.streams[K.stream];
  const parts=P.sections(all[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(parts.error)throw Error('partition framing');
  const reports=[],owner118=[];
  for(const [j,b] of parts.out.entries()){
   const history=parts.out[j+1];
   if(b.kind!=='partition'||history?.kind!=='deltas')continue;
   const bytes=Buffer.from(b.body),parsed=X.parse(bytes,true);
   if(parsed.error)throw Error('partition decode');
   const q=delta(Buffer.from(history.body),{bytes,parsed},X,(g,live)=>{
    const V={...parsed,nodes:[...live.values()]};
    const [id,mode]=atoms(V);
    if([...mode.values()].includes(118))owner118.push(g.id);
    if(g.id!==38116)return;
    if(topology(V).errors.length)throw Error('native topology');
    const M=build(V),F=M.faces.filter(f=>mode.get(f.body)===K.owner);
    const Q=makeProfile(-K.depth,K.plane[1]);
    const [cap,...extra]=onCaps(M,F,Q,K.plane[1]);
    if(F.length!==16||!cap||extra.length||cap.face!==465)throw Error('wrong cap witness');
    const sides=Q.map((q,k)=>{
     const hits=F.filter(f=>f.id!==cap.face&&edges(f).has(cap.ids[k]));
     if(hits.length!==1||sideScore(hits[0],q)>T)throw Error('wrong incident side');
     return {key:q.id,face:hits[0].id,errorMetres:sideScore(hits[0],q)};
    });
    if(new Set(sides.map(q=>q.face)).size!==8)throw Error('shared side identity');
    const order=sides.map(v=>v.face), sideMap=new Map(sides.map(v=>[v.key,v.face]));
    const incident=K.triples.map((keys,k)=>{
     const ids=keys.map(v=>sideMap.get(v));
     if(ids.join(',')!==[order[k],order[(k+7)%8],order[(k+1)%8]].join(','))throw Error('neighbor order');
     return [cap.face,...ids];
    });
    const controls=[
     onCaps(M,F,makeProfile(K.depth,K.plane[1]),K.plane[1]).length,
     onCaps(M,F,makeProfile(0,K.plane[1]),K.plane[1]).length,
     onCaps(M,F,makeProfile(-K.depth,zaxis),zaxis).length
    ];
    if(controls.some(Boolean))throw Error('false cap match');
    reports.push({state:g.id,atom:id.get(F[0].body),modifier:K.owner,cap,sides,incident,controls,
                  maxMetres:Math.max(...cap.errors,...sides.map(q=>q.errorMetres))});
   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('history replay failed: '+JSON.stringify(q.error??q.mismatch));
  }
  if(reports.length!==1||owner118.length)throw Error('unexpected owner states');
  console.log(JSON.stringify({scope:reports[0],owner118}));
 }
}
if(!found)throw Error('fixture missing');
