'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const W=path.resolve(process.argv[1]),S=W+'/research/knowledge/evidence/scripts',R=W+'/reader-7fc7a2e';
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition'),L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const load=p=>JSON.parse(fs.readFileSync(p)),xz=p=>JSON.parse(execFileSync('xz',['-dc',p],{maxBuffer:64<<20}));
const selected=load(S+'/EXP2082/inventory.json').solids.filter(x=>x.family==='stepped coaxial cylinders');
assert.equal(selected.length,8);
const C=new Map(xz(S+'/EXP1448/checked.json.xz').rows.map(x=>[x.h,x]));
const prior=new Map(['original','net'].flatMap(g=>xz(S+'/EXP2271/'+g+'.json.xz')).map(x=>[x.h,x]));
const E=fs.readdirSync(S+'/EXP1581').filter(n=>/^proof.part\d+\.xz$/.test(n)).sort().map(n=>S+'/EXP1581/'+n);
const old=new Map(JSON.parse(execFileSync('xz',['-dc'],{input:Buffer.concat(E.map(n=>fs.readFileSync(n))),maxBuffer:64<<20})).map(v=>[v.h,v]));
const sha=b=>createHash('sha256').update(b).digest('hex');
const codec={inflate:b=>{const r=z.inflateSync(b,{info:true,maxOutputLength:128<<20});assert.equal(r.engine.bytesWritten,b.length);return r.buffer;},inflateRaw:z.inflateRawSync};
function certify(x,g,bid){
 const require0=(ok,why)=>{if(!ok)throw Error(why);};
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(a=>[a.node+':'+a.label,a]));
 const all=k=>g.nodes.filter(n=>n.name===k),get=(id,k)=>{const n=N.get(id);require0(n?.name===k&&x.readInt16BE(n.start)===n.type,'typed '+k+' expected');return n;};
 const field=(n,k,kind)=>{const s=S.get(n.index+':'+n.name+'.'+k);require0(s&&s.kind===kind&&s.start>=n.start&&s.end<=n.end,'missing raw '+n.name+'.'+k);return s;};
 function rawptr(a,z){const v=x.readInt16BE(a);require0(v!==0,'zero pointer code');
  const w=v>0?2:4;require0(a+w<=z&&(v>0||x.readInt16BE(a+2)>0),'pointer width');return [v>0?v-1:x.readInt16BE(a+2)*32767-v-1,w];}
 function ptr(n,k){const s=field(n,k,'p'),[id,w]=rawptr(s.start,s.end);assert.equal(s.end-s.start,w);assert.equal(id,n.values[k]);return id;}
 function arr(n,k){const s=field(n,k,'p'),v=n.values[k];assert(Array.isArray(v));let a=s.start;for(const id of v){const [q,w]=rawptr(a,s.end);assert.equal(id,q);a+=w;}assert.equal(a,s.end);return v;}
 function chr(n,k){const s=field(n,k,'c');assert.equal(s.end-s.start,1);const c=String.fromCharCode(x[s.start]);assert.equal(c,n.values[k]);return c;}
 function num(n,k,kind){const s=field(n,k,kind),w=kind==='u'?1:4;assert.equal(s.end-s.start,w);const v=w===1?x[s.start]:x.readInt32BE(s.start);assert.equal(v,n.values[k]);return v;}
 const one=1n<<1074n,sign=x=>x>0n?1:x<0n?-1:0;
 function dyadic(a){const u=x.readBigUInt64BE(a),e=(u>>52n)&2047n,m=u&((1n<<52n)-1n);
  require0(e!==2047n,'nonfinite coordinate');const k=e===0n?m:(m+(1n<<52n))<<(e-1n);return (u>>63n)?-k:k;}
 function f64(n,k,kind='f'){const s=field(n,k,kind),v=kind==='v'?n.values[k]:[n.values[k]],a=[];assert.equal(s.end-s.start,8*v.length);
  for(let i=0;i<v.length;i++){assert(Object.is(x.readDoubleBE(s.start+8*i),v[i]));a.push(dyadic(s.start+8*i));}
  return kind==='v'?a:a[0];}
 function precision(n){const s=field(n,'tolerance','f');assert.equal(s.end-s.start,8);require0(n.values.tolerance===null&&x.subarray(s.start,s.end).toString('hex')==='c2bc928f996e0000','nonliteral-null precision');return [s.start,s.end];}
 const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0n),
 cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],zero=a=>a.every(v=>v===0n);
 const eq=(a,b)=>zero(sub(a,b)),sq=a=>dot(a,a),same=(a,b)=>a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(v=>b.includes(v));
 function axis(v){require0(sq(v)===one*one&&v.filter(t=>t!==0n).length===1,'noncardinal reference frame');return v.findIndex(t=>t!==0n);}
 function sense(n,k){const a=chr(n,k);require0(a==='+'||a==='-','unrecognized source sense');return a==='+'?1:-1;}
 function chain(start,k,next,prev){let id=start,last=0;const out=[],seen=new Set();while(id){const n=get(id,k);require0(!seen.has(id)&&(!prev||ptr(n,prev)===last),'broken '+k+' chain');seen.add(id);out.push(n);last=id;id=ptr(n,next);}return out;}
 function complete(ro,k){require0(same(ro.map(n=>n.index),all(k).map(n=>n.index)),'incomplete '+k+' roster');}
 function owned(n,k,id){require0(ptr(n,k)===id,n.name+' owner');}
 const W=all('WORLD');require0(W.length===1&&W[0].index===1&&ptr(W[0],'body')===bid,'WORLD body pointer');
 const B=get(bid,'BODY');require0(all('BODY').length===1&&num(B,'body_type','u')===1&&ptr(B,'next')===0&&ptr(B,'previous')===0,'one primary solid');
 const membership=[];for(const a of all('ATTRIBUTE')){
  if(ptr(a,'owner')!==bid)continue;
  const d=get(ptr(a,'definition'),'ATTRIB_DEF'),name=get(ptr(d,'identifier'),'ATT_DEF_ID');
  if(name.values.string!=='BODY_IN_LIGHTWEIGHT_PERM')continue;
  const ns=arr(a,'fields').map(k=>N.get(k)).filter(n=>n?.name==='INT_VALUES');
  assert.equal(ns.length,1);const v=ns[0],s=field(v,'values','d');assert.equal(s.end-s.start,4);assert.equal(x.readInt32BE(s.start),1);assert.deepEqual(v.values.values,[1]);membership.push([a.index,d.index,v.index,s.start,s.end]);
 }
 require0(membership.length===1,'member-one source');
 const regions=chain(ptr(B,'region'),'REGION','next','previous');complete(regions,'REGION');require0(regions.length===2,'solid/void region count');
 const shells={};
 for(const r of regions){
  owned(r,'body',bid);const t=chr(r,'type'),sh=chain(ptr(r,'shell'),'SHELL','next');require0(sh.length===1&&!shells[t],'region shell');
  owned(sh[0],'region',r.index);require0([0,bid].includes(ptr(sh[0],'body')),'shell body');shells[t]=sh[0];}
 require0(shells.S&&shells.V&&all('SHELL').length===2&&ptr(B,'shell')===shells.S.index,'solid shell binding');
 const F=chain(ptr(shells.S,'face'),'FACE','next','previous'),V=chain(ptr(shells.V,'front_face'),'FACE','next_front','previous_front');
 complete(F,'FACE');complete(V,'FACE');require0(!ptr(shells.S,'front_face')&&!ptr(shells.V,'face'),'extra shell roster');
 const E=chain(ptr(B,'edge'),'EDGE','next','previous');complete(E,'EDGE');require0(!ptr(B,'vertex')&&all('VERTEX').length===0,'seam vertex present');
 const pc=[...F,...E].map(n=>precision(n));
 const W0=F.map(n=>N.get(ptr(n,'surface'))).find(n=>n?.name==='CYLINDER');require0(W0,'no cylindrical wall');
 const k=axis(f64(W0,'axis','v')),ref=f64(W0,'pvec','v'),flat=v=>v.map((p,i)=>i===k?0n:p),origin=flat(ref);
 const points=new Map(),edges=new Map(),loops=new Set(),fins=new Set(),surfaces=new Set(),circles=new Set(),disks=[],segments=[],faceProof=[];
 const key=p=>p.join(':');
 function ring(z,r){const s=[z,r],id=key(s);points.set(id,s);return id;}
 for(const face of F){
  owned(face,'shell',shells.S.index);owned(face,'front_shell',shells.V.index);
  const surf=N.get(ptr(face,'surface'));require0(surf&&['PLANE','CYLINDER'].includes(surf.name),'nonanalytic surface');
  require0(!surfaces.has(surf.index)&&ptr(surf,'owner')===face.index,'surface owner');surfaces.add(surf.index);
  const planar=surf.name==='PLANE',av=f64(surf,planar?'normal':'axis','v'),ua=f64(surf,'x_axis','v'),p0=f64(surf,'pvec','v');
  require0(axis(av)===k&&sq(ua)===one*one&&dot(av,ua)===0n,'surface frame');
  if(!planar)require0(eq(flat(p0),origin),'wall axis differs');
  const m=sense(face,'sense')*sense(surf,'sense'),dir=sign(av[k])*m;
  const r0=planar?null:f64(surf,'radius');
  if(!planar)require0(r0>0n,'bad cylinder radius');
  const LL=chain(ptr(face,'loop'),'LOOP','next');
  require0(planar?[1,2].includes(LL.length):LL.length===2,'face loop count');
  const rr=[];
  for(const loop of LL){
   owned(loop,'face',face.index);require0(!loops.has(loop.index),'duplicate loop');loops.add(loop.index);
   const fin=get(ptr(loop,'fin'),'FIN'),peer=get(ptr(fin,'other'),'FIN');
   require0(!fins.has(fin.index)&&fin.index!==peer.index&&ptr(peer,'other')===fin.index&&ptr(fin,'loop')===loop.index&&
    ptr(fin,'forward')===fin.index&&ptr(fin,'backward')===fin.index&&!ptr(fin,'curve')&&!ptr(peer,'curve')&&!ptr(fin,'vertex')&&!ptr(peer,'vertex'),'separate or nonsingleton FIN curve');
   fins.add(fin.index);
   const fs=sense(fin,'sense');require0(sense(peer,'sense')===-fs,'nonreciprocal FIN sense');
   const edge=get(ptr(fin,'edge'),'EDGE');require0(ptr(peer,'edge')===edge.index&&ptr(edge,'fin')===(fs===1?fin.index:peer.index)&&ptr(edge,'owner')===bid,'EDGE owner');
   const circle=get(ptr(edge,'curve'),'CIRCLE');owned(circle,'owner',edge.index);circles.add(circle.index);
   const n=f64(circle,'normal','v'),u=f64(circle,'x_axis','v'),center=f64(circle,'centre','v'),r=f64(circle,'radius');
   require0(axis(n)===k&&sq(u)===one*one&&dot(n,u)===0n&&eq(flat(center),origin)&&r>0n,'circle frame or axis');
   require0(planar?center[k]===p0[k]:r===r0,'ring misses own face');
   const node=ring(center[k],r),w=sign(n[k])*sense(circle,'sense')*fs;
   const R={node,w,edge:edge.index,fin:fin.index,peer:peer.index,loop:loop.index,circle:circle.index};
   rr.push(R);const used=edges.get(edge.index)??[];used.push({...R,face:face.index});edges.set(edge.index,used);
  }
  if(planar&&rr.length===1){const v=points.get(rr[0].node),p=ring(v[0],0n);rr.push({node:p,w:0,edge:null,fin:null});disks.push(p);}
  const vv=q=>points.get(q.node);
  require0(rr.length===2&&rr[0].node!==rr[1].node,'zero face span');
  if(planar){
   require0(vv(rr[0])[0]===vv(rr[1])[0],'cap levels');
   if(dir*sign(vv(rr[1])[1]-vv(rr[0])[1])>=0)rr.reverse();
  }else{
   require0(vv(rr[0])[1]===vv(rr[1])[1]&&vv(rr[0])[0]!==vv(rr[1])[0],'wall endpoints');
   if(m*sign(vv(rr[1])[0]-vv(rr[0])[0])<=0)rr.reverse();
  }
  require0(rr[0].w===(vv(rr[0])[1]===0n?0:1)&&rr[1].w===(vv(rr[1])[1]===0n?0:-1),'ring winding');
  segments.push({p:rr[0].node,q:rr[1].node,face:face.index,type:surf.name});
  faceProof.push({face:face.index,surface:surf.index,type:surf.name,dir:planar?dir:m,rings:rr.map(({node,...v})=>v)});
 }
 require0(loops.size===all('LOOP').length&&fins.size===all('FIN').length,'unowned loop or FIN');
 require0(!ptr(B,'surface')&&!ptr(B,'curve')&&!ptr(B,'point')&&!ptr(W[0],'curve')&&!ptr(W[0],'point'),'additional BODY/WORLD geometry chain');
 const geomTypes=['PLANE','CYLINDER','CIRCLE','LINE','POINT','B_CURVE','B_SURFACE','TORUS','CONE','SPHERE','ELLIPSE','SP_CURVE','TRIMMED_CURVE','BLENDED_EDGE','SWEPT_SURF','SPUN_SURF','OFFSET_SURF','INTERSECTION'];
 const extra=g.nodes.filter(n=>geomTypes.includes(n.name)&&!surfaces.has(n.index)&&!circles.has(n.index));
 const worldSurface=ptr(W[0],'surface'),worldSeparate=[];
 if(extra.length){
   require0(extra.length===1&&extra[0].name==='PLANE'&&extra[0].index===worldSurface,'unowned extra geometry');
   const n=extra[0],incoming=g.nodes.flatMap(q=>q.pointers.filter(p=>p.target===n.index).map(p=>[q.index,p.field]));
   require0(ptr(n,'owner')===W[0].index&&!ptr(n,'next')&&!ptr(n,'previous')&&!ptr(n,'geometric_owner')&&
            incoming.length===1&&incoming[0][0]===W[0].index&&incoming[0][1]==='surface','extra plane not solely WORLD owned');
   worldSeparate.push({node:n.index,type:n.name,owner:W[0].index,sourceField:'WORLD.surface',
                      incoming,span:[n.start,n.end],digest:sha(x.subarray(n.start,n.end))});
 }else require0(!worldSurface,'nonempty WORLD surface without separate witness');
 require0(edges.size===E.length&&[...edges.values()].every(v=>v.length===2&&v[0].node===v[1].node&&v[0].fin===v[1].peer&&v[1].fin===v[0].peer&&v[0].face!==v[1].face),'nonreciprocal ring roster');
 require0(new Set([...edges.values()].map(v=>v[0].node)).size===edges.size,'coincident distinct rings');
 const faceType=new Map(faceProof.map(v=>[v.face,v.type]));
 require0([...edges.values()].every(v=>v.filter(q=>faceType.get(q.face)==='PLANE').length===1),'ring needs one cap and one wall');
 if(disks.length){
  require0(disks.length===2&&disks[0]!==disks[1],'disk closure');
  const end=disks.filter(p=>segments.some(v=>v.q===p));require0(end.length===1,'disk closure orientation');
  segments.push({p:end[0],q:disks.find(p=>p!==end[0]),face:null,type:'AXIS'});
 }
 const by=new Map(segments.map(s=>[s.p,s]));
 require0(by.size===segments.length&&new Set(segments.map(s=>s.q)).size===segments.length,'meridian branches');
 const cycle=[];let p=segments[0].p;
 do{const s=by.get(p);require0(s&&cycle.length<segments.length,'open meridian');cycle.push(s);p=s.q;}while(p!==segments[0].p);
 require0(cycle.length===segments.length,'multiple meridian cycles');
 const between=(a,b,p)=>a.every((v,i)=>p[i]>=(v<b[i]?v:b[i])&&p[i]<=(v>b[i]?v:b[i]));
 const orient=(a,b,c)=>sign((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]));
 const hits=(a,b,c,d)=>{const [w,x,y,z]=[orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)];
   return (w*x<0&&y*z<0)||(!w&&between(a,b,c))||(!x&&between(a,b,d))||(!y&&between(c,d,a))||(!z&&between(c,d,b));};
 let area=0n,direct=0n,plane=0n,wall=0n,tests=0;
 for(let i=0;i<cycle.length;i++){
  const s=cycle[i],a=points.get(s.p),b=points.get(s.q);
  area+=a[0]*b[1]-a[1]*b[0];
  if(s.type==='CYLINDER'){const term=a[1]*a[1]*(b[0]-a[0]);direct+=term;wall+=4n*term;}
  if(s.type==='PLANE')plane+=2n*a[0]*(a[1]*a[1]-b[1]*b[1]);
  for(let j=i+1;j<cycle.length;j++){
   const t=cycle[j],c=points.get(t.p),d=points.get(t.q);
   if(s.q===t.p||t.q===s.p){
    const [u,v,w]=s.q===t.p?[a,b,d]:[c,d,b];require0(orient(u,v,w)||(!between(u,v,w)&&!between(v,w,u)),'adjacent meridian overlap');
   }else{tests++;require0(!hits(a,b,c,d),'meridian intersection');}
  }
 }
 require0(area<0n&&direct>0n,'meridian orientation or nonpositive volume');
 const levels=[...new Set([...points.values()].map(p=>p[0]))].sort((a,b)=>sign(a-b)),slices=[],intervals=[];
 let slab=0n;
 for(let i=0;i+1<levels.length;i++){
  const lo=levels[i],hi=levels[i+1],v=[];
  for(const s of cycle){
   if(s.type==='PLANE')continue;
   const a=points.get(s.p),b=points.get(s.q),dir=sign(b[0]-a[0]);
   if((a[0]<=lo&&b[0]>=hi)||(b[0]<=lo&&a[0]>=hi))v.push({r:a[1],dir,face:s.face});
  }
  v.sort((a,b)=>sign(a.r-b.r));require0(v.length===2,'not exactly one radial material interval');
  let a=0n;for(let j=0;j<v.length;j+=2){const inner=v[j],outer=v[j+1];require0(inner.dir===-1&&outer.dir===1&&inner.r<outer.r,'radial crossing order');a+=outer.r*outer.r-inner.r*inner.r;}
  slab+=a*(hi-lo);slices.push(v.map(x=>[x.face,x.dir]));intervals.push([v[0].r,v[1].r]);
 }
 const overlaps=intervals.slice(1).map((b,i)=>{const a=intervals[i];return (a[0]>b[0]?a[0]:b[0])<(a[1]<b[1]?a[1]:b[1]);});
 require0(overlaps.every(Boolean),'adjacent axial slabs do not overlap');
 const tiles=[];
 for(let i=0;i<levels.length;i++){
   const level=levels[i],low=intervals[i-1],high=intervals[i],breaks=[...new Set([...(low??[]),...(high??[])])].sort((a,b)=>sign(a-b)),expected=[];
   for(let j=0;j+1<breaks.length;j++){
     const a=breaks[j],b=breaks[j+1],L=!!(low&&a>=low[0]&&b<=low[1]),H=!!(high&&a>=high[0]&&b<=high[1]);
     if(L===H)continue;
     const dir=L?1:-1,prev=expected.at(-1);
     if(prev&&prev[1]===a&&prev[2]===dir)prev[1]=b;else expected.push([a,b,dir]);
   }
   const actual=cycle.filter(s=>s.type==='PLANE'&&points.get(s.p)[0]===level).map(s=>{
      const a=points.get(s.p)[1],b=points.get(s.q)[1];return [a<b?a:b,a<b?b:a,-sign(b-a),s.face];
   }).sort((a,b)=>sign(a[0]-b[0]));
   require0(actual.length===expected.length&&actual.every((v,j)=>v.slice(0,3).every((x,k)=>x===expected[j][k])),'plane shoulders do not exactly tile the radial symmetric difference');
   tiles.push(actual.map(v=>[v[3],v[2]]));
 }
 require0(slab===direct&&plane+wall===6n*direct,'independent volume integrals disagree');
 function coeff(v,scale){const z=(v&-v).toString(2).length-1;return {integer:(v>>BigInt(z)).toString(),powerOfTwo:z-scale};}
 const vol=coeff(direct,3222);
 const geometryDigest=sha(Buffer.from(JSON.stringify(cycle.map(s=>[s.p,s.q,s.face,s.type]))));

 return {body:bid,regions:regions.map(x=>x.index),solidShell:shells.S.index,voidShell:shells.V.index,faceChain:F.map(x=>x.index),voidFaceChain:V.map(x=>x.index),edgeChain:E.map(x=>x.index),membership,precisionCount:pc.length,precisionDigest:sha(Buffer.from(JSON.stringify(pc))),rings:edges.size,loops:loops.size,fins:fins.size,disks:disks.length,axis:k,worldSeparate,faceProof,cycle:cycle.map(({face,type})=>[type,face]),slices,overlaps,tiles,nonadjacentTests:tests,volumeDivPi:vol,volumeMm3:Number(vol.integer)*2**vol.powerOfTwo*Math.PI*1e9,geometryDigest};
}

const wanted=new Map(selected.map(x=>[x.fileSHA256,x])),rows=[];
for(const group of ['original','net']){
 const root=W+(group==='original'?'/research':'/net-source/parts');
 for(const f of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
  const raw=fs.readFileSync(path.join(root,f)),h=sha(raw),q=wanted.get(h);if(!q)continue;wanted.delete(h);
  const p0=prior.get(h),cp=C.get(h),A=L.archive(raw);
  assert(q.corpus===group&&A.code===q.saveCode&&cp.group===group);
  const src=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
  const m=JSON.parse(execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{input:JSON.stringify({[h]:{code:A.code,cmgr:src('CMgr'),header:src('CMgrHdr2')}})}))[h];
  const sel=L.select(A,m);assert.deepEqual(sel,cp.sel);assert.equal(sel.selected,q.config);
  const cn=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+q.config+'-Partition$','i').test(n));assert.equal(cn.length,1);
  const names=A.names;
  const sb=A.read(cn[0]);assert.equal(sha(sb),p0.streamDigest);
  const s=P.sections(sb,0,codec);assert(!s.error&&s.out[0]?.kind==='partition'&&s.out.filter(v=>v.kind==='partition').length===1);
  const x=Buffer.from(s.out[0].body),g=X.parse(x,true);assert.equal(sha(x),p0.digest);
  assert(!g.error&&g.terminated&&g.consumed===g.total);
  const bodies=L.bodies(g),pri=old.get(h);assert(pri&&pri.meridian?.status==='exact stepped meridian'&&pri.faces===q.faceCount);
  assert(!g.header.littleEndian&&!g.unresolved.length&&bodies.length===1&&bodies[0].ptr===2&&bodies[0].type==='solid'&&bodies[0].member===1&&bodies[0].faces===q.faceCount);
  assert(!names.some(n=>/LocalBodies$/i.test(n)||/Config-\d+-Body$/i.test(n)));
  let cert;let refusal;
  try{cert=certify(x,g,2);}catch(e){refusal=e.message;}
  rows.push({h,group,c:A.code,cfg:q.config,faces:q.faceCount,body:bodies[0],stream:sha(sb),expanded:sha(x),schema:g.header.schema,
   selection:sel,directory:{ordinaryPartitionNames:names.filter(n=>/Config-\d+-Partition$/i.test(n)).length,localBodiesNames:0,legacyBodyNames:0},priorMeridianDigest:pri.meridian.exactMeridianDigest,cert:cert??null,refusal:refusal??null});
 }
}
assert.equal(wanted.size,0);
const passed=rows.filter(v=>v.cert).map(v=>v.h.slice(0,8)).sort();
assert.deepEqual(passed,['1c346964','20960ff5','5133a170','831c5d8a','9ca43be7','b4b8297b']);
assert.equal(rows.find(v=>v.h.startsWith('6576e416')).refusal,'noncardinal reference frame');
assert.equal(rows.find(v=>v.h.startsWith('9494d959')).refusal,'surface owner');
console.log(JSON.stringify(rows.sort((a,b)=>a.h.localeCompare(b.h))));
