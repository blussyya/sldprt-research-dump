'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const W=path.resolve(process.argv[1]),S=W+'/research/knowledge/evidence/scripts',R=W+'/reader-7fc7a2e';
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition'),L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const load=p=>JSON.parse(fs.readFileSync(p)),xz=p=>JSON.parse(execFileSync('xz',['-dc',p],{maxBuffer:64<<20}));
const selected=load(S+'/EXP2082/inventory.json').solids.filter(x=>x.family.startsWith('circular plate with'));
assert.equal(selected.length,4);
const negative=load(S+'/EXP1970/proof.json').find(r=>r.h.startsWith('495c9dda'));
assert(negative&&negative.body===2&&negative.nativeMember===1);
selected.push({fileSHA256:negative.h,corpus:'net',saveCode:negative.code,config:negative.config,faceCount:negative.faces.length,wholeProof:'EXP1970-negative',sourceStreamSHA256:negative.stream,expandedSourceSHA256:negative.expanded});
const C=new Map(xz(S+'/EXP1448/checked.json.xz').rows.map(x=>[x.h,x]));
const prior=new Map(['original','net'].flatMap(g=>xz(S+'/EXP2271/'+g+'.json.xz')).map(x=>[x.h,x]));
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
 const k=axis(f64(W0,'axis','v')),flat=v=>v.map((p,i)=>i===k?0n:p);
 const edges=new Map(),loops=new Set(),fins=new Set(),surfaces=new Set(),circles=new Set(),caps=[],walls=[],faceProof=[];
 const ringKey=(p,r)=>p.join(':')+':'+r;
 for(const face of F){
  owned(face,'shell',shells.S.index);owned(face,'front_shell',shells.V.index);
  const surf=N.get(ptr(face,'surface'));require0(surf&&['PLANE','CYLINDER'].includes(surf.name),'nonanalytic surface');
  require0(!surfaces.has(surf.index)&&ptr(surf,'owner')===face.index,'surface owner');surfaces.add(surf.index);
  const planar=surf.name==='PLANE',av=f64(surf,planar?'normal':'axis','v'),ua=f64(surf,'x_axis','v'),p0=f64(surf,'pvec','v');
  require0(axis(av)===k&&sq(ua)===one*one&&dot(av,ua)===0n,'surface frame');
  const m=sense(face,'sense')*sense(surf,'sense'),dir=sign(av[k])*m,center0=flat(p0),r0=planar?null:f64(surf,'radius');
  if(!planar)require0(r0>0n,'bad cylinder radius');
  const LL=chain(ptr(face,'loop'),'LOOP','next');
  require0(planar?LL.length>=2:LL.length===2,'face loop count');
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
   require0(axis(n)===k&&sq(u)===one*one&&dot(n,u)===0n&&r>0n,'circle frame');
   require0(planar?center[k]===p0[k]:r===r0&&eq(flat(center),center0),'ring misses own face');
   const key=ringKey(center,r),w=sign(n[k])*sense(circle,'sense')*fs;
   const R={center:flat(center),z:center[k],r,key,w,edge:edge.index,fin:fin.index,peer:peer.index,loop:loop.index,circle:circle.index};
   rr.push(R);const used=edges.get(edge.index)??[];used.push({...R,face:face.index,type:surf.name});edges.set(edge.index,used);
  }
  if(planar){
   require0(rr.every(v=>v.z===p0[k]),'cap ring levels');
   const outer=rr.filter(v=>v.w===dir),inner=rr.filter(v=>v.w===-dir);
   require0(outer.length===1&&inner.length===rr.length-1,'cap outer/inner winding');
   caps.push({face:face.index,h:p0[k],dir,outer:outer[0],inner,rings:rr});
  }else{
   rr.sort((a,b)=>sign(a.z-b.z));
   const [lo,hi]=rr;
   require0(lo.z<hi.z&&lo.w===m&&hi.w===-m,'cylinder endpoint or rim winding');
   walls.push({face:face.index,m,center:center0,r:r0,lo,hi});
  }
  faceProof.push({face:face.index,surface:surf.index,type:surf.name,dir:planar?dir:m,rings:rr.map(({center,z,r,key,...v})=>v)});
 }
 require0(loops.size===all('LOOP').length&&fins.size===all('FIN').length,'unowned loop or FIN');
 require0(!ptr(B,'surface')&&!ptr(B,'curve')&&!ptr(B,'point')&&!ptr(W[0],'surface')&&!ptr(W[0],'curve')&&!ptr(W[0],'point'),'additional BODY/WORLD geometry chain');
 const geomTypes=['PLANE','CYLINDER','CIRCLE','LINE','POINT','B_CURVE','B_SURFACE','TORUS','CONE','SPHERE','ELLIPSE','SP_CURVE','TRIMMED_CURVE','BLENDED_EDGE','SWEPT_SURF','SPUN_SURF','OFFSET_SURF','INTERSECTION'];
 require0(!g.nodes.some(n=>geomTypes.includes(n.name)&&!surfaces.has(n.index)&&!circles.has(n.index)),'unowned analytic geometry');
 require0(edges.size===E.length&&[...edges.values()].every(v=>v.length===2&&v[0].key===v[1].key&&v[0].fin===v[1].peer&&v[1].fin===v[0].peer&&v[0].face!==v[1].face&&v.filter(q=>q.type==='PLANE').length===1),'nonreciprocal ring roster');
 require0(new Set([...edges.values()].map(v=>v[0].key)).size===edges.size,'coincident distinct rings');
 require0(caps.length===2&&walls.length>=2,'exactly two caps and walls required');
 caps.sort((a,b)=>sign(a.h-b.h));const [lo,hi]=caps;
 require0(lo.dir===-1&&hi.dir===1&&lo.h<hi.h,'cap winding or height');
 const outer=walls.filter(w=>w.m===1),inner=walls.filter(w=>w.m===-1);
 require0(outer.length===1&&inner.length===walls.length-1,'one outer wall and inward bores');
 require0(walls.every(w=>w.lo.z===lo.h&&w.hi.z===hi.h),'wall spans full height');
 const O=outer[0];
 require0(lo.outer.edge===O.lo.edge&&hi.outer.edge===O.hi.edge&&same(lo.inner.map(v=>v.edge),inner.map(w=>w.lo.edge))&&same(hi.inner.map(v=>v.edge),inner.map(w=>w.hi.edge)),'cap loops do not pair with all actual walls');
 let contained=0,pairs=0,area=O.r*O.r;
 for(const hole of inner){
  require0(O.r>hole.r&&sq(sub(O.center,hole.center))<(O.r-hole.r)**2n,'bore crosses outer circle');
  area-=hole.r*hole.r;contained++;
 }
 for(let i=0;i<inner.length;i++)for(let j=i+1;j<inner.length;j++){
  const a=inner[i],b=inner[j];require0(sq(sub(a.center,b.center))>(a.r+b.r)**2n,'bores touch or overlap');pairs++;
 }
 require0(area>0n,'nonpositive cap area');
 const height=hi.h-lo.h,volume=area*height;
 function capArea(f){return f.outer.r*f.outer.r-f.inner.reduce((s,v)=>s+v.r*v.r,0n);}
 require0(capArea(lo)===area&&capArea(hi)===area,'literal cap area mismatch');
 const direct=walls.reduce((s,w)=>s+BigInt(w.m)*w.r*w.r*(w.hi.z-w.lo.z),0n);
 const plane=2n*caps.reduce((s,f)=>s+f.h*f.rings.reduce((r,v)=>r+BigInt(v.w)*v.r*v.r,0n),0n);
 require0(direct===volume&&plane+4n*direct===6n*volume,'independent volume integrals disagree');
 function coeff(v,scale){const z=(v&-v).toString(2).length-1;return {integer:(v>>BigInt(z)).toString(),powerOfTwo:z-scale};}
 const vol=coeff(volume,3222);
 const digest=sha(Buffer.from(JSON.stringify(walls.map(w=>[w.face,w.m,w.center.map(String),String(w.r),String(w.lo.z),String(w.hi.z)]))));
 return {body:bid,regions:regions.map(x=>x.index),solidShell:shells.S.index,voidShell:shells.V.index,faceChain:F.map(x=>x.index),voidFaceChain:V.map(x=>x.index),edgeChain:E.map(x=>x.index),membership,precisionCount:pc.length,precisionDigest:sha(Buffer.from(JSON.stringify(pc))),rings:edges.size,loops:loops.size,fins:fins.size,axis:k,faceProof,
  capRoles:caps.map(f=>({face:f.face,dir:f.dir,outer:f.outer.edge,holes:f.inner.map(v=>v.edge)})),
  wallRoles:walls.map(w=>({face:w.face,m:w.m,lower:w.lo.edge,upper:w.hi.edge})),holeCount:inner.length,contained,pairs,volumeDivPi:vol,volumeMm3:Number(vol.integer)*2**vol.powerOfTwo*Math.PI*1e9,geometryDigest:digest};

}

function negativeWitness(x,g){
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 function get(i,t){const n=N.get(i);assert(n?.name===t&&x.readInt16BE(n.start)===n.type);return n;}
 function ptr(n,k){const s=S.get(n.index+':'+n.name+'.'+k);assert(s&&s.kind==='p');const v=x.readInt16BE(s.start),w=v>0?2:4,id=v>0?v-1:x.readInt16BE(s.start+2)*32767-v-1;assert(v!==0&&s.end-s.start===w&&n.values[k]===id);return id;}
 function f(n,k){const s=S.get(n.index+':'+n.name+'.'+k);assert(s&&['f','v'].includes(s.kind));let out=[];for(let a=s.start;a<s.end;a+=8){const u=x.readBigUInt64BE(a),e=(u>>52n)&2047n,m=u&((1n<<52n)-1n);assert(e!==2047n);let v=e===0n?m:(m+(1n<<52n))<<(e-1n);out.push(u>>63n?-v:v);}return [out,[s.start,s.end]];}
 const edge=get(120,'EDGE'),circle=get(ptr(edge,'curve'),'CIRCLE');assert(circle.index===118);
 const fin=get(ptr(edge,'fin'),'FIN'),peer=get(ptr(fin,'other'),'FIN');
 const faceIds=[fin,peer].map(n=>ptr(get(ptr(n,'loop'),'LOOP'),'face'));assert.deepEqual(faceIds.sort((a,b)=>a-b),[57,124]);
 const pl=get(ptr(get(57,'FACE'),'surface'),'PLANE'),cy=get(ptr(get(124,'FACE'),'surface'),'CYLINDER');
 const [r,rs]=f(circle,'radius'),[q,qs]=f(cy,'radius'),[p,ps]=f(circle,'centre'),[o,os]=f(pl,'pvec'),[n,ns]=f(pl,'normal');
 const one=1n<<1074n,k=n.findIndex(v=>v!==0n);assert(k>=0&&n.filter(v=>v!==0n).length===1&&(n[k]===one||n[k]===-one));
 const radius=r[0]-q[0],dist=(p[k]-o[k])*(n[k]>0n?1n:-1n);
 assert(radius>=1n<<(1074n-58n)&&radius<1n<<(1074n-57n));
 assert(dist<0n&&-dist>=1n<<(1074n-59n)&&-dist<1n<<(1074n-58n));
 return {edge:edge.index,circle:circle.index,capFace:57,wallFace:124,cap:pl.index,wall:cy.index,radiusSpans:[rs,qs],centreSpan:ps,planeOriginSpan:os,planeNormalSpan:ns,radiusBeyond:[-58,-57],negativePlaneSide:[-59,-58]};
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
  const bodies=L.bodies(g);assert(['EXP1964','EXP1970','EXP1970-negative'].includes(q.wholeProof)&&q.sourceStreamSHA256===sha(sb)&&q.expandedSourceSHA256===sha(x));
  assert(!g.header.littleEndian&&!g.unresolved.length&&bodies.length===1&&bodies[0].ptr===2&&bodies[0].type==='solid'&&bodies[0].member===1&&bodies[0].faces===q.faceCount);
  assert(!names.some(n=>/LocalBodies$/i.test(n)||/Config-\d+-Body$/i.test(n)));
  let cert;let refusal;
  try{cert=certify(x,g,2);}catch(e){refusal=e.message;}
  const counter=q.wholeProof==='EXP1970-negative'?negativeWitness(x,g):null;
  if(counter)assert(!cert&&refusal);
  rows.push({h,group,c:A.code,cfg:q.config,faces:q.faceCount,body:bodies[0],stream:sha(sb),expanded:sha(x),schema:g.header.schema,
   selection:sel,directory:{ordinaryPartitionNames:names.filter(n=>/Config-\d+-Partition$/i.test(n)).length,localBodiesNames:0,legacyBodyNames:0},priorCertificate:q.wholeProof,cert:cert??null,refusal:refusal??null,counter});
 }
}
assert.equal(wanted.size,0);
const passed=rows.filter(v=>v.cert).map(v=>v.h.slice(0,8)).sort();
assert.deepEqual(passed,['23e429a7','317b2231','76b42426','81c8502a']);
console.log(JSON.stringify(rows.sort((a,b)=>a.h.localeCompare(b.h))));
