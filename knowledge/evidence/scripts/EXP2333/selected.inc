const {membership:q,frames,prior}=JSON.parse(fs.readFileSync(MAN));let result=null;
const U=exact(1),Q=U*U,zero=a=>!a.some(Boolean),sq=a=>dot(a,a),bin=(a,d)=>{
 if(!a)return null;a=a<0n?-a:a;let k=a.toString(2).length-d.toString(2).length;
 if(k<0?(a<<BigInt(-k))<d:a<(d<<BigInt(k)))k--;return [k,k+1];
};
function isqrt(n){
 assert(n>0n);let h=1n<<BigInt(Math.ceil(n.toString(2).length/2));
 for(;;){const q=(h+n/h)/2n;if(q>=h){assert(h*h<=n&&(h+1n)*(h+1n)>n);return h;}h=q;}
}
function audit(g,x,b,offset,old){
 const N=new Map(g.nodes.map(n=>[n.index,n])),sps=new Map(g.spans.map(s=>[s.node+':'+s.label,s])),j0=g.spans.filter(s=>s.label==='node_index');
 assert(j0.length===g.nodes.length);
 const ns=new Map(g.nodes.map((n,i)=>[n.index,j0[i]]));
 const read=(a,z)=>{const n=x.readInt16BE(a);if(n>0){assert(z-a===2);return n-1;}
  const k=x.readInt16BE(a+2);assert(n<0&&k>0&&z-a===4);return k*32767-n-1;};
 const field=(n,k,t,l)=>{const s=sps.get(n.index+':'+n.name+'.'+k),j=ns.get(n.index);
  assert(s?.kind===t&&s.start>=n.start&&s.end<=n.end&&(!l||s.end-s.start===l),n.name+'.'+k);
  assert(read(j.start,j.end)===n.index&&x.readInt16BE(n.start)===n.type);return s;};
 const ptr=(n,k)=>{const s=field(n,k,'p'),r=read(s.start,s.end);assert.equal(r,n.values[k]);return r;};
 const get=(n,k,t)=>{const z=N.get(ptr(n,k));assert.equal(z?.name,t);return z;};
 const ch=(n,k)=>{const r=String.fromCharCode(x[field(n,k,'c',1).start]);assert.equal(r,n.values[k]);return r;};
 const no=(n,...ks)=>{for(const k of ks)assert.equal(ptr(n,k),0);};
 const val=(n,k,l=3)=>{const s=field(n,k,l===1?'f':'v',8*l);return [n.values[k]].flat().map((v,i)=>{
  const p=s.start+i*8;assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(p))&&x.readBigUInt64BE(p)!==0xc2bc928f996e0000n);
  return exact(v);
 });};
 const walk=(h,t,next,prev,good)=>{const seen=new Set,out=[];for(let i=h,p=0;i;){
  const n=N.get(i);assert(n?.name===t&&!seen.has(i)&&good(n));if(prev)assert(ptr(n,prev)===p);
  seen.add(i);out.push(n);p=i;i=ptr(n,next);
 }return out;};
 const body=N.get(b.ptr),R=get(body,'region','REGION'),SH=get(R,'shell','SHELL');
 assert(ch(R,'type')==='V'&&ptr(R,'body')===body.index&&ptr(body,'shell')===SH.index);
 no(R,'next','previous');no(SH,'next','edge','vertex');
 const F=get(SH,'face','FACE'),S0=get(F,'surface','SPUN_SURF'),L0=get(F,'loop','LOOP'),p=get(S0,'profile','CIRCLE');
 assert(ptr(SH,'front_face')===F.index&&ptr(F,'shell')===SH.index&&ptr(F,'front_shell')===SH.index);
 assert(ptr(SH,'body')===body.index&&ptr(SH,'region')===R.index&&ptr(S0,'owner')===F.index&&ptr(L0,'face')===F.index);
 assert(F.index+offset===old.faces[0].face&&S0.index+offset===old.faces[0].support);
 no(F,'next','previous','next_front','previous_front');no(L0,'next');
 const es=walk(ptr(body,'edge'),'EDGE','next','previous',e=>ptr(e,'owner')===body.index),vs=walk(ptr(body,'vertex'),'VERTEX','next','previous',v=>ptr(v,'owner')===body.index);
 assert(es.length===4&&vs.length===4);
 const nullProfileBounds=['start_param','end_param'].map(k=>{
  const s=field(S0,k,'f',8);assert(S0.values[k]===null&&x.readBigUInt64BE(s.start)===0xc2bc928f996e0000n);
  return [s.start,s.end];
 });
 const storedSenses={face:ch(F,'sense'),surface:ch(S0,'sense'),profile:ch(p,'sense')};
 const A=val(S0,'axis'),Sx=val(S0,'x_axis'),B=val(S0,'base'),C0=val(p,'centre'),PN=val(p,'normal'),PX=val(p,'x_axis'),[r]=val(p,'radius',1);
 assert([A,Sx,PN,PX].every(k=>sq(k)===Q)&&dot(A,Sx)===0n&&dot(PN,PX)===0n&&dot(A,PN)===0n&&r>0n);
 const c0=subtract(C0,B),z0=dot(c0,A),R2=sq(c0)*Q-z0*z0, MR=isqrt(R2);
 assert(dot(c0,PN)===0n&&MR*MR===R2&&MR>r*U);
 const MO=B.map((v,i)=>v*Q+z0*A[i]); // Central torus origin at denominator U³.
 const RT=R2*Q,rt=r*r*Q*Q;
 function residual(E){
  const norm=sq(E),az=dot(E,A);
  return (norm+RT-rt)**2n*Q-4n*RT*(norm*Q-az*az);
 }
 const i0=ptr(L0,'fin'), active=new Set, inactive=new Set, esSeen=new Set, positions=new Map, out=[];
 let idx=i0;
 do{
  const a=N.get(idx),o=get(a,'other','FIN'),E=get(a,'edge','EDGE'),C=get(E,'curve','CIRCLE');
  assert(a?.type===17&&!active.has(idx)&&!inactive.has(o.index)&&!esSeen.has(E.index));
  active.add(idx);inactive.add(o.index);esSeen.add(E.index);
  assert(ptr(a,'loop')===L0.index&&ptr(o,'other')===a.index&&ptr(o,'edge')===E.index&&ptr(E,'owner')===body.index&&ptr(C,'owner')===E.index);
  const orientation=sense(ch(a,'sense'));
  assert(sense(ch(o,'sense'))===-orientation&&ptr(E,'fin')===(orientation===1?a.index:o.index));
  no(a,'curve');no(o,'curve','loop','forward','backward');
  const n=val(C,'normal'),X=val(C,'x_axis'),P=val(C,'centre'),[r0]=val(C,'radius',1);
  const d=subtract(P,B),z=dot(A,d),dz=z-z0,rad2=sq(d)*Q-z*z;
  assert(sq(n)>0n&&sq(X)>0n&&dot(n,X)===0n&&r0>0n);
  const fwd=get(a,'forward','FIN');assert(ptr(fwd,'backward')===a.index&&ptr(get(fwd,'other','FIN'),'vertex')===ptr(a,'vertex'));
  const type=zero(cross(n,A))?'latitude':dot(n,A)===0n?'meridianCandidate':'unknown';
  const ringQuartic=(r0*r0*Q+R2+dz*dz-r*r*Q)**2n-4n*r0*r0*Q*R2;
  const eqPlane=type==='meridianCandidate'&&dot(d,n)===0n&&dz===0n;
  const exactMeridian=eqPlane&&rad2===R2&&r0===r;
  let verdict,carrierWitness,rawCardinal=null;
  if(type==='latitude'){
   assert(zero(cross(d,A))&&ringQuartic!==0n);
   verdict='entire latitude circle misses';
   carrierWitness={sign:sign(ringQuartic),binMetres4:bin(ringQuartic,U**8n)};
  }else if(type==='meridianCandidate'){
   assert(r0===r&&dz===0n);
   const point=P.map((p,i)=>p*Q+r*A[i]*U-MO[i]),more=P.map((p,i)=>p*Q-r*A[i]*U-MO[i]);
   const rep=residual(point);
   assert(rep===residual(more)&&rep===(rad2-R2)**2n*U**6n);
   if(exactMeridian){
    assert(sq(n)===Q&&sq(X)===Q&&rep===0n);
    verdict='complete native meridian carrier';
   }else{
    assert(rep>0n&&rad2>R2&&!eqPlane);
    verdict='off-axis meridian circle has no shared open arc';
   }
   carrierWitness={sign:sign(rep),binMetres4:bin(rep,U**14n)};
   const cross0=cross(n,X);
   rawCardinal=[X.map(v=>v*U),cross0].flatMap(v=>[1n,-1n].map(k=>{
    const q=P.map((p,i)=>p*Q+k*r0*v[i]-MO[i]),g=residual(q);
    return {sign:sign(g),binMetres4:bin(g,U**14n)};
   }));
   assert(exactMeridian?rawCardinal.every(x=>x.sign===0):rawCardinal.some(x=>x.sign!==0));
  }else assert(false,'unexpected selected CIRCLE orientation');
  const test=[o,a].map(fin=>{
   const v=get(fin,'vertex','VERTEX'), p0=get(v,'point','POINT'),q=val(p0,'pvec');
   assert(ptr(v,'owner')===body.index&&ptr(p0,'owner')===v.index);
   if(positions.has(v.index))assert(eq(positions.get(v.index),q));else positions.set(v.index,q);
   const V=subtract(q,P),rd=sq(V)-r0*r0,dp=dot(V,n),F=residual(q.map((z,i)=>z*Q-MO[i]));
   let radialGap=null;
   if(rd&&dp===0n){
    const m=isqrt(sq(V)), k=m*m===sq(V)?m:m+1n;
    const bz=[bin(rd,(m+r0)*U),bin(rd,(k+r0)*U)];
    radialGap=[Math.min(...bz.map(b=>b[0])),Math.max(...bz.map(b=>b[1]))];
   }
   return {temporaryPoint:type==="latitude"?{words:q.map(String),zeroSigns:p0.values.pvec.map(v=>Object.is(v,-0)?"-":"+")}:null,vertex:v.index,point:p0.index,planeDotSign:sign(dp),radiusSquaredDifferenceSign:sign(rd),
           radiusSquaredDifferenceMetres2:bin(rd,Q),radialGapMetres:radialGap,
           spunQuarticSign:sign(F),spunQuarticBinMetres4:bin(F,U**14n)};
  });
  out.push({edge:E.index,mergedEdge:E.index+offset,circle:C.index,active:a.index,unlooped:o.index,type,verdict,
           temporaryRing:type==="latitude"?{centre:P.map(String),centreZeroSigns:C.values.centre.map(v=>Object.is(v,-0)?"-":"+"),radius:String(r0),normal:n.map(String),normalZeroSigns:C.values.normal.map(v=>Object.is(v,-0)?"-":"+"),normalUnit:sq(n)===Q,xAxisUnit:sq(X)===Q}:null,literalCircleOrthonormal:sq(n)===Q&&sq(X)===Q,circleSense:ch(C,'sense'),activeFinSense:ch(a,'sense'),carrierWitness,rawCardinal,order:test});
  idx=fwd.index;
 }while(idx!==i0);
 assert(out.length===4&&es.every(e=>esSeen.has(e.index))&&positions.size===4&&vs.every(v=>positions.has(v.index)));
 assert(g.nodes.filter(n=>n.type===17).length===8&&g.nodes.filter(n=>n.type===15).length===1&&g.nodes.filter(n=>n.type===14).length===1);
 assert(out.filter(q=>q.type==='latitude').length===2&&out.filter(q=>q.verdict==='complete native meridian carrier').length===1);
 assert(out.find(q=>q.verdict==='complete native meridian carrier').order.every(p=>!p.planeDotSign&&p.radiusSquaredDifferenceSign!==0));
 return {temporaryFixed:{axis:A.map(String),base:B.map(String),centralAxial:String(z0),profileRadius:String(r),torusMajorScaled:String(MR),scale:String(U)},body:body.index,selectedTransportBody:body.index+offset,face:F.index,selectedTransportFace:F.index+offset,
         region:R.index,shell:SH.index,support:S0.index,profile:p.index,openSheetType:b.type,nullProfileBounds,storedSenses,rims:out};
}
for(const name of fs.readdirSync(FIX,{recursive:true})){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(FIX,name)),h=hash(raw);if(h!==q.h)continue;
 assert(!result);
 const A=L.archive(raw),src=k=>{const j=A.exact(k);return j?A.read(j).toString('base64'):null;};
 const cfg=L.select(A,JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
   input:JSON.stringify({[h]:{code:A.code,cmgr:src('CMgr'),header:src('CMgrHdr2')}})}))[h]);
 assert.deepEqual(cfg,q.sel);assert(cfg.selected===0&&A.code===q.code);
 const choose=re=>{const a=A.names.filter(n=>re.test(n));assert(a.length===1);return a[0];};
 const primary=choose(/^(?:Contents\/)?Config-0-Partition$/i),loc=choose(/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i),
       head=A.read(primary),lb=A.read(loc);
 const routes=L.sourceRows({...A,names:[primary,loc],read(n){assert([primary,loc].includes(n));return n===loc?lb:head;}},{ids:[0]},false).get(0);
 assert(routes.primary.length===1&&routes.local.length===frames.length&&routes.primary[0].rows.every(x=>!x.faces));
 const selected=L.graphSections(routes,'native');assert(selected.M.faces.length===q.native.faces&&selected.M.bodies.length===q.native.bodies);
 let off=routes.primary[0].parsed.nodes.reduce((m,r)=>Math.max(m,r.index),0);
 const rows=[];
 for(const r of frames){
  const sec=routes.local[r.frame],b=sec.rows;
  const want=prior.find(x=>b.some(v=>v.ptr+off===x.body));
  if(want){
   const [a,z]=r.offsets;assert(hash(lb)===r.streamDigest&&z===a+4+lb.readUInt32LE(a));
   const y=P.sections(lb.subarray(0,z),a,codec);
   assert(!y.error&&y.out.length===1&&y.out[0].kind==='plain');
   const x=Buffer.from(y.out[0].body),g=X.parse(x,true);
   assert(hash(x)===r.expandedDigest&&g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian);
   const nb=L.bodies(g);assert.deepEqual(nb,b);assert(b.length===1&&b[0].type==='sheet'&&b[0].member===1);
   assert(selected.M.faces.filter(f=>f.body===want.body).length===1);
   rows.push({frame:r.frame,expanded:hash(x),offset:r.offsets,...audit(g,x,b[0],off,want)});
  }
  off+=sec.parsed.nodes.reduce((m,n)=>Math.max(m,n.index),0);
 }
 assert(rows.length===4);
 const vertexSigns={positive:0,negative:0};
 for(const f of rows)for(const p of new Map(f.rims.flatMap(r=>r.order).map(v=>[v.vertex,v])).values()){
  assert(p.spunQuarticSign!==0);vertexSigns[p.spunQuarticSign>0?'positive':'negative']++;
 }
 assert.deepEqual(vertexSigns,{positive:4,negative:12});
 result={h,config:cfg,code:A.code,primary:hash(head),stream:hash(lb),vertexSigns,selectedSheetRows:rows};
}
assert(result);console.log(JSON.stringify(result));
