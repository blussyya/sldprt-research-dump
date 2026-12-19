'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const dot=(a,b)=>a.reduce((u,x,i)=>u+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]);
const files=new Map(),rows=[];const C={};const add=(k,n=1)=>C[k]=(C[k]??0)+n;
for(const r of JSON.parse(fs.readFileSync(proof)).rows){
 if(!files.has(r.file))files.set(r.file,new Map());
 const q=files.get(r.file); if(!q.has(r.stream))q.set(r.stream,[]);q.get(r.stream).push(r);
}
function vertices(N,n){
 const positions=new Map();
 const visited=new Set();
 for(let l=n.values.loop;l;){
  if(visited.has(l))return [];
  visited.add(l);
  const loop=N.get(l);if(!loop)return [];
  const first=loop.values.fin;
  if(!first)return [];
  const seen=new Set();
  for(let i=first;!seen.has(i);){
   seen.add(i);
   const F=N.get(i);if(!F)return [];
   const key=F.values.vertex;
   const v=N.get(N.get(key)?.values.point)?.values.pvec;
   if(v?.length===3&&v.every(Number.isFinite))positions.set(key,v);
   i=F.values.forward;
  }
  l=loop.values.next;
 }
 return [...positions.values()];
}
function snapshot(N,wanted){
 const owners=new Map(),mods=new Map(),atoms=new Map();
 for(const a of N.values()){
  if(a.type!==81)continue;
  const label=N.get(N.get(a.values.definition)?.values.identifier)?.values.string;
  if(!['LAST_BODY_MODIFYING_FEATURE_ID','ATOM_ID_2001','FACE_ID_2001'].includes(label))continue;
  const v=a.values.fields.flatMap(j=>{const x=N.get(j);return x?.type===82?Array.from(x.values.values):[];});
  const id=a.values.owner,typ=N.get(id)?.type;
  if(label==='FACE_ID_2001'&&typ===14&&v.length>=5){if(!owners.has(id))owners.set(id,new Set());owners.get(id).add(v[1]);}
  if(N.get(id)?.name==='BODY'&&v.length===1){if(label==='LAST_BODY_MODIFYING_FEATURE_ID')mods.set(id,v[0]);else if(label==='ATOM_ID_2001')atoms.set(id,v[0]);}
 }
 const hits=new Map(),faces=new Set();
 for(const n of N.values()){
  if(n.type!==14)continue;
  faces.add(n.index);
  const s=N.get(n.values.surface),shell=N.get(n.values.shell)??N.get(n.values.front_shell);
  if(!s||s.name!=='PLANE'||!shell)continue;
  const body=shell.values.body,owner=mods.get(body);
  if(!wanted.has(owner))continue;
  if(!hits.has(owner))hits.set(owner,[]);
  hits.get(owner).push({id:n.index,face:n.values.node_id,body,p:s.values.pvec,n:s.values.normal,owner:owners.get(n.index)?.has(owner)??false,vertices:vertices(N,n)});
 }
 return {hits,faces,mods,atoms};
}
function states(pack,wanted){
 const sections=P.sections(pack,0).out,out=[],pairs=[];
 for(const [i,p]of sections.entries()){
  if(p.kind!=='partition')continue;
  const bytes=Buffer.from(p.body),parsed=XT.parse(bytes,true);
  if(parsed.error)continue;
  const top=snapshot(new Map(parsed.nodes.map(n=>[n.index,n])),wanted);
  out.push([i,'final',top]);
  if(sections[i+1]?.kind!=='deltas')continue;
  const steps=new Map(); let first=null;
  const r=delta(Buffer.from(sections[i+1].body),{bytes,parsed},XT,(g,N)=>{
   if(g.prev===0&&g.header[4]===0)first=g.id;
   steps.set(g.id,{to:g.to,S:snapshot(N,wanted)});
  });
  if(r.error||Object.keys(r.mismatch??{}).length)continue;
  if(steps.has(first))pairs.push([i,'final',top,steps.get(first).S]);
  for(const [id,{to,S}]of steps){
   out.push([i,id,S]); if(steps.has(to))pairs.push([i,id,S,steps.get(to).S]);
  }
 }
 return {out,pairs};
}
for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=createHash('sha256').update(raw).digest('hex'),req=files.get(h);
 if(!req)continue;files.delete(h);
 const idx=JSON.parse(zip.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),all=P.streams(raw);
 for(const [i,qs]of req){
  const stream=idx.streams.find(r=>r.id===i).name,part=stream.replace(/-ResolvedFeatures$/,'-Partition');
  const pack=all[part]??(stream.endsWith('Config-0-ResolvedFeatures')&&idx.streams.filter(r=>r.type==='Config-N-ResolvedFeatures').length===1?all.Partition:null);
  if(!pack){add('noNative',qs.length);continue;}
  const st=states(pack,new Set(qs.map(r=>r.next[0]))),b=Buffer.from(all[stream]);
  for(const q of qs){
   const M=Array.from({length:9},(_,k)=>b.readDoubleLE(q.at+8*k)),t=Array.from({length:3},(_,k)=>b.readDoubleLE(q.at+72+8*k));
   const col=i=>[M[i],M[3+i],M[6+i]],row=i=>M.slice(3*i,3*i+3),n=col(2),m=row(2),o=M.reduce((u,_,idx)=>idx%3?u:u.concat(-dot(row(idx/3),t)),[]);
   const match=(x,n,t)=>x.n&&x.p&&Math.abs(Math.abs(dot(x.n,n))-1)<=1e-12&&Math.abs(dot(x.p,n)+t)<=1e-9;
   const exact=[],prior=[],pairs=[],offsetControls=[],depthControls=[],pointChecks=[];
   const depth=Math.abs(b.readDoubleLE(q.D1));
   for(const [part,id,S,Q]of st.pairs){
    const f=S.hits.get(q.next[0])??[];
    for(const v of f){
     const fresh=!Q.faces.has(v.id),knownResultAtom=S.atoms.has(v.body),stable=Q.mods.get(v.body)!==q.next[0];
     if(!stable||!fresh||!knownResultAtom||!v.owner)continue;
     if(match(v,n,t[2])){
      exact.push([part,id,v.face]);
      const other=f.filter(w=>w.id!==v.id&&w.body===v.body&&w.owner&&
                 !Q.faces.has(w.id)&&Math.abs(Math.abs(dot(w.n,n))-1)<=1e-12);
      for(const W of other){
       const height=Math.abs(dot(W.p,n)+t[2]);
       if(height<=1e-8)continue;
       if(Math.abs(height-depth)<=1e-9){
        pairs.push([part,id,v.face,W.face,Math.abs(height-depth)]);
        const X=q.pointOffsets.map(p=>[b.readDoubleLE(p),b.readDoubleLE(p+8)]);
        const lowVertices=v.vertices,highVertices=W.vertices;
        const unique=(P,Q)=>P.filter((p,j)=>!P.slice(0,j).some(t=>Math.hypot(...sub(p,t))<=1e-9));
        const XY=unique(X);
        const noncollinear=P=>{
         if(P.length<3)return false;
         const [a,b]=P;
         return P.slice(2).some(c=>Math.abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))>1e-15);
        };
        const heightSigned=dot(W.p,n)+t[2];
        const project=(P,h)=>[P[0]-t[0],P[1]-t[1],h-t[2]];
        const through=(axis,P,h)=>axis.map(x=>dot(x,project(P,h)));
        const c0=[row(0),row(1),row(2)],c1=[col(0),col(1),col(2)];
        const check=(P,axis,xf,left,right)=>{
         const lower=[],upper=[],paired=[];
         for(const p of P){
          const x=xf(p), A=through(axis,x,0), B=through(axis,x,heightSigned);
          const hit=(Q,v)=>v.some(P=>Math.hypot(...sub(P,Q))<=1e-9);
          const a=hit(A,left),b=hit(B,right);
          if(a)lower.push(p);
          if(b)upper.push(p);
          if(a&&b)paired.push(p);
         }
         return [lower.length,upper.length,paired.length,noncollinear(paired)];
        };
        pointChecks.push({part,id,faces:[v.face,W.face],points:XY.length,
           correct:check(XY,c0,p=>p,lowVertices,highVertices),
           swapped:check(XY,c0,([a,b])=>[b,a],lowVertices,highVertices),
           mirror:check(XY,c0,([a,b])=>[-a,b],lowVertices,highVertices),
           shifted:check(XY,c0,([a,b])=>[a+1e-6,b],lowVertices,highVertices),
           transpose:check(XY,c1,p=>p,lowVertices,highVertices)});
       }
       if(Math.abs(height-(depth+1e-6))<=1e-9)offsetControls.push([part,id,v.face,W.face]);
       for(const shift of [-4,-2,2,4])if(Math.abs(height-Math.abs(b.readDoubleLE(q.D1+shift)))<=1e-9)
        depthControls.push([part,id,v.face,W.face,shift]);
      }
     }
     if(match(v,m,t[2]))prior.push([part,id,v.face]);
    }
   }
   const allHits=st.out.flatMap(([part,id,S])=>(S.hits.get(q.next[0])??[]).filter(x=>match(x,n,t[2])).map(x=>[part,id,x.face,x.owner]));
   add('pairedCaps',Boolean(pairs.length));add('offsetDepthControl',Boolean(offsetControls.length));
   add('shiftedDepthControl',Boolean(depthControls.length));
   add('rows');add('nativeStates',+Boolean(st.out.length));
   add('someNextPlane',+st.out.some(x=>x[2].hits.has(q.next[0])));add('exactNewCap',+Boolean(exact.length));add('transposedNewCap',+Boolean(prior.length)); add('someNextPlaneMatching',+Boolean(allHits.length));
   rows.push({file:h.slice(0,8),stream:i,code:q.code,at:q.at,left:q.left,end:q.end,sketch:q.owner[0],next:q.next[0],kind:q.next[1],D1:q.D1,exact,control:prior,pairs,offsetControls,depthControls,allHits,pointChecks});
  }
 }
}
if(files.size)throw Error('fixture unavailable');
console.log(JSON.stringify({counts:C,rows}));
