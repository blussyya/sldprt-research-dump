let ordinaryArchive;
const wanted=new Map(JSON.parse(fs.readFileSync(process.env.WANTED)).wanted.map(r=>[key(r.h,r.stream,r.frame),r]));
const heads=new Map();
function checkedPrimary(proof,pin){
 const k=proof.h+':'+proof.config;
 if(heads.has(k))return heads.get(k);
 const names=ordinaryArchive.names.filter(n=>{
   const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
   return m&&Number(m[1]??0)===proof.config;
 });
 assert(names.length===1);
 const raw=ordinaryArchive.read(names[0]), part=P.sections(raw,0,codec);
 assert(!part.error&&part.out[0]?.kind==='partition');
 const bytes=Buffer.from(part.out[0].body),g=X.parse(bytes,true);
 assert(g.terminated&&!g.error&&!g.header.littleEndian&&g.consumed===g.total&&sha(bytes)===pin.primary.digest);
 const map=atlas(bytes,g),w=g.nodes.filter(n=>n.name==='WORLD');
 assert(w.length===1&&map.complete&&map.defs.size===pin.primary.size&&map.defs.size>0&&map.seq.length===map.defs.size);
 const own=[...map.N.values()].filter(n=>n.name==='BODY');
 let b=map.field(w[0],'body')?.[2];const chain=new Set();let before=0,bodyState='complete';
 while(b){
   const a=map.N.get(b);
   if(a?.name!=='BODY'||chain.has(b)||map.field(a,'previous')?.[2]!==before){bodyState='unproved reciprocal WORLD BODY chain';break;}
   chain.add(b);before=b;b=map.field(a,'next')?.[2];assert(Number.isInteger(b));
 }
 if(chain.size!==own.length)bodyState='BODY chain omits typed body';
 assert(chain.size>0&&bodyState==='complete');
 const res={map,rootedBodyCount:chain.size,allBodyCount:own.length,bodyState,streamSHA256:sha(raw),firstSHA256:sha(bytes),chain};
 heads.set(k,res);return res;
}
function inspect(xt,g,t,proof){
 const pin=wanted.get(key(proof.h,proof.stream,proof.frame));
 assert(pin?.code===proof.code&&pin.config===proof.config&&pin.expanded===proof.expandedDigest);
 const local=atlas(xt,g),left=localInspect(xt,g,t,proof),
       B=checkedPrimary(proof,pin),primary=B.map;
 assert(!left.world&&!left.marks.length);
 const counts={}, by={};const add=(k,n=1)=>bump(counts,k,n),inc=(k,x)=>bump(by,k+':'+x);
 for(const k of ['ATTRIB_DEF.next','BODY.next','BODY.previous']){
   const prev=pin.prior2098.find(x=>x[0]===k&&x[1]==='fields')?.[2]??0;
   assert(left.unresolved.filter(x=>x[0]===k).length===prev);
 }
 for(const [j,a] of local.defs){
   const candidates=primary.sigs.get(a.sig)??[];
   if(candidates.length!==1||local.sigs.get(a.sig)?.length!==1)continue;
   add('uniqueComparativeDefinition');
   const [k]=candidates;
   add(k===j?'sameSourceTransportIndex':'differentSourceTransportIndex');
 }
 for(const [kind,j,x,wrong] of left.unresolved){
   assert(wrong===null&&x&&!local.N.has(x));
   inc(kind,'checked');
   if(kind==='ATTRIB_DEF.next'){
     const a=local.defs.get(j),other=primary.N.get(x);
     assert(a);
     if(primary.defs.has(x))inc(kind,'literalTargetHitsTypedPrimaryIndex');
     const c=primary.sigs.get(a.sig)??[];
     if(c.length!==1||local.sigs.get(a.sig)?.length!==1)continue;
     inc(kind,'exactUniqueSourceSignature');
     const [k]=c,b=primary.defs.get(k),y=b.f[2],dst=primary.defs.get(y);
     inc(kind,k===j?'sourceIndexAlsoSame':'sourceIndexDifferent');
     if(!dst){assert(!y);inc(kind,'ordinarySourceTerminal');continue;}
     inc(kind,'ordinaryHasTypedSuccessor');
     if(primary.sigs.get(dst.sig)?.length!==1){inc(kind,'ordinaryTargetSignatureAmbiguous');continue;}
     inc(kind,'ordinarySuccessorUnique');
     if(x===y) inc(kind,'unresolvedIndexEqualsOrdinarySuccessorIndex');
     else inc(kind,'unresolvedIndexDiffersFromOrdinarySuccessorIndex');
     if(x===y&&k===j)inc(kind,'indexAndIdentitiesAtSameTransport');
     for(const d of [-2,-1,1,2])if(x+d===y)inc(kind,'displacedIndexEqualsOrdinarySuccessorIndex');
   }else{
     const other=primary.N.get(x),back=kind==='BODY.next'?'previous':'next';
     if(other?.name==='BODY')inc(kind,'literalTargetHitsTypedPrimaryIndex');
     if(other?.name==='BODY'&&B.chain.has(x)&&primary.field(other,back)?.[2]===j)
        inc(kind,'rootedRawReciprocalIndexOnly');
   }
 }
 return {coverage:by,sourceAnchors:counts,primary:{state:B.bodyState,allBodyCount:B.allBodyCount,rootedBodyCount:B.rootedBodyCount,
         rootedDefinitions:primary.defs.size,streamSHA256:B.streamSHA256,firstSHA256:B.firstSHA256}};
}
