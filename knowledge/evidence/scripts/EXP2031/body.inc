const watch=new Set([12,79,80,81,82,101]);
const namesWanted=['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'];
function indexWord(b,a){
  const x=b.readInt16BE(a);
  assert(x!==0);
  if(x>0)return [x-1,2];
  const y=b.readInt16BE(a+2);assert(y>0);
  return [y*32767-x-1,4];
}
function rawFields(base,g,log=null,details=null){
  const ids=g.spans.filter(s=>s.label==='node_index');
  assert.equal(ids.length,g.nodes.length);
  const is=new Map(g.nodes.map((n,i)=>[n.index,ids[i]]));
  const bs=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,[s.start,s.end,s.kind]]));
  const dd=new Map(details?.filter(s=>typeof s[2]==='number').map(s=>[s[0],[s,new Map(s[5].map(([a,b,n,k])=>[n,[a,b,k]]))]])??[]);
  function info(n,k){
    const delta=typeof n.pointerTags==='object', bytes=delta?log:base;
    assert.equal(bytes.readInt16BE(n.start),n.type);
    if(delta){
      const [d,f]=dd.get(n.start);
      assert(d[1]===n.end&&d[2]===n.type&&d[3]===n.index);
      const short=bytes.readInt16BE(d[4]-2), long=bytes.readInt16BE(d[4]-4);
      assert((short>0&&short-1===n.index)!==(long<0&&short>0&&short*32767-long-1===n.index));
      return [bytes,f.get(k),true];
    }
    const i=is.get(n.index);
    assert.deepEqual(indexWord(bytes,i.start),[n.index,i.end-i.start]);
    return [bytes,bs.get(n.index+':'+n.name+'.'+k),false];
  }
  return (n,k)=>{
    if(!n)return null;
    const [b,span,d]=info(n,k);
    if(!span){assert(!Object.hasOwn(n.values,k));return null;}
    const [a,z,kind]=span;
    assert(a>=n.start&&z<=n.end);
    const value=n.values[k];
    if(kind==='p'){
      if(value===null){assert.equal(a,z);return null;}
      let p=a;
      for(const v of Array.isArray(value)?value:[value]){
        const [q,w]=indexWord(b,p);assert.equal(q,v);p+=w;
        if(d)assert(b[p++]<2);
      }
      assert.equal(p,z);
      return value;
    }
    if(kind==='c'&&typeof value==='string'){
      assert.equal(b.subarray(a,z).toString('latin1'),value);
      return value;
    }
    if(kind==='d'||kind==='u'||kind==='n'||kind==='w'){
      const width=kind==='d'?4:kind==='u'?1:2;
      const read=kind==='d'?'readInt32BE':kind==='u'?'readUInt8':kind==='w'?'readInt16BE':'readInt16BE';
      const vals=Array.isArray(value)?value:[value];
      assert.equal(z-a,width*vals.length);
      for(const [i,x] of vals.entries()){
        const y=b[read](a+i*width);
        assert(y===x||x===null&&y===-32764);
      }
      return value;
    }
    return value;
  };
}
function bodyFacts(N,F){
  const B=new Map(),A=new Map();
  for(const n of N.values()){
    if(n.type!==81)continue;
    const b=N.get(n.values.owner);
    if(b?.type!==12)continue;
    const def=N.get(n.values.definition), ident=N.get(def?.values.identifier);
    if(def?.type!==80||ident?.type!==79||!namesWanted.includes(ident.values.string))continue;
    assert(F(n,'owner')===b.index&&F(n,'definition')===def.index&&F(def,'identifier')===ident.index);
    const name=F(ident,'string'), fields=F(n,'fields');
    if(!Array.isArray(fields)||fields.filter(Boolean).length!==1)continue;
    const node=N.get(fields.find(Boolean));
    if(node?.type!==82)continue;
    const v=F(node,'values');
    if(!Array.isArray(v)||v.length!==1||!Number.isSafeInteger(v[0]))continue;
    const m=A.get(b.index)??new Map();A.set(b.index,m);
    m.set(name,[...(m.get(name)??[]),v[0]]);
  }
  for(const n of N.values())if(n.type===12){
    const vals=namesWanted.map(k=>A.get(n.index)?.get(k)??[]);
    const fields=['body_type','node_id','highest_node_id'].map(k=>F(n,k));
    const strict=fields.every(Number.isSafeInteger)&&vals.every(x=>x.length===1&&x[0]>0);
    const parts=[...fields,...vals.map(x=>x.length===1?x[0]:null)];
    const key=strict?parts:null;
    const signature=key===null?null:JSON.stringify(key);
    B.set(n.index,{signature,key,parts,atom:vals[0].length===1?vals[0][0]:null,
       owner:F(n,'owner'),next:F(n,'next'),previous:F(n,'previous')});
  }
  return B;
}
function worldRoster(N,F,B){
  const W=[...N.values()].filter(n=>n.type===101);
  if(W.length!==1)return {state:'noUniqueWorld',worlds:W.length,chain:[]};
  const w=W[0].index, root=F(W[0],'body');
  if(root===null)return {state:'undeclaredHead',worlds:1,chain:[]};
  const seen=new Set(), chain=[];
  let p=root,q=0,state='complete';
  while(p){
    if(seen.has(p)){state='cycle';break;}
    const b=B.get(p);
    if(!b){state=N.has(p)?'wrongBodyType':'missingBody';break;}
    if(b.owner!==w){state='otherOwner';break;}
    if(b.previous!==q){state='wrongBacklink';break;}
    if(b.next===null){state='undeclaredNext';break;}
    seen.add(p);chain.push(p);
    q=p;p=b.next;
  }
  if(state==='complete'&&B.size!==seen.size)
    state=root===0?'nullHeadWithBodies':'bodiesOutsideRoster';
  return {state,worlds:1,chain};
}
const snap=new Map();
let ordinary;
function rosterFromHistory(archive,proof){
  const names=archive.names.filter(n=>{
    const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
    return m&&Number(m[1]??0)===proof.config;
  });
  if(names.length!==1)return {mode:'noUniqueSameConfigPartition',rows:[]};
  const raw=archive.read(names[0]), pp=P.sections(raw,0,codec);
  if(pp.error||pp.out[0]?.kind!=='partition')return {mode:'noCompletePartitionHead',rows:[]};
  const base=Buffer.from(pp.out[0].body),g=X.parse(base,true);
  if(g.error||!g.terminated||g.total!==g.consumed||g.header.littleEndian)
    return {mode:'incompleteNativeHead',rows:[]};
  if(pp.out.length!==2||pp.out[1].kind!=='deltas')return {mode:'noSingleHistoryFrame',rows:[]};
  const p=Buffer.from(pp.out[1].body), saved=[];
  const delta=require(S+'/EXP659/delta_with_forks.cjs').delta;
  process.env.DETAIL='1';
  delete process.env.FORK_POST;
  const q=delta(p,{bytes:base,parsed:g},X,(s,live)=>{
    const include=new Set([4,5,6]);
    for(const n of live.values()){
      if(n.type===101&&n.values.body)include.add(n.values.body);
      if(n.type===12){
        for(const k of ['next','previous','owner'])if(n.values[k])include.add(n.values[k]);
      }
    }
    saved.push([s.id,s.header[4]===1,new Map([...live].filter(([i,n])=>include.has(i)||watch.has(n.type)))]);
  });
  if(q.error||q.covered!==p.length||Object.keys(q.mismatch??{}).length)return {mode:'unprovedDeltaReplay',rows:[]};
  const F=rawFields(base,g,p,q.spans);
  const rows=saved.map(([stage,fork,nn])=>{
    const B=bodyFacts(nn,F), W=worldRoster(nn,F,B);
    return {stage,fork,...W,bodyCount:B.size,fullSignatures:[...B.values()].filter(b=>b.signature!==null).length,
       namespacedTypes:[4,5,6].map(i=>nn.get(i)?.type??null),B};
  });
  return {mode:'checkedDeltaReplay',rows,digest:sha(p),stream:sha(raw),head:sha(base)};
}
function inspect(xt,g,t,proof){
  const K=proof.h+':'+proof.config;
  if(!snap.has(K))snap.set(K,ordinary(proof));
  const H=snap.get(K);
  const local=inspectLocal(xt,g);
  const B=bodyFacts(new Map(g.nodes.map(n=>[n.index,n])),rawFields(xt,g));
  assert(local.bodies.length===1&&B.size===1&&!local.worldLists.length);
  const [id]=local.bodies[0], source=B.get(id);
  const comparisons=[];
  for(const st of H.rows){
    const sameAtom=source.atom===null?[]:[...st.B].filter(([,b])=>b.atom===source.atom);
    const same=source.signature===null?[]:sameAtom.filter(([,b])=>b.signature===source.signature);
    const x=same.length===1&&st.state==='complete'?same[0][1]:null;
    const weak=sameAtom.length===1?[sameAtom[0][0],
       source.parts.map((v,i)=>v===null?'sourceOmittedOrNull':sameAtom[0][1].parts[i]===null?'historicalOmittedOrNull':
          v===sameAtom[0][1].parts[i]?'equal':'different'),
       sameAtom[0][1].next===0,sameAtom[0][1].previous===0]:null;
    comparisons.push([st.stage,st.fork,st.state,st.bodyCount,st.fullSignatures,st.chain.length,
       st.namespacedTypes,sameAtom.length,same.length,x?['next','previous'].map(k=>x[k]!==0):null,weak]);
  }
  return {...local,sourceAtom:source.atom!==null,sourceSignature:source.signature!==null,sourceComponents:source.parts.map(x=>x!==null),mode:H.mode,
    history:H.digest??null,ordinaryStream:H.stream??null,ordinaryHead:H.head??null,comparisons};
}
