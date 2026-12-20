{
const zlib=require('node:zlib');
const codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const family=new Set(['BODY','FACE','EDGE','VERTEX','POINT','LINE','CIRCLE','ELLIPSE','PLANE','CYLINDER','CONE','SPHERE',
 'TORUS','OFFSET_SURF','SWEPT_SURF','SPUN_SURF','BSPLINE_VERTICES','B_SURFACE','B_CURVE','SURFACE_DATA',
 'KNOT_SET','TRIMMED_CURVE','SP_CURVE','INTERSECTION','CHART','LIMIT','BLENDED_EDGE','BLEND_BOUND','TRANSFORM',
 'HELIX_SU_FORM','HELIX_CU_FORM']);
const special=new Set(['BODY','FACE','EDGE','VERTEX']);
const precision=new Set(['BODY.res_size','BODY.res_linear','FACE.tolerance','EDGE.tolerance','VERTEX.tolerance']);
const width={f:1,i:2,v:3,h:3,b:6};
const BF=Buffer.alloc(8);
const word=x=>{BF.writeDoubleBE(x);return BF.toString('hex');};
const sentinel=word(-3.14158e13);
const crossLanguage=process.env.CHECK_DECIMAL==='1';
const batch=[];
function flush(){
 if(!crossLanguage||!batch.length)return;
 const b=Buffer.from(JSON.stringify(batch)+'\n');
 for(let p=0;p<b.length;)p+=fs.writeSync(1,b,p,b.length-p);
 batch.length=0;
}
function collect(bytes,parsed){
 const group={};
 const digest=createHash('sha256');
 for(const span of parsed.spans){
  if(!span.node||!(span.kind in width)||!family.has(span.label.split('.')[0]))continue;
  const k=span.label.split('.')[0];
  if(special.has(k)&&!precision.has(span.label))continue;
  const c=group[k]??={fields:0,omittedFields:0,words:0,finite:0,sentinel:0,negativeZero:0,nonfinite:0,
      parsedMatch:0,decimalTaggedMatch:0,plainJSONLoss:0,hexMatch:0};
  c.fields++;
  if(span.end===span.start){assert.equal(span.value,null);c.omittedFields++;continue;}
  const v=Array.isArray(span.value)?span.value.flat(Infinity):[span.value];
  assert.equal(span.end-span.start,8*v.length);
  assert.equal(v.length%width[span.kind],0);
  for(const [j,x]of v.entries()){
    const i=span.start+8*j;
    const raw=bytes.subarray(i,i+8);
    const canonical=parsed.header.littleEndian?Buffer.from(raw).reverse():raw;
    const hx=canonical.toString('hex');
    const y=parsed.header.littleEndian?bytes.readDoubleLE(i):bytes.readDoubleBE(i);
    digest.update(JSON.stringify([span.node,span.label,i,hx]));
    c.words++;
    const decoded=hx===sentinel?null:y;
    assert(Object.is(x,decoded));c.parsedMatch++;
    const rec=Buffer.from(hx,'hex');
    const onDisk=parsed.header.littleEndian?rec.reverse():rec;
    assert(raw.equals(onDisk));c.hexMatch++;
    if(hx===sentinel){c.sentinel++;continue;}
    if(!Number.isFinite(y)){c.nonfinite++;continue;}
    c.finite++;
    if(Object.is(y,-0))c.negativeZero++;
    const token=Object.is(y,-0)?'-0':String(y);
    assert.equal(word(Number(token)),hx);
    c.decimalTaggedMatch++;
    if(crossLanguage){batch.push([hx,token]);if(batch.length>=512)flush();}
    const loss=word(JSON.parse(JSON.stringify(y)))!==hx;
    assert.equal(loss,Object.is(y,-0));
    if(loss)c.plainJSONLoss++;
  }
 }
 return {types:sorted(group),wordsSHA256:digest.digest('hex')};
}
function sorted(o){return Object.fromEntries(Object.entries(o).sort(([a],[b])=>a.localeCompare(b)));}
function readSources(raw,q){
 if(q.sel.selected===null){
   const o=O.read(raw),sources={};
   for(const e of o.entries)
      if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))sources[e.name]=Buffer.from(o.stream(e));
   const selected=P.legacyBody(sources);
   assert(selected);
   return [{role:'legacy',index:0,bytes:Buffer.from(selected.inner)}];
 }
 const a=L.archive(raw),cfg=q.sel.selected;
 const main=a.exact('Config-'+cfg+'-Partition')??(cfg===0?a.exact('Partition'):null);
 const local=a.exact('Config-'+cfg+'-FeatureBodies/LocalBodies');
 const output=[];
 if(main){
   assert(/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(main));
   const d=P.sections(a.read(main),0,codec);
   const result=d.out.flatMap((s,i)=>s.kind==='partition'?[{i,s}]:[])[0];
   // Select the same first parsed primary section as the checked reader.
   if(result)output.push({role:'primary',index:result.i,bytes:Buffer.from(result.s.body)});
 }
 if(local){
   assert(/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/i.test(local));
   const data=a.read(local),G=Buffer.from(P.GUID),segments=[];
   for(let p=data.indexOf(G);p>=4;p=data.indexOf(G,p+1)){
       const z=p+data.readUInt32LE(p-4);
       if(z>data.length)continue;
       const chain=P.sections(data.subarray(0,z),p-4,codec);
       if(!chain.error&&chain.out.length===1&&['partition','plain'].includes(chain.out[0].kind))segments.push(chain.out[0]);
   }
   for(const [i,s]of segments.entries()){
      if(s.kind==='partition'||s.kind==='plain')output.push({role:'local',index:i,bytes:Buffer.from(s.body)});
   }
 }
 return output;
}
const rawReports=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 const sources=readSources(raw,q), reports=[];
 for(const source of sources){
   const parsed=X.parse(source.bytes,true);
   if(parsed.error||!parsed.terminated||parsed.consumed!==parsed.total){
      reports.push({role:source.role,index:source.index,refused:'incomplete source parser'});
      continue;
   }
   reports.push({role:source.role,index:source.index,bytes:source.bytes.length,
      ordered:parsed.header.littleEndian?'LE':'BE',...collect(source.bytes,parsed)});
 }
 const g=graph(raw,q);
 assert(g.sourceParsed.nodes.length&&reports.filter(s=>!s.refused).length>0);
 rawReports.push({h,group,code:q.code,config:q.sel.selected,sections:reports});
}
assert.equal(proof.size,0);
assert.equal(rawReports.length,1214);
assert.equal(word(-0),'8000000000000000');
assert.notEqual(word(JSON.parse(JSON.stringify(-0))),word(-0));
assert.equal(word(Number('-0')),word(-0));
for(const x of [Number.MIN_VALUE,Number.MAX_VALUE,-Number.MIN_VALUE,-Number.MAX_VALUE,0])
 assert.equal(word(Number(String(x))),word(x));
if(crossLanguage)flush();
else console.log(JSON.stringify(rawReports.sort((a,b)=>a.h.localeCompare(b.h))));
}
