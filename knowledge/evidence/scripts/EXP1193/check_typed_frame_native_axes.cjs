'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,proof]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync},eps=1e-9;
const tests=['raw','negativeRaw','rotated','negativeRotated','transposed','negativeTransposed','shifted','rowAxis'];
const W=new Map(),counts={},out=[];
const count=(t,k,n=1)=>{const g=counts[t]??={};g[k]=(g[k]??0)+n;};
for(const row of JSON.parse(fs.readFileSync(proof)).rows){
 const [h,i,c,a,z,kind,how,size,owner,oblique]=row;
 if(!W.has(h))W.set(h,new Map());
 const q=W.get(h);
 if(!q.has(i))q.set(i,[]);
 q.get(i).push({h,i,c,a,z,kind,how,size,owner,oblique});
}

function query(Q,b){
 const arr=q=>[0,8,16].map(x=>b.readDoubleLE(q+x)),p=Q.z-113,t=arr(Q.z-41),R=[arr(p),arr(p+24),arr(p+48)];
 const T=R.map((_,i)=>R.map(a=>a[i]));
 const a=R.map(v=>G.dot(v,t)),b0=T.map(v=>G.dot(v,t)),o=G.mul(a,-1);
 return {...Q,radius:Q.kind==='diameter'?Q.size/2:Q.size,
  tests:[t,G.mul(t,-1),a,o,b0,G.mul(b0,-1),G.add(o,G.mul(T[0],1e-6)),o]
    .map((p,i)=>[p,G.unit(i===7?R[2]:T[2])])};
}

function supports(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),S=[];
 for(const e of nodes){
  if(e.type===14){
   const s=N.get(e.values.surface);
   if(s?.name!=='CYLINDER')continue;
   const {pvec,axis,radius}=s.values;
   if(!pvec||!axis||!(radius>0))continue;
   S.push(['cylinder',e.values.node_id??e.index,pvec,G.unit(axis),radius]);
  }else if(e.type===16){
   let s=N.get(e.values.curve),seen=0;
   while(s?.name==='TRIMMED_CURVE'&&seen++<4)s=N.get(s.values.basis_curve);
   if(s?.name!=='CIRCLE')continue;
   const {centre,normal,radius}=s.values;
   if(!centre||!normal||!(radius>0))continue;
   S.push(['circle',e.values.node_id??e.index,centre,G.unit(normal),radius]);
  }
 }
 return S;
}
function compare(nodes,Q,state,stage){
 const S=supports(nodes);
 if(!S.length)return;
 for(const q of Q){
  const g=state.get(q.z)??{built:0,knownRadius:false,checked:Array.from({length:tests.length},()=>new Map())};
  g.built++;
  state.set(q.z,g);
  const scope=S.filter(s=>Math.abs(s[4]-q.radius)<=eps);
  if(!scope.length)continue;
  g.knownRadius=true;
  for(const [k,[o,d]]of q.tests.entries())for(const [type,id,c,n,r]of scope){
   const cross=G.norm(G.cross(n,d));
   if(cross>1e-10)continue;
   const D=G.sub(o,c);
   const err=G.norm(G.cross(D,n));
   if(err>eps)continue;
   const height=Math.abs(G.dot(D,n)),key=type+':'+id;
   const previous=g.checked[k].get(key);
   const value=[type,id,stage,err,Math.abs(q.radius-r),cross,height];
   if(!previous||height<previous[6])g.checked[k].set(key,value);
  }
 }
}
function merge(a,b){
 for(const [at,q]of b){
  const g=a.get(at);
  if(!g){a.set(at,q);continue;}
  g.built+=q.built;
  g.knownRadius||=q.knownRadius;
  for(const [i,M]of q.checked.entries())for(const [k,x]of M){
   const old=g.checked[i].get(k);
   if(!old||x[6]<old[6])g.checked[i].set(k,x);
  }
 }
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(b).digest('hex'),Q=W.get(h.slice(0,8));
 if(!Q)continue;
 W.delete(h.slice(0,8));
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),S=P.streams(b,codec);
 for(const [i,items]of Q){
  const rec=M.streams.find(s=>s.id===i),name=rec.name;
  const raw=S[name.replace(/-ResolvedFeatures$/,'-Partition')]??S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  const fragments=[];
  for(const [a,z,k,j,o]of M.spans){
   if(j!==i)continue;
   if(k==='deflate')fragments.push([0,codec.inflateRaw(b.subarray(a,z))]);
   if(k==='stream'||k==='miniStream')fragments.push([o,b.subarray(a,z)]);
  }
  const B=Buffer.concat(fragments.sort((a,b)=>a[0]-b[0]).map(x=>x[1]));
  if(B.length!==rec.n)throw Error('resolved stream map mismatch');
  const rows=items.map(q=>query(q,B)),got=new Map();
  if(raw){
   const parts=P.sections(raw,0,codec).out;
   for(const [k,v]of parts.entries()){
    if(v.kind!=='partition')continue;
    const bytes=Buffer.from(v.body),parsed=XT.parse(bytes,true);
    if(parsed.error)continue;
    compare(parsed.nodes,rows,got,[k,null]);
    if(parts[k+1]?.kind!=='deltas')continue;
    const trial=new Map();
    const r=delta(Buffer.from(parts[k+1].body),{bytes,parsed},XT,(g,live)=>compare([...live.values()],rows,trial,[k,g.id]));
    if(!r.error&&!Object.keys(r.mismatch??{}).length)merge(got,trial);
   }
  }
  for(const q of rows){
   const t=q.kind;
   count(t,'rows');const g=got.get(q.z);
   if(!g)continue;
   count(t,'readable',Number(g.built>0));
   count(t,'matchingRadiusInSameConfiguration',Number(g.knownRadius));
   const features=g.checked.map(M=>[...M.values()].sort((a,b)=>a[6]-b[6]||a[0].localeCompare(b[0])||a[1]-b[1]));
   const main=features[3];
   count(t,'oblique',Number(q.oblique));
   for(const [j,L]of features.entries())count(t,tests[j],Number(L.length>0));
   if(!main.length)continue;
   count(t,'mainHasCylinder',Number(main.some(x=>x[0]==='cylinder')));
   count(t,'mainHasCircle',Number(main.some(x=>x[0]==='circle')));
   count(t,'mainCircleAtOrigin',Number(main.some(x=>x[0]==='circle'&&x[6]<=eps)));
   count(t,'mainCircleAtOtherStation',Number(main.some(x=>x[0]==='circle'&&x[6]>eps)));
   count(t,'mainOnlyOtherStation',Number(main.some(x=>x[0]==='circle')&&!main.some(x=>x[0]==='circle'&&x[6]<=eps)));
   count(t,'mainOblique',Number(q.oblique));
   count(t,'mainOnlySignOrTranspose',Number(!features.slice(0,6).some((L,j)=>j!==3&&L.length)));
   out.push([q.h,q.i,q.c,q.a,q.z,t,q.how,q.radius,q.owner,q.oblique,
     features.map(L=>L.slice(0,8)),main.length]);
  }
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify({counts,hits:out.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[4]-b[4])},null,1));
