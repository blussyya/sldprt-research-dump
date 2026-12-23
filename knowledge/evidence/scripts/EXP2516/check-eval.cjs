'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const W=path.resolve(process.argv[1]),S=W+'/research/knowledge/evidence/scripts',R=W+'/reader-7fc7a2e';
const X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition'),L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const load=p=>JSON.parse(fs.readFileSync(p)),xz=p=>JSON.parse(execFileSync('xz',['-dc',p],{maxBuffer:64<<20}));
const priorWhole=new Map(xz(S+'/EXP1576/proof.json.xz').map(r=>[r.h,r]));
const selected=load(S+'/EXP2082/inventory.json').solids.filter(x=>['sphere','torus'].includes(x.family));
assert.equal(selected.length,5);
const C=new Map(xz(S+'/EXP1448/checked.json.xz').rows.map(x=>[x.h,x]));
const prior=new Map(['original','net'].flatMap(g=>xz(S+'/EXP2271/'+g+'.json.xz')).map(x=>[x.h,x]));
const sha=b=>createHash('sha256').update(b).digest('hex');
const CV=path.resolve(process.argv[2]);
assert.equal(execFileSync('git',['-C',CV,'rev-parse','HEAD'],{encoding:'utf8'}).trim(),'29b54fff23a80b33164b46e35e5e264756f226fb');
const evalBytes=fs.readFileSync(CV+'/src/geom/eval.js'),evalBlob=createHash('sha1').update(Buffer.concat([Buffer.from('blob '+evalBytes.length+'\0'),evalBytes])).digest('hex');
assert.equal(evalBlob,'e9400a94f969eb4e2608d6c7013493293da0e799');
const gm={exports:{}};new Function('module','exports',evalBytes.toString('utf8'))(gm,gm.exports);const G=gm.exports;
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
 require0(F.length===1&&E.length===0&&all('LOOP').length===0&&all('FIN').length===0,'not one untrimmed face');
 const face=F[0];owned(face,'shell',shells.S.index);owned(face,'front_shell',shells.V.index);require0(!ptr(face,'loop'),'trimmed whole-surface face');
 const s=N.get(ptr(face,'surface'));require0(s&&['SPHERE','TORUS'].includes(s.name)&&x.readInt16BE(s.start)===s.type&&ptr(s,'owner')===face.index,'not directly owned closed analytic surface');
 require0(sense(face,'sense')*sense(s,'sense')===1,'inward whole-surface sense');
 const geo=['PLANE','CYLINDER','CIRCLE','LINE','POINT','B_CURVE','B_SURFACE','TORUS','CONE','SPHERE','ELLIPSE','SP_CURVE','TRIMMED_CURVE','BLENDED_EDGE','SWEPT_SURF','SPUN_SURF','OFFSET_SURF','INTERSECTION'];
 require0(!g.nodes.some(n=>geo.includes(n.name)&&n.index!==s.index)&&!ptr(B,'surface')&&!ptr(B,'curve')&&!ptr(B,'point')&&!ptr(W[0],'surface')&&!ptr(W[0],'curve')&&!ptr(W[0],'point'),'additional native geometry');
 const a=f64(s,'axis','v'),u=f64(s,'x_axis','v'),c=f64(s,'centre','v'),k=axis(a),j=axis(u);
 require0(k!==j&&dot(a,u)===0n,'nonperpendicular reference frame');
 const axes={axis:k,axisSign:sign(a[k]),x:j,xSign:sign(u[j])};
 const sphere=s.name==='SPHERE',r=f64(s,sphere?'radius':'minor_radius'),R=sphere?null:f64(s,'major_radius');
 require0(r>0n&&(sphere||R>r),'degenerate or self-intersecting whole surface');
 function coeff(v,scale){const z=(v&-v).toString(2).length-1;return {integer:(v>>BigInt(z)).toString(),powerOfTwo:z-scale};}
 const vol=sphere?coeff(8n*r*r*r,3222):coeff(12n*R*r*r,3222);
 const power=sphere?1:2;
 const along=(p,v,d)=>p.map((x,i)=>x+v[i]*d/one);
 function representable(v){
   if(v===0n)return true;
   const t=v<0n?-v:v,high=t.toString(2).length-1,z=(t&-t).toString(2).length-1;
   return high<=2097&&high-z<53;
 }
 const derived=[];
 function add(label,list){const v=list.map(x=>representable(x));const mm=list.map(x=>representable(x*1000n));derived.push({label,count:list.length,exactBinary64:v,exactMillimetreBinary64:mm,digest:sha(Buffer.from(JSON.stringify(list.map(String))))});}
 if(sphere){
  add('northPole',along(c,a,r));add('southPole',along(c,a,-r));
 }else{
  for(const m of [-1n,1n]){
   add('meridianCentre'+m.toString(),along(c,u,m*R));
   for(const n of [-1n,1n])add('corner'+m.toString()+','+n.toString(),along(c,u,m*(R+n*r)));
  }
  add('innerParallelRadius',[R-r]);add('outerParallelRadius',[R+r]);
 }
 const bad=derived.reduce((z,v)=>z+v.exactBinary64.filter(x=>!x).length,0),mmBad=derived.reduce((z,v)=>z+v.exactMillimetreBinary64.filter(x=>!x).length,0);
 const sv=s.values,model=sphere?{type:'sphere',c:sv.centre,a:G.unit(sv.axis),x:G.unit(sv.x_axis),r:sv.radius}:{type:'torus',c:sv.centre,a:G.unit(sv.axis),x:G.unit(sv.x_axis),R:sv.major_radius,r:sv.minor_radius};
 function asInteger(v){const b=Buffer.alloc(8);b.writeDoubleBE(v);const w=b.readBigUInt64BE(),e=(w>>52n)&2047n,m=w&((1n<<52n)-1n);assert(e!==2047n);const n=e===0n?m:(m+(1n<<52n))<<(e-1n);return w>>63n?-n:n;}
 function bin(v){if(v===0n)return null;const t=v<0n?-v:v;return t.toString(2).length-1-1074;}
 const corners=[];
 for(const i of [0,1,2])for(const j of (sphere?[-1,1]:[0,1,2])){
    const u0=i*Math.PI,v0=sphere?j*Math.PI/2:j*Math.PI;
    const target=sphere?along(c,a,BigInt(j)*r):along(c,u,(i%2?-1n:1n)*(R+(j%2?-1n:1n)*r));
    const actual=G.surfaceEval(model,u0,v0).p.map(asInteger),errs=actual.map((p,k)=>p-target[k]);
    corners.push({uHalfTurns:i,vQuarterTurns:sphere?j:2*j,targetRepresentable:target.map(representable),errorBins:errs.map(bin)});
 }
 const actualCornerAudit={corners,componentCount:corners.length*3,
     representableTargetErrors:corners.reduce((n,v)=>n+v.errorBins.filter((x,i)=>x!==null&&v.targetRepresentable[i]).length,0),
     nonrepresentableTargetErrors:corners.reduce((n,v)=>n+v.errorBins.filter((x,i)=>x!==null&&!v.targetRepresentable[i]).length,0)};

 return {body:bid,regions:regions.map(x=>x.index),solidShell:shells.S.index,voidShell:shells.V.index,face:face.index,surface:s.index,type:s.name,membership,
  precisionCount:pc.length,precisionDigest:sha(Buffer.from(JSON.stringify(pc))),axes,volumeSixOverPiPower:{power,...vol},volumeMm3:Number(vol.integer)*2**vol.powerOfTwo*Math.PI**power*1e9/6,
  derivedSeamSites:derived,nonrepresentableNativeScalars:bad,nonrepresentableMillimetresScalars:mmBad,
  geometryDigest:sha(Buffer.from(JSON.stringify([c.map(String),a.map(String),u.map(String),String(r),R===null?null:String(R)]))),actualCornerAudit};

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
  const bodies=L.bodies(g);assert(q.wholeProof==='EXP1576'&&q.faceCount===1);
  assert(!g.header.littleEndian&&!g.unresolved.length&&bodies.length===1&&bodies[0].ptr===2&&bodies[0].type==='solid'&&bodies[0].member===1&&bodies[0].faces===q.faceCount);
  assert(!names.some(n=>/LocalBodies$/i.test(n)||/Config-\d+-Body$/i.test(n)));
  let cert;let refusal;
  try{cert=certify(x,g,2);}catch(e){refusal=e.message;}
  const whole=priorWhole.get(h);assert(whole&&whole.rawSolidBody===2&&whole.config===q.config&&whole.code===q.saveCode&&cert&&cert.face===whole.rawFace&&whole.status===(q.family==='sphere'?'exact whole sphere solid':'exact whole ring-torus solid'));
  rows.push({h,group,c:A.code,cfg:q.config,faces:q.faceCount,body:bodies[0],stream:sha(sb),expanded:sha(x),schema:g.header.schema,
   selection:sel,directory:{ordinaryPartitionNames:names.filter(n=>/Config-\d+-Partition$/i.test(n)).length,localBodiesNames:0,legacyBodyNames:0},priorCertificate:q.wholeProof,cert:cert??null,refusal:refusal??null});
 }
}
assert.equal(wanted.size,0);
const passed=rows.filter(v=>v.cert).map(v=>v.h.slice(0,8)).sort();
assert.deepEqual(passed,['03b72028','4811427e','55877f0d','7a8913cb','f2981cb6']);
console.log(JSON.stringify(rows.sort((a,b)=>a.h.localeCompare(b.h))));
