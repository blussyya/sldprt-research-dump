const {membership:q,frames,prior,singleKinds}=JSON.parse(fs.readFileSync(MAN));let result=null;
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
 const F=get(SH,'face','FACE'),S0=get(F,'surface','CONE'),L0=get(F,'loop','LOOP');
 assert(ptr(SH,'front_face')===F.index&&ptr(F,'shell')===SH.index&&ptr(F,'front_shell')===SH.index);
 assert(ptr(SH,'body')===body.index&&ptr(SH,'region')===R.index&&ptr(S0,'owner')===F.index&&ptr(L0,'face')===F.index);
 assert(F.index+offset===old.faces[0].face&&S0.index+offset===old.faces[0].support);
 no(F,'next','previous','next_front','previous_front');no(L0,'next');
 const es=walk(ptr(body,'edge'),'EDGE','next','previous',e=>ptr(e,'owner')===body.index),
       vs=walk(ptr(body,'vertex'),'VERTEX','next','previous',v=>ptr(v,'owner')===body.index);
 assert([3,4].includes(es.length)&&vs.length===es.length);
 const A=val(S0,'axis'),X=val(S0,'x_axis'),O=val(S0,'pvec'),[RR]=val(S0,'radius',1),
       [ss]=val(S0,'sin_half_angle',1),[cc]=val(S0,'cos_half_angle',1),nn=sq(A);
 assert(nn>0n&&sq(X)>0n&&cc>0n&&RR>=0n&&ss!==0n);
 const root=isqrt(nn),upper=root*root===nn?root:root+1n;
 function radical(s,k){
   if(!s||!k||sign(s)===sign(k))return sign(s+k);
   const w=s*s-k*k*nn;return sign(s)*sign(w);
 }
 function residual(rhs,T,s){
   const a0=rhs*cc*cc-RR*RR*nn*cc*cc-T*T*s*s,b0=2n*RR*T*s*cc;
   const rSign=radical(T*s,RR*cc),resSign=radical(a0,-b0);
   const q0=a0-b0*root,q1=a0-b0*upper;
   assert(sign(q0)===resSign||sign(q1)===resSign||(!q0&&!q1&&!resSign));
   let absBin=null;
   if(q0&&q1&&sign(q0)===sign(q1)){
     const q=bin(q0,U*U*nn*cc*cc),w=bin(q1,U*U*nn*cc*cc);absBin=[Math.min(q[0],w[0]),Math.max(q[1],w[1])];
   }
   return {radiusSign:rSign,residualSign:resSign,absSquaredRadialResidualMetres2Power:absBin};
 }
 function pt(v){
   const w=get(v,'point','POINT');assert(ptr(w,'owner')===v.index);
   const P=val(w,'pvec'),q=subtract(P,O),T=dot(q,A),rad=sq(cross(q,A));
   assert(rad===sq(q)*nn-T*T);
   return {index:v.index,point:w.index,P,storedLaw:residual(rad,T,ss),reverseSlopeControl:residual(rad,T,-ss)};
 }
 const pos=new Map(vs.map(v=>[v.index,pt(v)])), by=new Set(), out=[];
 const finStart=ptr(L0,'fin');let i=finStart;
 do{
   const f=N.get(i),o=get(f,'other','FIN'),e=get(f,'edge','EDGE'),c=N.get(ptr(e,'curve'));
   assert(c&&['LINE','CIRCLE'].includes(c.name)&&ptr(c,'owner')===e.index&&ptr(e,'owner')===body.index&&ptr(o,'edge')===e.index&&ptr(o,'other')===f.index);
   assert(ptr(f,'loop')===L0.index&&sense(ch(f,'sense'))===-sense(ch(o,'sense'))&&[f.index,o.index].includes(ptr(e,'fin')));
   no(f,'curve');no(o,'curve','loop','forward','backward');
   const a=pos.get(ptr(o,'vertex')),b0=pos.get(ptr(f,'vertex'));assert(a&&b0&&a!==b0);
   const fwd=get(f,'forward','FIN');assert(ptr(fwd,'backward')===f.index&&ptr(get(fwd,'other','FIN'),'vertex')===b0.index);
   assert(!by.has(e.index));by.add(e.index);
   let fit;
   if(c.name==='CIRCLE'){
     const C=val(c,'centre'),n=val(c,'normal'),x0=val(c,'x_axis'),[r]=val(c,'radius',1),d=subtract(C,O),T=dot(d,A);
     assert(r>0n&&!zero(n));
     const axialPlane=zero(cross(n,A)),coaxial=zero(cross(d,A));
     fit={axialPlane,coaxial,unitFrame:sq(n)===Q&&sq(x0)===Q&&dot(n,x0)===0n,
       wholeCircleUnderConeLaw:axialPlane&&coaxial?residual(r*r*nn,T,ss):null,
       vertexOnLiteralCircle:[a,b0].map(({P})=>{const w=subtract(P,C);return !dot(w,n)&&sq(w)===r*r;})};
   }else{
     const C=val(c,'pvec'),D=val(c,'direction');assert(!zero(D));
     const z0=subtract(C,O),t0=dot(z0,A),t1=dot(D,A),p0=cross(z0,A),p1=cross(D,A),k=cc*cc;
     const p=[sq(p0)*k-RR*RR*nn*k-t0*t0*ss*ss,2n*dot(p0,p1)*k-2n*t0*t1*ss*ss,sq(p1)*k-t1*t1*ss*ss],
           q=[-2n*RR*t0*ss*cc,-2n*RR*t1*ss*cc,0n];
     const fullLinePolynomialIdentity=p.every((v,i)=>!radical(v,q[i]));
     fit={fullLinePolynomialIdentity,vertexOnLiteralLine:[a,b0].map(({P})=>zero(cross(subtract(P,C),D)))};
   }
   out.push({edge:e.index,curve:c.index,type:c.name,activeFin:f.index,unloopedFin:o.index,
     vertices:[a.index,b0.index],fit});i=fwd.index;
 }while(i!==finStart);
 assert(es.length===out.length&&es.every(e=>by.has(e.index))&&g.nodes.filter(n=>n.name==='FIN').length===2*es.length);
 const points=[...pos.values()].map(({P,...v})=>v);
 return {rawBody:body.index,selectedTransportBody:body.index+offset,rawFace:F.index,support:S0.index,axisUnit:nn===Q,
         exactFrame:nn===Q&&sq(X)===Q&&dot(A,X)===0n,bounds:out,points};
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
 assert(rows.length===10&&rows.every(r=>r.points.some(v=>v.storedLaw.residualSign)&&
    r.bounds.filter(v=>v.type==='LINE').every(v=>!v.fit.fullLinePolynomialIdentity&&v.fit.vertexOnLiteralLine.every(x=>!x))));
 result={h,config:cfg,code:A.code,primary:hash(head),stream:hash(lb),singleKinds,selectedSheetRows:rows};
}
assert(result);console.log(JSON.stringify(result));
