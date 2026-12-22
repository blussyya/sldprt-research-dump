 function rawP(n,k){
    if(!n)return {kind:'missing node',id:null};
    const z=positions.get(n.index)?.get(n.name+'.'+k);
    if(!z)return {kind:'omitted slot',id:null};
    assert(z.kind==='p'&&z.start>=n.start&&z.end<=n.end);
    const v=bytes.readInt16BE(z.start);
    assert(v!==0);
    const [i,l]=decodePtr(z.start);
    assert(l===z.end-z.start&&i===(n.values[k]??0));
    return {kind:i?(N.has(i)?'typed target':'unresolved target'):'literal null',id:i};
 }
 function walk(head,key,kind,next,ownerKey,owner,back=null){
    let p=rawP(head,key);const seen=new Set();let old=null;
    while(p.kind==='typed target'&&!seen.has(p.id)){
      const v=N.get(p.id);
      if(v.name!==kind||get(v,ownerKey)!==owner)return {seen,why:'wrong typed target or owner'};
      if(back){
        const q=rawP(v,back);
        if(old?q.id!==old.index:q.kind!=='literal null'&&q.kind!=='omitted slot')return {seen,why:'wrong reciprocal predecessor'};
      }
      seen.add(p.id);old=v;p=rawP(v,next);
    }
    return {seen,why:p.kind==='literal null'?null:p.kind};
 }
 function faceRoute(f){
    if(f?.name!=='FACE')return {reason:'no typed FACE'};
    const B=body(f);
    if(!B)return {reason:'no consistent shell/region BODY'};
    const fields=[['shell','face','next','previous'],['front_shell','front_face','next_front','previous_front']];
    const regs=walk(B,'region','REGION','next','body',B,'previous');
    const sides=fields.map(([slot,head,next,back])=>{
      const sh=get(f,slot),rg=get(sh,'region');
      assert(sh?.name==='SHELL'&&rg?.name==='REGION');
      const sr=walk(rg,'shell','SHELL','next','region',rg);
      const ff=walk(sh,head,'FACE',next,slot,sh,back);
      return {shell:sh.index,region:rg.index,directShellBody:rawP(sh,'body').kind,regionBody:rawP(rg,'body').kind,
          regionInBody:regs.seen.has(rg.index),shellInRegion:sr.seen.has(sh.index),faceInShell:ff.seen.has(f.index),
          regionWalk:regs.why,shellWalk:sr.why,faceWalk:ff.why};
    });
    return {id:f.index,body:B.index,member:members.get(B.index)??null,sides,
            complete:sides.every(x=>x.regionInBody&&x.shellInRegion&&x.faceInShell&&!x.regionWalk&&!x.shellWalk&&!x.faceWalk)};
 }
 function localFin(fin,edge,f){
    if(f?.name!=='FACE'||fin?.name!=='FIN'||edge?.name!=='EDGE')return {reason:'no typed FACE/FIN/EDGE'};
    const l=get(fin,'loop'),fo=get(fin,'forward'),bk=get(fin,'backward'),peer=get(fin,'other');
    const B=body(f), LS=cycle(get(f,'loop'),'LOOP','next','face',f);
    const F=cycle(get(l,'fin'),'FIN','forward','loop',l,'backward');
    const checks={faceLoopRoster:!!LS?.has(l?.index),finLoopRing:!!F?.has(fin.index),
       localForwardBack:get(fo,'backward')===fin&&get(bk,'forward')===fin&&get(l,'face')===f,
       ownEdge:get(fin,'edge')===edge&&!!B&&get(edge,'owner')===B,
       reciprocalPeer:peer?.name==='FIN'&&get(peer,'edge')===edge&&get(peer,'other')===fin&&[fin,peer].includes(get(edge,'fin')),
       endpointOrder:!!get(fin,'vertex')&&get(get(fo,'other'),'vertex')===get(fin,'vertex'),
       ownPoint:!!B&&!!pt(fin,B)};
    return {fin:fin.index,loop:l?.index??null,checks,complete:Object.values(checks).every(Boolean)};
 }
 function geometryRing(S,sp){
    const root=get(S,'geometric_owner'),seen=new Set(),parents=[];
    if(root?.name!=='GEOMETRIC_OWNER')return {status:rawP(S,'geometric_owner').kind,containsSP:false};
    let v=root,reason=null;
    while(v&&!seen.has(v.index)){
      if(v.name!=='GEOMETRIC_OWNER'||get(v,'shared_geometry')!==S){reason='wrong shared geometry';break;}
      const next=get(v,'next'),prev=get(v,'previous');
      if(get(next,'previous')!==v||get(prev,'next')!==v){reason='not reciprocal';break;}
      seen.add(v.index);
      const p=get(v,'owner');
      const same=p?.name==='SP_CURVE'?get(p,'surface')===S:p?.name==='FACE'?get(p,'surface')===S:null;
      parents.push([p?.name??null,p?.index??null,same]);
      v=next;
    }
    if(v!==root&&!reason)reason='no closed ring';
    const all=G.nodes.filter(n=>n.name==='GEOMETRIC_OWNER'&&get(n,'shared_geometry')===S);
    return {status:reason??'closed reciprocal ring of shared geometry',
           completeSameFrameRoster:all.length===seen.size&&all.every(n=>seen.has(n.index)),containsSP:parents.some(x=>x[1]===sp.index&&x[2]===true),
           typedParentKinds:[...new Set(parents.map(x=>x[0]))].sort(),entries:seen.size,
           faceParentEntries:parents.filter(x=>x[0]==='FACE').map(x=>x.slice(1)),
           otherOrUnverifiedParents:parents.filter(x=>x[2]!==true).length};
 }
 function ownerLoops(f){
    const loops=cycle(get(f,'loop'),'LOOP','next','face',f);
    if(!loops)return {reason:'unproved owner loop list'};
    const R={loops:loops.size,withClosedFINRing:0,uses:0,withFullLocalGuard:0,withheld:[]};
    for(const j of loops){
      const l=N.get(j),ff=cycle(get(l,'fin'),'FIN','forward','loop',l,'backward');
      if(!ff)continue;
      R.withClosedFINRing++;
      for(const k of ff){
        const n=N.get(k);
        R.uses++;
        const z=localFin(n,get(n,'edge'),f);
        R.withFullLocalGuard+=Number(z.complete===true);
        if(!z.complete)R.withheld.push([k,z.reason??Object.keys(z.checks).filter(k=>!z.checks[k]),rawP(n,'vertex').kind]);
      }
    }
    return R;
 }
 function sharing(fin,peer,edge,f,S,sp){
    const owner=get(S,'owner'),pf=get(get(peer,'loop'),'face');
    const F=faceRoute(f), O=faceRoute(owner), P=faceRoute(pf);
    const fs=localFin(fin,edge,f), ps=localFin(peer,edge,pf);
    const sameForward=[...(incoming.get(S.index)??[])].filter(([n,k])=>n.name==='FACE'&&k==='surface').map(([n])=>n.index).sort((a,b)=>a-b);
    const rawFACEUses=G.nodes.filter(n=>n.name==='FACE'&&get(n,'surface')===S).map(n=>n.index).sort((a,b)=>a-b);
    assert.deepEqual(sameForward,rawFACEUses);
    const linear=walk(S,'owner','FACE','next_on_surface','surface',S,'previous_on_surface');
    const circular=cycle(owner,'FACE','next_on_surface','surface',S,'previous_on_surface');
    const order=linear.why===null?[...linear.seen]:(circular?[...circular]:[]);
    const allSlots=rawFACEUses.map(i=>[i,rawP(N.get(i),'previous_on_surface'),rawP(N.get(i),'next_on_surface')]);
    const faceSurfaceChain={ordered:order,allSlots,linearRefusal:linear.why,
        termination:linear.why===null?'null-terminated':circular?'head-returning':'refused',
        complete:order.length===rawFACEUses.length&&rawFACEUses.every(i=>order.includes(i)),
        consumerFound:order.includes(f.index),peerFound:order.includes(pf?.index)};

    assert(sameForward.includes(f.index)&&get(f,'surface')===S&&get(sp,'surface')===S&&owner?.name==='FACE'&&f!==owner);
    return {consumer:F,declaredOwner:O,actualPeer:P,ownerSurface:get(owner,'surface')?.index??null,peerSurface:get(pf,'surface')?.index??null,
            allIncomingFACEUses:sameForward,faceSurfaceChain,ownerAlsoForward:get(owner,'surface')===S,
            peerIsDeclaredOwner:pf===owner,consumerAndOwnerSameBody:!!F.body&&F.body===O.body,
            consumerAndPeerSameBody:!!F.body&&F.body===P.body,
            consumerAndOwnerSameShells:F.sides&&O.sides?F.sides.every((x,j)=>x.shell===O.sides[j].shell):null,
            consumerAndOwnerSameRegions:F.sides&&O.sides?F.sides.every((x,j)=>x.region===O.sides[j].region):null,
            bothOwnFinRosters:[fs,ps],ownerLoopInventory:ownerLoops(owner),sharedGeometryList:geometryRing(S,sp)};
 }
