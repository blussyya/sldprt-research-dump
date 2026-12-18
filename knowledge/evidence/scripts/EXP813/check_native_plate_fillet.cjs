'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const {cook,owner,geometry,edgeParts,edgeError,wrap,line,arc,ring}=require('../EXP812/check_native_stop_fillet.cjs');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const xyz=([x,z],y)=>[x,y,z];
const close=(x,y)=>Math.abs(x-y)<=T;

function finalPredict(K,flip=false){
 const r=K.plateRadius,y=K.baseTop,rise=y-r;
 const old=cook(K,K.radius);
 const outer=K.selectedSides.map(([row,key,i])=>{
  const Q=K.base, a=Q[i], b=Q[(i+1)%Q.length];
  if(!close(a[0],b[0]))throw Error('selected edge is not at an X limit');
  const min=Math.min(...Q.map(q=>q[0])),max=Math.max(...Q.map(q=>q[0]));
  const w=a[0], sign=close(w,min)?1:close(w,max)?-1:0;
  if(!sign)throw Error('selected edge is not on the active outer loop');
  return {row,key,from:a,to:b,w,u:w+(flip?-1:1)*sign*r};
 });
 const sideAt=v=>outer.find(w=>close(v[0],w.w)&&close(v[1],y));
 const up=v=>{
  const w=sideAt(v);
  return w?[w.u,v[1],v[2]]:v;
 };
 const down=v=>sideAt(v)?[v[0],rise,v[2]]:v;
 const bot=K.circles.map(([C,R])=>ring(xyz(C,0),R+r));
 const k=old.E.map(B=>{
  switch(B.k){
   case 'side':{
    const V=B.trim[0].map(e=>e.a);
    if(outer.some(w=>V.every(v=>close(v[0],w.w))))return {...B,trim:[wrap(V.map(down)).map(q=>line(...q))]};
    const W=V.map((v,i)=>{
     const w=sideAt(v);
     if(!w)return {entry:v,exit:v};
     const a=V[(i+V.length-1)%V.length],b=V[(i+1)%V.length];
     const av=close(a[0],v[0]),bv=close(b[0],v[0]);
     if(av===bv)throw Error('rounded corner does not join an axial and a transverse edge');
     const entry=av?down(v):up(v),exit=av?up(v):down(v);
     return {entry,exit,arc:arc(entry,exit,[w.u,rise,v[2]],r,[0,0,1])};
    });
    return {...B,trim:[wrap(W).flatMap(([a,b])=>a.arc?[a.arc,line(a.exit,b.entry)]:[line(a.exit,b.entry)])]};
   }
   case 'cap':{
    if(close(B.trim[0][0].a[1],0))return {...B,trim:[B.trim[0],...bot.map(c=>[c])]};
    const M=B.trim[0].map(e=>e.type==='line'?line(up(e.a),up(e.b)):e);
    return {...B,trim:[M,...B.trim.slice(1)]};
   }
   case 'hole':
    return {...B,trim:[[ring(xyz(B.c,r),B.r)],B.trim[1]]};
   default:
    return B;
  }
 });
 const addons=[];
 for(const [i,[C,R]] of K.circles.entries()){
  const center=xyz(C,r);
  const support=S=>S.type==='torus'&&Math.abs(Math.abs(S.a[1])-1)<=A?
     Math.max(dist(center,S.c),Math.abs(r-S.r),Math.abs(R+r-S.R)):Infinity;
  const trim=[[ring(center,R)],[bot[i]]];
  const one={k:'holeRound',support,trim};
  addons.push(one);k.push(one);
 }
 for(const w of outer){
  const za=w.from[1],zb=w.to[1],Ca=[w.u,rise,za],Cb=[w.u,rise,zb];
  const Sa=[w.w,rise,za],Sb=[w.w,rise,zb],Ta=[w.u,y,za],Tb=[w.u,y,zb];
  const support=S=>S.type==='cylinder'&&Math.abs(Math.abs(S.a[2])-1)<=A?
      Math.max(Math.abs(S.r-r),Math.hypot(S.p[0]-w.u,S.p[1]-rise)):Infinity;
  const trim=[[arc(Sa,Ta,Ca,r,[0,0,1]),line(Ta,Tb),arc(Tb,Sb,Cb,r,[0,0,1]),line(Sb,Sa)]];
  const one={k:'outerRound',support,trim,row:w.row};
  addons.push(one);k.push(one);
 }
 return {E:k,addons,sharp:[
    ...outer.map(w=>[w.key,line(xyz(w.from,y),xyz(w.to,y))]),
    ...K.circles.map(([c,r],i)=>[K.plateCircleOrder[i],ring(xyz(c,0),r)])
 ]};
}

function sharpEdges(M,F,model,range){
 const ids=new Map();
 for(const f of F)for(const L of f.loops)for(const c of L.coedges){
  if(!ids.has(c.edge))ids.set(c.edge,[]);
  ids.get(c.edge).push(f.surface.type);
 }
 const N=[];
 let max=0;
 for(const [j,q] of model.sharp){
  const H=[];
  for(const [i,f] of ids){
   if(f.length!==2||q.type==='line'&&f.some(v=>v!=='plane'))continue;
   if(q.type==='circle'&&(f.filter(k=>k==='plane').length!==1||f.filter(k=>k==='cylinder').length!==1))continue;
   const e=edgeError(q,edgeParts(M,M.edges.get(i),range));
   if(e<=T)H.push([i,e]);
  }
  if(H.length!==1)throw Error('prior sharp edge not unique');
  const [[i,e]]=H;
  max=Math.max(max,e);N.push([j,q.type,i]);
 }
 if(new Set(N.map(v=>v[2])).size!==30)throw Error('repeated prior sharp edge');
 return {nativeEdges:N,maxMetres:max};
}

function measured(M,F,model,measure,range){
 const h=[];
 for(const o of model.addons.filter(q=>q.k==='outerRound')){
  const Z=F.filter(f=>o.support(f.surface)<=T);
  if(Z.length!==1)throw Error('outer round support not unique');
  const [f]=Z;
  for(const l of f.loops)for(const {edge} of l.coedges){
   const e=edgeParts(M,M.edges.get(edge),range);
   if(e?.c&&dist(e.c,measure)<=T)h.push([o.row,f.id,edge,dist(e.c,measure),e.c.every((v,i)=>Object.is(v,measure[i]))]);
  }
 }
 if(h.length!==1||h[0][0]!==model.addons.find(q=>q.k==='outerRound').row)
  throw Error('measurement does not land on first inline request');
 return h;
}

function main(root,maps,reader,prior){
 const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_plate_fillet.py'),root,maps,prior,'-']));
 const XT=require(p.join(reader,'src/parasolid/xt.js'));
 const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
 const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
 const {build}=require(p.join(reader,'src/brep/native.js'));
 const {range}=require(p.join(reader,'src/brep/procedural.js'));
 const target=finalPredict(K);
 let found=false;
 for(const folder of ['test files original','test files new','test files online']){
  const dir=p.join(root,folder);
  for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
   if(found||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
   const raw=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(raw).digest('hex');
   if(h!==K.file)continue;
   found=true;
   const all=streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),s=map.streams[K.stream];
   const R=sections(all[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
   if(R.error)throw Error('bad partition framing');
   const result={};
   const body=(state,id)=>{
    if(topology(state).errors.length)throw Error('native topology is open');
    const a=owner(state),M=build(state);
    return [M,M.faces.filter(f=>a.get(f.body)?.ATOM_ID_2001===122&&a.get(f.body)?.LAST_BODY_MODIFYING_FEATURE_ID===id)];
   };
   for(const [i,u] of R.out.entries()){
    if(u.kind!=='partition')continue;
    const d=R.out[i+1],bytes=Buffer.from(u.body),parsed=XT.parse(bytes,true);
    if(parsed.error)throw Error('bad partition');
    if(!i){
     const [M,F]=body(parsed,477);
     const check=geometry(M,F,target,range);
     if(check.failure)throw Error('final body: '+JSON.stringify(check));
     const plus=geometry(M,F,finalPredict({...K,plateRadius:K.plateRadius+1e-6}),range);
     const away=geometry(M,F,finalPredict(K,true),range);
     if(!plus.failure||!away.failure)throw Error('altered radius or wrong side also matches');
     result.post={faces:check.faces,loops:check.loops,mainCapLoops:check.capLoops,
                  counts:check.counts,maxMetres:check.maxMetres,measure:measured(M,F,target,K.plateMeasure,range),
                  negativeControls:2};
    }
    if(d?.kind!=='deltas')continue;
    const q=delta(Buffer.from(d.body),{bytes,parsed},XT,(g,live)=>{
     if(g.id!==7146)return;
     const [M,F]=body({...parsed,nodes:[...live.values()]},472);
     result.pre=sharpEdges(M,F,target,range);
    });
    if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native replay incomplete: '+JSON.stringify({error:q.error,mismatch:q.mismatch}));
   }
   if(result.pre?.nativeEdges?.length!==30||result.post?.faces!==274)throw Error('missing complete comparison');
   console.log(JSON.stringify(result));
  }
 }
 if(!found)throw Error('missing fixture');
}

if(require.main===module)main(...process.argv.slice(2).map(x=>p.resolve(x)));
