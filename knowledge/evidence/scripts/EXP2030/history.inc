
function rawPointer(bytes,lo,hi){
  const a=bytes.readInt16BE(lo);
  if(a>0){assert.equal(hi-lo,2);return a-1;}
  assert(a<0&&hi-lo===4&&bytes.readInt16BE(lo+2)>0);
  return bytes.readInt16BE(lo+2)*32767-a-1;
}
function rosterFromHistory(archive,proof){
  const names=archive.names.filter(n=>{
    const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
    return m&&Number(m[1]??0)===proof.config;
  });
  if(names.length!==1)return {mode:'noUniqueSameConfigPartition',rows:[]};
  const pp=P.sections(archive.read(names[0]),0,codec);
  if(pp.error||pp.out[0]?.kind!=='partition')return {mode:'noCompletePartitionHead',rows:[]};
  const base=Buffer.from(pp.out[0].body),g=X.parse(base,true);
  if(g.error||!g.terminated||g.total!==g.consumed||g.header.littleEndian)
    return {mode:'incompleteNativeHead',rows:[]};
  if(pp.out.length!==2||pp.out[1].kind!=='deltas')return {mode:'noSingleHistoryFrame',rows:[]};
  const p=Buffer.from(pp.out[1].body), saved=[];
  const delta=require(S+'/EXP659/delta_with_forks.cjs').delta;
  process.env.DETAIL='1';
  delete process.env.FORK_POST;
  const q=delta(p,{bytes:base,parsed:g},(X), (s,live)=>{
    saved.push([s.id,s.header[4]===1,new Map([...live].filter(([,n])=>[79,80,101].includes(n.type)))]);
  });
  if(q.error||q.covered!==p.length||Object.keys(q.mismatch??{}).length)return {mode:'unprovedDeltaReplay',rows:[]};
  const nodeSpans=g.spans.filter(s=>s.label==='node_index');
  assert(nodeSpans.length===g.nodes.length);
  const IS=new Map(g.nodes.map((n,i)=>[n.index,nodeSpans[i]]));
  const BS=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,[s.start,s.end,s.kind]]));
  const DI=new Map(q.spans.filter(s=>typeof s[2]==='number').map(s=>[s[0],s]));
  const DS=new Map(q.spans.filter(s=>typeof s[2]==='number').map(s=>[s[0],new Map(s[5].map(([a,b,n,k])=>[n,[a,b,k]]))]));
  const sig=(n,k)=>{
    const inDelta=typeof n.pointerTags==='object';
    const bytes=inDelta?p:base;
    assert.equal(bytes.readInt16BE(n.start),n.type);
    if(inDelta){
      const d=DI.get(n.start);
      assert(d&&d[1]===n.end&&d[2]===n.type&&d[3]===n.index);
      const short=bytes.readInt16BE(d[4]-2), long=bytes.readInt16BE(d[4]-4);
      const shortHit=short>0&&short-1===n.index;
      const longHit=long<0&&short>0&&short*32767-long-1===n.index;
      assert(shortHit!==longHit);
    }else{
      const i=IS.get(n.index);assert.equal(rawPointer(bytes,i.start,i.end),n.index);
    }
    const p0=inDelta?DS.get(n.start).get(k):BS.get(n.index+':'+n.name+'.'+k);
    assert(p0&&p0[0]>=n.start&&p0[1]<=n.end);
    const [lo,hi,kind]=p0;
    if(kind==='p'){
      const edge=inDelta?hi-1:hi;
      if(inDelta)assert(bytes[edge]<2);
      const x=rawPointer(bytes,lo,edge);
      assert.equal(x,n.values[k]);
      return x;
    }
    return bytes.subarray(lo,hi).toString('hex');
  };
  const rows=[];
  for(const [stage,fork,nn] of saved){
    const worlds=[...nn.values()].filter(n=>n.type===101);
    if(worlds.length!==1){rows.push({stage,fork,state:'noUniqueWorld'});continue;}
    const root=sig(worlds[0],'attrib_def');
    const w=worlds[0], inDelta=typeof w.pointerTags==='object', bytes=inDelta?p:base;
    const [a,z]=(inDelta?DS.get(w.start).get('attrib_def'):BS.get(w.index+':WORLD.attrib_def'));
    const control=[-4,-2,2,4].map(d=>w.start+d>=0&&a+d>=0&&z+d<=bytes.length&&
      bytes.readInt16BE(w.start+d)===101&&bytes.subarray(a+d,z+d).equals(bytes.subarray(a,z)));
    assert(!control.some(Boolean));

    const defs=new Map(),sigs=new Map();
    for(const n of nn.values())if(n.type===80){
      const index=sig(n,'identifier'), id=nn.get(index);
      if(id?.type!==79)continue;
      const s=JSON.stringify([sig(id,'string'),['actions','legal_owners','fields'].map(x=>sig(n,x))]);
      const next=sig(n,'next');
      defs.set(n.index,{s,next});
      sigs.set(s,[...(sigs.get(s)??[]),n.index]);
    }
    const used=new Set();const actualCount=[...nn.values()].filter(n=>n.type===80).length;let x=root;
    while(x&&defs.has(x)&&!used.has(x)){used.add(x);x=defs.get(x).next;}
    if(x!==0||used.size!==defs.size||defs.size!==actualCount){
      rows.push({stage,fork,state:'notCompleteWorldList',size:defs.size,actualCount,visited:used.size,control,
        reason:root===0?'literalNullRootWithDefinitions':used.has(x)?'cyclicChain':x!==0?'missingTypedSuccessor':
          defs.size!==actualCount?'definitionMissingTypedIdentifier':'definitionsOutsideTerminatedList'});continue;}
    rows.push({stage,fork,state:'complete',defs,sigs,size:defs.size,actualCount,visited:used.size,control});
  }
  const bound=Buffer.from(archive.read(names[0]));
  assert.deepEqual(bound,archive.read(names[0]));
  return {mode:'checkedDeltaReplay',rows,digest:sha(p),stream:sha(bound),head:sha(base),
    main:rows.filter(r=>!r.fork).length,forks:rows.filter(r=>r.fork).length};
}
function inspect(xt,g,t,proof){
  const K=proof.h+':'+proof.config,local=atlas(xt,g);
  if(!snap.has(K))snap.set(K,ordinaryHistory(proof));
  const prior=snap.get(K);
  const C={}, accepted=[], negatives=[], localTyped=[];
  for(const [n,a] of local.defs){
    const [at,end,target]=a.f,b=local.defs.get(target);
    const kind=target===0?'null':b?'localTyped':local.N.has(target)?'wrongTargetType':'unresolved';
    bump(C,kind);
    if(b)localTyped.push([n,at,end,target]);
    const checks=[];
    for(const k of prior.rows){
      if(k.state!=='complete')continue;
      const m=k.sigs.get(a.sig);
      if(!(m?.length===1&&local.sigs.get(a.sig)?.length===1))continue;
      bump(C,'historyStrictSourceSignature');
      const v=k.defs.get(k.defs.get(m[0]).next);
      if(target===0&&v===undefined&&k.defs.get(m[0]).next===0)checks.push([k.stage,'sameTerminal']);
      else if(b&&v&&b.sig===v.s&&local.sigs.get(b.sig)?.length===1&&k.sigs.get(v.s)?.length===1)checks.push([k.stage,'sameAdjacentDefinition']);
      else if(kind==='unresolved')checks.push([k.stage,'unresolvedPointer']);
      else checks.push([k.stage,'otherObservedSuccessor']);
    }
    const known=checks.filter(k=>k[1]==='sameTerminal'||k[1]==='sameAdjacentDefinition');
    if(kind==='localTyped'&&known.length&&checks.length===known.length){
       const controls=[-4,-2,2,4].map(d=>{
          const z=local.p(at+d);
          return Boolean(z&&z[0]===target&&z[1]===end-at&&local.p(a.at+d)?.[0]===n&&
               a.start+d>=0&&xt.readInt16BE(a.start+d)===a.type);
       });
       accepted.push([n,at,end,known,controls]);
    }else if(checks.length)negatives.push([n,at,end,kind,checks]);
  }
  return {mode:prior.mode,stages:prior.rows.map(({stage,fork,state,size,actualCount,visited,reason,control})=>
    [stage,fork,state,size??null,actualCount??null,visited??null,reason??null,control??null]),
    digest:prior.digest??null,ordinaryStream:prior.stream??null,ordinaryHead:prior.head??null,
    counts:C,localTyped,accepted,negatives};
}

