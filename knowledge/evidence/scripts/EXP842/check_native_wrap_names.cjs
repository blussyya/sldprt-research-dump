'use strict';

// EXP-842. Join every archive name to the two native trim edges and their wall.

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process');
const Q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_wrap_edge_keys.py'),root,maps,'-']));
const K={[Q.file.slice(0,8)]:[Q.stream,Q.owner]};
const byKey=new Map(Q.edges.map(x=>[x.key,x.row]));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const G=require(p.join(reader,'src/geom/eval'));
const {edgePath}=require(p.join(reader,'src/brep/volume'));
const dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const scale=(a,t)=>a.map(v=>v*t);
const dist=(a,b)=>Math.hypot(...sub(a,b));
const around=(a,b,t)=>Math.abs(a-b)<=t;
const axis=(a,b)=>around(Math.abs(dot(a,b)),1,A);
const edgeIds=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
const planeDistance=(S,Q)=>Math.abs(dot(sub(Q,S.p),S.n));
const samePlane=(S,Q)=>axis(S.n,Q.n)&&planeDistance(S,Q.p)<=T;
const curve=e=>{let C=e.curve;while(C?.type==='trimmed')C=C.basis;return C;};
const surface=f=>JSON.stringify(f.surface);

function attrs(V){
 const N=new Map(V.nodes.map(q=>[q.index,q])),a=new Map(),f=new Map();
 for(const q of V.nodes){
  if(q.type!==81)continue;
  const key=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  if(key!=='ATOM_ID_2001'&&key!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const value=q.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(value.length===1)(key==='ATOM_ID_2001'?a:f).set(q.values.owner,value[0]);
 }
 return [a,f];
}

function snapshot(V,g){
 if(topology(V).errors.length)throw Error('native topology at '+g.id);
 const M=build(V),[a,f]=attrs(V);
 return {M,a,f,to:g.to,nodes:V.nodes};
}

function scoped(s,feature,id){
 const ids=[...s.a].filter(([k,v])=>v===id&&s.f.get(k)===feature);
 if(ids.length!==1)throw Error('wrong native owner '+feature);
 const [b]=ids[0],faces=s.M.faces.filter(v=>v.body===b);
 const edges=new Map();
 for(const f of faces)for(const j of edgeIds(f)){
  if(!edges.has(j))edges.set(j,[]);
  edges.get(j).push(f);
 }
 return {...s,faces,edges,body:b};
}

const rows=[],seen=new Set();
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(bytes).digest('hex'),k=h.slice(0,8);
  if(!K[k]||seen.has(k))continue;
  seen.add(k);
  const [stream,feature]=K[k],n=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[stream].name;
  const S=P.streams(bytes);

  const part=P.sections(S[n.replace(/-ResolvedFeatures$/,'-Partition')],0),keep=[],priors=new Map(),out=[];
  function now(V,g) {
   const [at,f]=attrs(V);
   const body=[...f].filter(([,j])=>j===feature);
   const incoming=priors.get(g.id);
   if(!body.length&&!incoming)return;
   const X=snapshot(V,g);
   for(const [b] of body){
    const s=scoped(X,feature,at.get(b));
    keep.push({scope:s,id:g.id,body:b,atom:at.get(b),to:g.to,feature});
    if(g.to)priors.set(g.to,X);
   }
   if(incoming)priors.set(g.id,X);
  }
  for(const [j,sec] of part.out.entries()){
   if(sec.kind!=='partition')continue;
   const b=Buffer.from(sec.body),parsed=XT.parse(b,true);
   if(parsed.error)throw Error(parsed.error);
   const next=part.out[j+1],id='final:'+j;
   now(parsed,{id,to:null});
   if(next?.kind!=='deltas')continue;
   const res=delta(Buffer.from(next.body),{bytes:b,parsed},XT,(g,live)=>{
    const V={...parsed,nodes:[...live.values()]};
    if(g.prev===0&&g.header[4]===0&&keep.some(t=>t.id===id)){
      for(const t of keep.filter(t=>t.id===id))t.to=g.id;
      priors.set(g.id,1);
    }
    now(V,g);
   });
   if(res.error||Object.keys(res.mismatch??{}).length)throw Error(JSON.stringify(res.error??res.mismatch));
  }
  for(const a of keep){
   const X=priors.get(a.to),A=a.scope;
   if(!X||!X.a.has(a.body)){out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,missingPrevious:true});continue;}
   const owner=X.f.get(a.body);
   if(!owner){out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,missingOwner:true});continue;}
   const B=scoped(X,owner,X.a.get(a.body));
   const old=new Set(B.faces.map(surface)),newFaces=A.faces.filter(v=>!old.has(surface(v)));
   const names=Object.fromEntries([...new Set(newFaces.map(v=>v.surface.type))].map(t=>[t,newFaces.filter(v=>v.surface.type===t).length]));
   const caps=newFaces.filter(v=>v.surface.type==='cylinder'),walls=newFaces.filter(v=>v.surface.type!=='cylinder');
   const S0=caps[0].surface,P0=S0.p,n=S0.a,R=S0.r,d0=Q.depth;
   const hasCap=new Set(caps.map(v=>v.id));
   const coax=v=>v.type==='cylinder'&&axis(v.a,n)&&G.norm(G.cross(G.sub(v.p,P0),n))<=T;
   const candidates=B.faces.filter(v=>coax(v.surface)).map(v=>({id:v.id,r:v.surface.r}));
   const src=candidates.filter(v=>around(Math.abs(v.r-R),d0,T));
   const rs=[...new Set(src.map(v=>v.r))];
   if(rs.length!==1)throw Error('root radius '+JSON.stringify({candidates,R}));
   const [r]=rs,lift=p=>{
    const D=G.sub(p,P0),T0=G.mul(n,G.dot(D,n));
    return G.add(P0,G.add(T0,G.mul(G.sub(D,T0),R/r)));
   };
   const root=f=>coax(f.surface)&&around(f.surface.r,r,T);
   const edgeKey=new Map(),faceKey=new Map();
   const byNode=new Map(A.nodes.map(n=>[n.index,n]));
   for(const q of A.nodes){
    if(q.type!==81)continue;
    const tag=byNode.get(byNode.get(q.values.definition)?.values?.identifier)?.values?.string;
    if(tag!=='EDGE_PERM_ID_2001'&&tag!=='FACE_ID_2001')continue;
    const holder=byNode.get(q.values.owner);
    if(!holder?.values?.node_id)continue;
    const V=q.values.fields.map(j=>{const n=byNode.get(j);return [n?.name,n?.values?.values??null];});
    const t=tag==='EDGE_PERM_ID_2001'?edgeKey:faceKey;
    if(holder.type!==16&&tag==='EDGE_PERM_ID_2001')continue;
    if(holder.values.owner!==A.body&&tag==='EDGE_PERM_ID_2001')continue;
    if(tag==='FACE_ID_2001'&&(holder.type!==14||
       (byNode.get(holder.values.shell)?.values.body??byNode.get(holder.values.front_shell)?.values.body)!==A.body))continue;
    if(t.has(holder.values.node_id))throw Error('duplicate scoped permanent attribute');
    t.set(holder.values.node_id,V);

   }
   function nearest(c,t0,t1,p,n=48){
    const lo=Math.min(t0,t1),hi=Math.max(t0,t1),d=t=>G.dist(G.curvePoint(c,t),p);
    let best={j:0,e:d(lo)};
    for(let j=1;j<=n;j++){
     const e=d(lo+(hi-lo)*j/n);
     if(e<best.e)best={j,e};
    }
    let a=lo+Math.max(0,best.j-1)*(hi-lo)/n,b=lo+Math.min(n,best.j+1)*(hi-lo)/n;
    const g=(Math.sqrt(5)-1)/2;
    let x=b-(b-a)*g,y=a+(b-a)*g,m=d(x),w=d(y);
    for(let k=0;k<50;k++){
     if(m<w){b=y;y=x;w=m;x=b-(b-a)*g;m=d(x);}
     else{a=x;x=y;m=w;y=a+(b-a)*g;w=d(y);}
    }
    return Math.min(best.e,m,w);
   }
   const lower=p=>{
    const D=G.sub(p,P0),T0=G.mul(n,G.dot(D,n));
    return G.add(P0,G.add(T0,G.mul(G.sub(D,T0),r/R)));
   };
   const observations=[],capKeys=new Map();
   const tuple=(table,id,tag)=>{
    const w=table.get(id)?.[2]?.[1];
    if(w?.length!==5||w[0]!==tag||w[1]!==Q.owner||w[2]!==Q.stamp||w[3]!==0||!byKey.has(w[4]))
     throw Error('missing exact native name for '+id);
    return w[4];
   };
   for(const f of walls){
    const E=[...edgeIds(f)],outer=[],inner=[];
    for(const j of E){
     const other=A.edges.get(j).filter(v=>v.id!==f.id);
     if(other.some(v=>hasCap.has(v.id)))outer.push(j);
     if(other.some(root))inner.push(j);
    }
    if(outer.length!==1||inner.length!==1)throw Error('wrong cap/root edge pair');
    const [u,v]=[A.M.edges.get(inner[0]),A.M.edges.get(outer[0])];
    if(!u.v||!v.v||u.v.length!==2||v.v.length!==2)throw Error('missing radial limit vertices');
    const key=tuple(edgeKey,u.id,31);
    if(tuple(edgeKey,v.id,31)!==key||tuple(faceKey,f.id,74)!==key||capKeys.has(v.id))throw Error('wrong native name join');
    capKeys.set(v.id,key);

    const a=u.v.map(j=>A.M.vertices.get(j).p),b=v.v.map(j=>A.M.vertices.get(j).p);
    const endpoint=[0,1].map(k=>Math.max(G.dist(lift(a[0]),b[k]),G.dist(lift(a[1]),b[1-k])));
    let error=null, reversed=null,types=null,nearestMetres=null,repeatMetres=null;
    try{
     const L=edgePath(u,A.M.vertices),H=edgePath(v,A.M.vertices);
     types=[L.c.type,H.c.type];
     const samples=[...Array(33)].map((_,j)=>j/32);
     const evals=[L,H].map(P=>samples.map(t=>G.curvePoint(P.c,P.t0+t*(P.t1-P.t0))));
     const e=[evals[1],[...evals[1]].reverse()].map(h=>Math.max(...evals[0].map((x,j)=>G.dist(lift(x),h[j]))));
     reversed=e[1]<e[0];
     error=Math.min(...e);
     nearestMetres=[Math.max(...evals[0].map(p=>nearest(H.c,H.t0,H.t1,lift(p)))),
                    Math.max(...evals[1].map(p=>nearest(L.c,L.t0,L.t1,lower(p))))];
     repeatMetres=[Math.max(...evals[0].map(p=>nearest(H.c,H.t0,H.t1,lift(p),96))),
                   Math.max(...evals[1].map(p=>nearest(L.c,L.t0,L.t1,lower(p),96)))];
    }catch(q){throw Error('curve comparison '+f.id+': '+q.message);}
    const endpointError=Math.min(...endpoint);
    if(endpointError>T||Math.abs(nearestMetres[0]-repeatMetres[0])>1e-11||
       Math.abs(nearestMetres[1]-repeatMetres[1])>1e-11)throw Error('unverified radial fit or sample resolution');
    observations.push({key,row:byKey.get(key),face:f.id,type:f.surface.type,cap:v.id,root:u.id,
                       endpointError,matchedParameterMetres:error,reversed,types,nearestMetres,repeatMetres});
   }
   const loops=caps.flatMap(f=>f.loops.map(L=>{
    const keys=L.coedges.map(c=>capKeys.get(c.edge));
    if(keys.some(k=>!k))throw Error('unnamed cap edge');
    const order=keys.map(k=>byKey.get(k)),n=order.length,a0=Math.min(...order);
    const affine=Array.from({length:n},(_,j)=>a0+j);
    const cycle=(x)=>x.some((_,j)=>x.every((v,k)=>x[(j+k)%n]===affine[k]));
    return {cap:f.id,keys,order,contiguous:Math.max(...order)-a0+1===n,
            forward:cycle(order),reverse:cycle([...order].reverse())};
   }));
   const N=new Map(B.nodes.map(n=>[n.index,n]));
   const beforeIDs=B.nodes.filter(n=>n.type===81).flatMap(q=>{
    const name=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
    if(name!=='EDGE_PERM_ID_2001'&&name!=='FACE_ID_2001')return [];
    const v=N.get(q.values.fields[2])?.values?.values;
    return v?.length===5&&v[1]===Q.owner&&v[2]===Q.stamp&&byKey.has(v[4])?[v[4]]:[];
   });
   if(observations.length!==Q.edges.length||new Set(observations.map(q=>q.key)).size!==Q.edges.length||
      loops.length!==14||caps.length!==10||loops.flatMap(x=>x.keys).length!==Q.edges.length||
      loops.some(q=>!q.contiguous)||loops.filter(q=>q.forward).length!==12||loops.filter(q=>q.reverse).length!==2||
      a.id!==23398||a.to!==23399||a.atom!==103||owner!==88||beforeIDs.length||
      !around(R,r-Q.depth,T))throw Error('mismatched owning wrap or named edge count');
   out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,priorAtom:X.a.get(a.body),priorFeature:owner,
             faces:A.faces.length,before:B.faces.length,newFaces:names,capRadius:R,rootRadius:r,
             priorKeys:beforeIDs.length,loops,observations:observations.sort((a,b)=>a.row-b.row)});
  }
  if(out.length!==1)throw Error('missing one owning wrap');
  rows.push({file:k,feature,stream,depth:Q.depth,states:out});
 }
}
function normAxis(v,a){return Math.hypot(v[1]*a[2]-v[2]*a[1],v[2]*a[0]-v[0]*a[2],v[0]*a[1]-v[1]*a[0]);}
if(seen.size!==1)throw Error('missing fixture');
console.log(JSON.stringify(rows));
