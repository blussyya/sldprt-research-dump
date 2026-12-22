const prefixes=['f750218b','d472197d','5a8321d3'];
const census=JSON.parse(fs.readFileSync(S+'/EXP2173/proof.json')).found;
const pin=JSON.parse(fs.readFileSync(process.env.PINS));
const archivePin=JSON.parse(fs.readFileSync(process.env.LOCALPIN));
const chosen=new Map(census.filter(s=>prefixes.includes(s.h.slice(0,8))).map(s=>[s.h,s]));
assert(chosen.size===3&&pin.length===3);
for(const [grp,dir] of [['original',ORI],['net',NET]])for(const file of fs.readdirSync(dir,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(dir,file)),h=hash(raw),old=chosen.get(h);
 if(!old)continue;
 chosen.delete(h);
 const q=proof.get(h),p0=pin.find(k=>k.h===h),A=L.archive(raw),cfg=q.sel.selected;
 assert(grp===old.group&&grp===q.group&&cfg===p0.config&&A.code===p0.code&&cfg===0);
 const src=k=>{const a=A.exact(k);return a?A.read(a).toString('base64'):null;};
 const metadata=JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
    input:JSON.stringify({[h]:{code:A.code,cmgr:src('CMgr'),header:src('CMgrHdr2')}})}))[h];
 assert.deepEqual(L.select(A,metadata),q.sel);
 assert(q.native.errors===0);
 assert(old.named===0&&old.broad===0&&old.ordinaryPartitionCount===1&&old.roles.length===1);
 const [d]=old.roles;assert(d.role==='solids'&&d.config===cfg&&d.code===q.code);
 const names=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-Partition$','i').test(n));
 assert.equal(names.length,1);
 const sb=A.read(names[0]),z=require('node:zlib'),p=P.sections(sb,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 assert(!p.error);const [j,...more]=p.out.filter(x=>x.kind==='partition');assert(j&&!more.length);
 let x=Buffer.from(j.body),g=X.parse(x,true),stream=hash(sb);
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
 assert(hash(x)===p0.digest&&stream===p0.streamDigest&&p0.status==='complete');
 let route={kind:'first ordinary Partition',primaryStream:stream,primaryTransmit:hash(x)};
 if(archivePin.h===h){
    assert(q.primaryFaces===0&&q.localKeptFaces===6&&archivePin.cfg===cfg&&archivePin.primaryDigest===stream);
    assert(L.bodies(g).length===0);
    const dp=p.out.filter(k=>k.kind==='deltas');assert(dp.length===1);
    const dz=Buffer.from(dp[0].body),prior=archivePin.states[0];
    assert(archivePin.states.length===1&&hash(dz)===prior.digest&&prior.guarded);
    const hist=[];
    const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
    const dr=delta(dz,{bytes:x,parsed:g},X,(step,live)=>{assert(![...live.values()].some(n=>n.name==='BODY'));hist.push(step.id)});
    assert(!dr.error&&dr.covered===dz.length&&!Object.keys(dr.mismatch??{}).length&&hist.length===1);
    const ln=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n));
    assert(ln.length===1);const lb=A.read(ln[0]);stream=hash(lb);assert(stream===archivePin.localDigest);
    const [a,...more]=archivePin.local;assert(more.length===0&&!a.refusal&&a.scope.bodies.length===1);
    const sec=P.sections(lb.subarray(0,a.end),a.at,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
    assert(!sec.error&&sec.out.length===1&&sec.out[0].kind==='plain'&&sec.out[0].start===a.at);
    x=Buffer.from(sec.out[0].body);g=X.parse(x,true);
    assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian&&hash(x)===a.digest);
    route={...route,kind:'sole selected same-numbered member-one LocalBodies',primaryEmpty:true,checkedHistoryEmptyStages:hist.length,
           localFrameOrdinal:0,localSection:[a.at,a.end],localStream:stream,atom:a.scope.bodies[0].atom,frameBody:a.scope.bodies[0].id};
 }else assert(q.primaryFaces===q.native.faces&&q.localKeptFaces===0);
 const frame=hash(x);
 const [b,...others]=L.bodies(g);assert(b?.type==='solid'&&b.member===1&&!others.length&&q.native.faces===b.faces);
 if(d.body.index!==undefined)assert(d.body.index===b.ptr);
 const metadataNames=A.names.filter(n=>/(?:^|\/)(?:Definition|Config-0|ISolidWorksInformation\.xml|PMISemanticDataDB|KeyWords(?:__ZLB)?)$/i.test(n));
 const sources={};
 for(const kind of ['Definition','Config-0','ISolidWorksInformation.xml','KeyWords']){
    const candidates=metadataNames.filter(n=>n.split('/').at(-1).toLowerCase()===kind.toLowerCase());
    assert(candidates.length<=1);
    if(candidates.length){
       const k=candidates[0],e=A.by.get(k),M=require(R+'/src/container/modern');
       assert(!A.ole&&e.size<2**20&&e.dataStart>=0&&e.dataStart+e.compSize<=raw.length);
       const b=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
       assert(b.length===e.size&&M.crc32(b)===e.crc);
       sources[kind]={digest:hash(b),bytes:b.toString('base64')};
    }
 }
 const nBy=new Map(g.nodes.map(n=>[n.index,n])),faces=g.nodes.filter(n=>n.name==='FACE'),keys=new Map();
 for(const n of g.nodes){
    if(n.name!=='ATTRIBUTE')continue;
    const d=nBy.get(n.values.definition),id=nBy.get(d?.values.identifier),f=nBy.get(n.values.owner);
    if(d?.name!=='ATTRIB_DEF'||id?.name!=='ATT_DEF_ID'||id.values.string!=='FACE_ID_2001'||f?.name!=='FACE')continue;
    const a=nBy.get(n.values.fields[2]),s=g.spans.find(s=>s.node===a?.index&&s.label==='INT_VALUES.values');
    if(a?.name!=='INT_VALUES'||!s||s.end-s.start!==20)continue;
    const d0=Array.from({length:5},(_,i)=>x.readInt32BE(s.start+4*i));assert.deepEqual(d0,a.values.values);
    if(![72,74].includes(d0[0]))continue;
    const k=keys.get(f.index)??[];k.push(d0[1]);keys.set(f.index,k);
 }
 const unitsNative=h.startsWith('d472197d')?faces.map(f=>{
    const d=nBy.get(f.values.surface),q=keys.get(f.index)??[];
    assert(d.values.owner===f.index&&['PLANE','CYLINDER'].includes(d.name));
    function vec(k){
      const s=g.spans.find(s=>s.node===d.index&&s.label===d.name+'.'+k);
      assert(s?.kind==='v'&&s.end-s.start===24);
      return Array.from({length:3},(_,i)=>x.subarray(s.start+8*i,s.start+8*i+8).toString('hex'));
    }
    return {face:f.index,surface:d.index,kind:d.name,feature:q,axis:vec(d.name==='PLANE'?'normal':'axis'),origin:vec('pvec')};
 }):null;
 const scaleNodes=g.nodes.filter(n=>/^(?:TRANSFORM|INSTANCE|ASSEMBLY)$/.test(n.name));
 const root=g.nodes.find(n=>n.index===b.ptr);
 const br=g.spans.find(s=>s.node===b.ptr&&s.label==='BODY.ref_instance');
 assert(br?.kind==='p'&&br.end-br.start===2&&x.readInt16BE(br.start)===1&&root.values.ref_instance===0);
 rows.push({h,group:grp,code:q.code,cfg,stream,frame,route,body:b.ptr,schema:g.header.schema,metadata:sources,
            noTransformInstanceAssemblyRecords:scaleNodes.length===0,bodyRefInstance:root.values.ref_instance,bodyRefInstanceLiteralNullSpan:[br.start,br.end],unitsNative,
            pmiAndKeyWordsPresence:metadataNames.filter(n=>/PMISemanticDataDB|KeyWords/.test(n)).map(x=>x.split('/').at(-1))});
}
assert(chosen.size===0);
console.log(JSON.stringify(rows));
