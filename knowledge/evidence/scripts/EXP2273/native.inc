const scope=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.map(q=>[q.h,q]));
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(k=>k==='.git'||k==='not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=scope.get(h);
 if(!q)continue;scope.delete(h);
 const A=L.archive(raw);
 assert.equal(+A.code,q.code);
 const names=A.names.filter(n=>{const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);return m&&Number(m[1]??0)===q.config;});
 assert.equal(names.length,1);
 const stream=A.read(names[0]),parsed=P.sections(stream,0,codec);
 assert(!parsed.error&&parsed.out[0]?.kind==='partition');
 const bytes=Buffer.from(parsed.out[0].body),G=X.parse(bytes,true);
 assert(!G.error&&G.terminated&&G.consumed===G.total&&!G.header.littleEndian);
 assert.equal(sha(bytes),q.digest);assert.equal(sha(stream),q.streamDigest);
 const N=new Map(G.nodes.map(n=>[n.index,n]));
 const positions=new Map();
 const I=G.spans.filter(z=>z.label==='node_index');
 assert.equal(I.length,G.nodes.length);
 for(let j=0;j<G.nodes.length;j++){
  const x=G.nodes[j],z=I[j];assert.equal(bytes.readInt16BE(x.start),x.type);
  assert.equal(x.index,decodePtr(z.start)[0]);assert.equal(decodePtr(z.start)[1],z.end-z.start);
 }
 for(const z of G.spans){
  if(!positions.has(z.node))positions.set(z.node,new Map());
  positions.get(z.node).set(z.label,z);
 }
 function decodePtr(o){
  const x=bytes.readInt16BE(o);
  if(x>0)return[x-1,2];if(x===0)return[0,2];
  const y=bytes.readInt16BE(o+2);assert(y>0);return[y*32767-x-1,4];
 }
 function located(n){return {n,spans:positions,b:bytes,le:false};}
 function ptr(n,k){
  if(!n)return{i:null};
  const z=positions.get(n.index)?.get(n.name+'.'+k);
  if(!z)return{i:null};
  assert(z.kind==='p'&&z.start>=n.start&&z.end<=n.end);
  const [i,l]=decodePtr(z.start);
  assert(l===z.end-z.start&&i===(n.values[k]??0));
  return {i:i||null};
 }
 const get=(n,k)=>N.get(ptr(n,k).i);
 function cycle(head,kind,next,ownerField,owner,prev=null){
  if(!head)return null;
  const seen=new Set();let cur=head;
  while(cur&&!seen.has(cur.index)){
   if(cur.name!==kind||get(cur,ownerField)!==owner)return null;
   const n=get(cur,next);
   if(prev&&(!n||get(n,prev)!==cur))return null;
   seen.add(cur.index);cur=n;
  }
  return (prev?cur===head:cur===undefined)?seen:null;
 }
 function body(f){
  const sh=get(f,'shell'),fr=get(f,'front_shell');
  if(sh?.name!=='SHELL'||fr?.name!=='SHELL')return null;
  const r=get(sh,'region'),s=get(fr,'region');
  if(r?.name!=='REGION'||s?.name!=='REGION')return null;
  const B=[get(sh,'body'),get(fr,'body'),get(r,'body'),get(s,'body')].filter(Boolean);
  return B.length&&B.every(b=>b.name==='BODY'&&b===B[0])?B[0]:null;
 }
 function pt(fin,b){
  const v=get(fin,'vertex'),p=get(v,'point');
  return v?.name==='VERTEX'&&get(v,'owner')===b&&p?.name==='POINT'&&get(p,'owner')===v?p:null;
 }
 /* RAW EVALUATOR INPUT */
 for(const id of [...new Set(q.sample.map(r=>r[0]))]){
  const surf=N.get(id),f=get(surf,'owner'),S=q.sample.filter(r=>r[0]===id);
  assert(surf?.name==='B_SURFACE'&&f?.name==='FACE'&&S.every(r=>r[1]===f.index)&&get(f,'surface')===surf);
  const B=body(f),counts={},candidates=[];
  const C={h,code:q.code,config:q.config,expanded:q.digest,surface:id,face:f.index,padded:S.map(r=>r[2]),counts,candidates};
  out.push(C);
  if(!B){bump(counts,'unproved FACE shell and REGION ownership');continue;}
  const loops=cycle(get(f,'loop'),'LOOP','next','face',f);
  if(!loops){bump(counts,'unproved FACE loop chain');continue;}
  for(const id of loops){
   const loop=N.get(id),FS=cycle(get(loop,'fin'),'FIN','forward','loop',loop,'backward');
   if(!FS){bump(counts,'unproved FIN loop');continue;}
   for(const j of FS){
    const fin=N.get(j),edge=get(fin,'edge'),peer=get(fin,'other'),t=get(fin,'curve');
    bump(counts,'ownedLoopFIN');
    bump(counts,'FIN curve '+(t?.name??'null'));
    bump(counts,'primary curve '+(get(edge,'curve')?.name??'null'));
    if(t?.name!=='TRIMMED_CURVE'||get(t,'owner')!==fin)continue;
    const sp=get(t,'basis_curve');
    if(sp?.name!=='SP_CURVE'||get(sp,'surface')!==surf)continue;
    bump(counts,'sameFaceSPTrim');
    if(edge?.name!=='EDGE'||get(edge,'owner')!==B||peer?.name!=='FIN'||peer===fin||
      get(peer,'other')!==fin||get(peer,'edge')!==edge||![fin,peer].includes(get(edge,'fin'))||
      get(get(fin,'forward'),'other')===undefined||get(get(get(fin,'forward'),'other'),'vertex')!==get(fin,'vertex')){
      bump(counts,'owned EDGE and reciprocal FIN refused');continue;
    }
    const b=get(sp,'b_curve'),bc=get(b,'nurbs'),d=get(b,'data');
    if(b?.name!=='B_CURVE'||bc?.name!=='NURBS_CURVE'||d?.name!=='CURVE_DATA'){
      bump(counts,'typed parameter curve refused');continue;
    }
    const own=pt(fin,B),other=pt(peer,B);
    if(!own||!other||own===other){
     bump(counts,'no two unchanged owned FIN points');continue;
    }
    bump(counts,'eligibleUnchangedTrim');
    const input=inputsToEvaluate(t,sp,{p:own},{p:other});assert(input&&input.surf===surf.index);
    candidates.push({body:B.index,loop:loop.index,edge:edge.index,fin:j,peer:peer.index,ownPoint:own.index,peerPoint:other.index,
          trim:t.index,sp:sp.index,bCurve:b.index,primary:get(edge,'curve')?.name??null,
          rawParameterSpans:input.par.map(x=>x.slice(0,2)),rawTrimXYZSpans:input.trim.map(x=>x.slice(0,2)),
          input});
   }
  }
 }
}
assert.equal(scope.size,0);
console.log(JSON.stringify(out));
