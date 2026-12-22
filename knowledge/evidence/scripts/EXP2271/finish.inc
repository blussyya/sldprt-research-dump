 const all=g.nodes.filter(n=>n.name==='B_SURFACE');
 function reason(k){emit(k);return k;}
 const NULL='c2bc928f996e0000';
 for(const b of all){
  emit('B_SURFACE present');
  const p=pointer(b,'nurbs'),n=N.get(p?.value);
  if(n?.name!=='NURBS_SURF'){reason('nurbs target refused');continue;}
  if(!owned(n,b,'nurbs')){reason('ambiguous nurbs owner');continue;}
  const f=N.get(pointer(b,'owner')?.value);
  const directFace=f?.name==='FACE'&&pointer(f,'surface')?.value===b.index?f.index:null;
  for(const a of ['u','v']){
   emit('axis candidates');
   const d=scalar(n,a+'_degree','n'),v=scalar(n,'n_'+a+'_vertices','d'),k=scalar(n,'n_'+a+'_knots','d'),periodic=scalar(n,a+'_periodic','l');
   const M=array(n,a+'_knot_mult','KNOT_MULT','mult','n'),K=array(n,a+'_knots','KNOT_SET','knots','f');
   if(!M||!K){reason('typed array refused');continue;}
   if(!owned(M.t,n,a+'_knot_mult')||!owned(K.t,n,a+'_knots')){reason('ambiguous array owner');continue;}
   if(!Number.isInteger(d)||!Number.isInteger(v)||!Number.isInteger(k)||periodic===null||!(0<d&&d<v&&k>=2)){
    reason('declared metadata refused');continue;
   }
   if(M.v.length!==K.v.length||k>K.v.length){
    reason('physical/declared extent refused');continue;
   }
   const kw=Array.from({length:K.v.length},(_,i)=>xt.subarray(K.extent[0]+8*i,K.extent[0]+8*i+8).toString('hex'));
   const x=K.v.slice(0,k),m=M.v.slice(0,k);
   if(!x.every((y,i)=>Number.isFinite(y)&&(!i||y>x[i-1]))||
      !m.every(y=>Number.isInteger(y)&&y>0&&y<=d+1)){
    reason('finite/increasing core refused');continue;
   }
   const expanded=m.reduce((a,b)=>a+b,0);
   if(expanded!==v+d+1){reason('expanded count refused');continue;}
   const tail=K.v.length-k;
   if(!tail){reason(periodic?'unpadded periodic count':'unpadded count');continue;}
   const z=kw.slice(k),mu=M.v.slice(k);
   const literalZero=z.every(w=>w==='0000000000000000'||w==='8000000000000000');
   const sentinel=z.every(w=>w===NULL);
   const mixed=!literalZero&&!sentinel&&z.every(w=>[NULL,'0000000000000000','8000000000000000'].includes(w));
   let state;
   if(!mu.every(x=>x===0))state='nonzero/null multiplicity tail';
   else if(sentinel)state=periodic?'strict periodic sentinel tail':'strict nonperiodic sentinel tail';
   else if(literalZero)state='numeric-zero tail';
   else if(mixed)state='mixed sentinel/numeric-zero tail';
   else state='other knot tail';
   reason(state);
   function admissible(kk,m0,nk){
    if(nk<2||nk>kk.length||nk>m0.length||m0.length!==kk.length)return false;
    const core=kk.slice(0,nk).map(w=>w===NULL?null:Buffer.from(w,'hex').readDoubleBE());
    return core.every((y,i)=>Number.isFinite(y)&&(!i||y>core[i-1]))&&
      m0.slice(0,nk).every(y=>Number.isInteger(y)&&y>0&&y<=d+1)&&
      m0.slice(0,nk).reduce((a,b)=>a+b,0)===v+d+1&&
      kk.slice(nk).every(w=>w===NULL)&&m0.slice(nk).every(y=>y===0);
   }
   const r0=q=>q.slice(1).concat(q.slice(0,1)),r1=q=>q.slice(-1).concat(q.slice(0,-1));
   const controls=[admissible(r0(kw),M.v,k),admissible(r1(kw),M.v,k),
     admissible(kw,r0(M.v),k),admissible(kw,r1(M.v),k),admissible(kw,M.v,k+1),admissible(kw,M.v,k-1)];
   const accept=state.startsWith('strict');
   assert.equal(admissible(kw,M.v,k),accept);
   rows.push({surface:b.index,nurbs:n.index,directFace,axis:a,degree:d,controls:v,declared:k,
      physical:K.v.length,expanded,periodic,state,knots:[K.t.index,...K.extent],
      multiplicities:[M.t.index,...M.extent],knotsRef:[K.p.start,K.p.end],
      multRef:[M.p.start,M.p.end],controlsRejected:controls.map(x=>!x)});
  }
 }
 return {counts,rows};
}
const out=[];
const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.map(q=>[q.h,q]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=wanted.get(h);
 if(!q)continue;wanted.delete(h);
 const cfg=q.sel?.selected;
 if(cfg===null||cfg===undefined)continue;
 const A=L.archive(raw);
 assert.equal(+A.code,+q.code);
 const names=A.names.filter(n=>{
  const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
  return m&&Number(m[1]??0)===cfg;
 });
 const result={h,group:q.group,code:+q.code,config:cfg};
 out.push(result);
 if(names.length!==1){result.status=names.length?'multipleOrdinaryPrimary':'noOrdinaryPrimary';continue;}
 const stream=A.read(names[0]),s=P.sections(stream,0,codec);
 if(s.error||!s.out?.length||s.out[0].kind!=='partition'){result.status='unsupportedOrdinaryFrame';continue;}
 const bytes=Buffer.from(s.out[0].body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){
    result.status='unsupportedNativeTransmit';continue;
 }
 result.status='complete';
 result.digest=sha(bytes);result.streamDigest=sha(stream);
 Object.assign(result,inspect(bytes,g));
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
