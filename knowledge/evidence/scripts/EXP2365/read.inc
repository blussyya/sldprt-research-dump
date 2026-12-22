const inventory=JSON.parse(fs.readFileSync(S+'/EXP2082/inventory.json')).solids;
const K=inventory.filter(x=>['tube','cylinder'].includes(x.family)&&x.config===0&&['original','net'].includes(x.corpus)&&!x.fileSHA256.startsWith('d472197d'));
const p0s=JSON.parse(fs.readFileSync(process.env.PINS));
const pin=new Map(p0s.map(x=>[x.h,x]));
const chosen=new Map(K.map(s=>[s.fileSHA256,s]));
assert(chosen.size===35);
for(const [grp,dir] of [['original',ORI],['net',NET]])for(const file of fs.readdirSync(dir,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(dir,file)),h=hash(raw),old=chosen.get(h);
 if(!old)continue;
 chosen.delete(h);
 const q=proof.get(h),p0=pin.get(h),A=L.archive(raw),cfg=q?.sel.selected;
 const base={h,group:grp,code:A.code,cfg,family:old.family};
 function withhold(reason){rows.push({...base,reason});}
 const names0=A.names.filter(n=>/(?:^|\/)(?:ISolidWorksInformation\.xml|KeyWords)$/i.test(n));
 const dd={};
 for(const k of ['ISolidWorksInformation.xml','KeyWords']){
    const names=names0.filter(n=>n.split('/').at(-1)===k);
    if(names.length!==1)continue;
    const e=A.by.get(names[0]);let b;
    if(A.ole){const OO=O.read(raw);assert(e.type===2&&e.size<2**20);b=Buffer.from(OO.stream(e));}
    else {
       const M=require(R+'/src/container/modern');assert(e.size<2**20&&e.dataStart>=0&&e.dataStart+e.compSize<=raw.length);
       b=require('node:zlib').inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
       assert(b.length===e.size&&M.crc32(b)===e.crc);
    }
    dd[k]={digest:hash(b),bytes:b.toString('base64')};
 }
 if(!dd['ISolidWorksInformation.xml']||!dd.KeyWords){rows.push({...base,reason:'missing uniquely named XML or Keywords',metadata:dd});continue;}
 if(!q||!p0||cfg!==0||q.primaryFaces!==q.native.faces||q.localKeptFaces!==0||q.native.errors||p0.status!=='complete'){
   rows.push({...base,reason:'outside pinned first-primary route',metadata:dd});continue;
 }
 assert(grp===old.corpus&&grp===q.group&&cfg===p0.config&&A.code===p0.code);
 const src=k=>{const a=A.exact(k);return a?A.read(a).toString('base64'):null;};
 const metadata=JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
    input:JSON.stringify({[h]:{code:A.code,cmgr:src('CMgr'),header:src('CMgrHdr2')}})}))[h];
 assert.deepEqual(L.select(A,metadata),q.sel);
 const pn=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));
 if(pn.length!==1){rows.push({...base,reason:'outside unique Config0 Partition',metadata:dd});continue;}
 const sb=A.read(pn[0]),z=require('node:zlib'),p=P.sections(sb,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 if(p.error||p.out.filter(x=>x.kind==='partition').length!==1){rows.push({...base,reason:'outside complete single primary transmit',metadata:dd});continue;}
 const j=p.out.find(x=>x.kind==='partition'),x=Buffer.from(j.body),g=X.parse(x,true),stream=hash(sb),frame=hash(x);
 if(g.error||!g.terminated||g.total!==g.consumed||g.header.littleEndian){
    rows.push({...base,reason:'outside complete big-endian reader scope',metadata:dd});continue;
 }
 assert(frame===p0.digest&&stream===p0.streamDigest);
 const [b,...other]=L.bodies(g);
 if(b?.type!=='solid'||b.member!==1||other.length||q.native.faces!==b.faces){
    rows.push({...base,reason:'outside explicit one-member primary solid',metadata:dd});continue;
 }
 if(old.nativeBody.index!==undefined)assert(old.nativeBody.index===b.ptr);
 if(q.sel.ids.length!==1){
    rows.push({...base,reason:'multiple numbered configurations',metadata:dd});continue;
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
 function vec1(d,g,x){
    const s=g.spans.find(s=>s.node===d.index&&s.label===d.name+'.radius');
    assert(s?.kind==='f'&&s.end-s.start===8);
    return [x.subarray(s.start,s.end).toString('hex')];
 }
 const unitsNative=faces.map(f=>{
    const d=nBy.get(f.values.surface),q=keys.get(f.index)??[];
    assert(d.values.owner===f.index&&['PLANE','CYLINDER'].includes(d.name));
    for(const slot of ['shell','front_shell']){
       const sh=nBy.get(f.values[slot]),rg=nBy.get(sh?.values.region);
       assert(sh?.name==='SHELL'&&rg?.name==='REGION'&&rg.values.body===b.ptr);
    }
    function vec(k){
      const s=g.spans.find(s=>s.node===d.index&&s.label===d.name+'.'+k);
      assert(s?.kind==='v'&&s.end-s.start===24);
      return Array.from({length:3},(_,i)=>x.subarray(s.start+8*i,s.start+8*i+8).toString('hex'));
    }
    return {face:f.index,surface:d.index,kind:d.name,feature:q,radius:d.name==='CYLINDER'?vec1(d,g,x):null,axis:vec(d.name==='PLANE'?'normal':'axis'),origin:vec('pvec')};
 });
 const rings=[];
 function pointWords(n,k,size){
    const p=g.spans.find(s=>s.node===n.index&&s.label===n.name+'.'+k);
    assert(p?.kind===(size===1?'f':'v')&&p.end-p.start===8*size);
    return Array.from({length:size},(_,i)=>x.subarray(p.start+8*i,p.start+8*i+8).toString('hex'));
 }
 function pp(n,k){
    const p=g.spans.find(s=>s.node===n.index&&s.label===n.name+'.'+k);
    assert(p?.kind==='p'&&n.start<=p.start&&p.end<=n.end);
    const a=x.readInt16BE(p.start),t=a>0?a-1:x.readInt16BE(p.start+2)*32767-a-1;
    assert(a!==0&&p.end-p.start===(a>0?2:4)&&t===n.values[k]);
    if(t===0)assert(a===1);return t;
 }
 for(const e of g.nodes.filter(n=>n.name==='EDGE')){
    const C=nBy.get(pp(e,'curve')),a=nBy.get(pp(e,'fin'));
    if(C?.name!=='CIRCLE'||a?.name!=='FIN')continue;
    const o=nBy.get(pp(a,'other'));
    assert(o?.name==='FIN'&&pp(o,'other')===a.index&&pp(a,'edge')===e.index&&pp(o,'edge')===e.index&&pp(C,'owner')===e.index&&pp(e,'owner')===b.ptr);
    const F=[a,o].map(f=>{
       assert(pp(f,'vertex')===0&&pp(f,'curve')===0&&pp(f,'forward')===f.index&&pp(f,'backward')===f.index);
       const l=nBy.get(pp(f,'loop'));assert(l?.name==='LOOP'&&pp(l,'fin')===f.index);
       const ff=nBy.get(pp(l,'face'));assert(ff?.name==='FACE');
       return {face:ff.index,fin:f.index,loop:l.index};
    });
    rings.push({edge:e.index,circle:C.index,uses:F,normal:pointWords(C,'normal',3),centre:pointWords(C,'centre',3),
                xAxis:pointWords(C,'x_axis',3),radius:pointWords(C,'radius',1)});
 }
 const scaleNodes=g.nodes.filter(n=>/^(?:TRANSFORM|INSTANCE|ASSEMBLY)$/.test(n.name));
 const root=g.nodes.find(n=>n.index===b.ptr);
 const br=g.spans.find(s=>s.node===b.ptr&&s.label==='BODY.ref_instance');
 const shortNull=br?.kind==='p'&&br.end-br.start===2&&x.readInt16BE(br.start)===1&&root.values.ref_instance===0;
 rows.push({...base,stream,frame,body:b.ptr,schema:g.header.schema,metadata:dd,
            noTransformInstanceAssemblyRecords:scaleNodes.length===0,bodyRefInstanceLiteralShortNull:shortNull,unitsNative,rings});
}
for(const [h,a] of chosen)rows.push({h,group:a.corpus,code:a.saveCode,cfg:a.config,reason:"not located among pinned fixtures"});
console.log(JSON.stringify(rows));
