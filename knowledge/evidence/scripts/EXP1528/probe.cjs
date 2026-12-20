const senseCircle=c=>{assert(['+','-'].includes(c.values.sense));return c.values.sense==='+'?1:-1;};
const base=JSON.parse(fs.readFileSync(process.env.BASE));
const targets=new Map(base.filter(x=>x.rows.some(r=>r.status==='exact finite supports')).map(x=>[x.h,x.rows.filter(r=>r.status==='exact finite supports')]));
const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),t=targets.get(h),q=proof.get(h);
 if(!t||q?.group!==group)continue;
 targets.delete(h);
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(n=>[n.index,n]));
 const E=new Map(); for(const e of p.nodes.filter(n=>n.type===16)) {if(!E.has(e.values.node_id))E.set(e.values.node_id,[]); E.get(e.values.node_id).push(e);}
 const I=[], safeEntries=new Map();
 const arcArchive=L.archive(raw);
 for(const name of arcArchive.names.filter(n=>new RegExp('(?:^|/)Config-'+q.sel.selected+'-(?:ResolvedFeatures|LWDATA)$','i').test(n))){
    const rr=arcArchive.by.get(name);assert(rr&&rr.size<64*1024*1024);
    const b=arcArchive.ole?Buffer.from(O.read(raw).stream(rr)):require('node:zlib').inflateRawSync(raw.subarray(rr.dataStart,rr.dataStart+rr.compSize),{maxOutputLength:Math.max(1,rr.size)});
    assert.equal(b.length,rr.size);
    if(!arcArchive.ole)assert.equal(require(R+'/src/container/modern').crc32(b),rr.crc);
    safeEntries.set(/LWDATA$/i.test(name)?'lwd':'rf',b);
 }
 const find=(b,x)=>{let n=0,j=-1;if(x.every(z=>z===0)) return null;
    const zeros=x.flatMap((v,k)=>v===0?[k]:[]),hits=new Set();
    for(const method of ['writeDoubleLE','writeDoubleBE'])for(let i=0;i<2**zeros.length;i++){
      const bytes=Buffer.alloc(x.length*8);
      x.forEach((v,k)=>bytes[method](v!==0?v:(i&(1<<zeros.indexOf(k)))?-0:0,k*8));
      j=-1;while((j=b.indexOf(bytes,j+1))!==-1) hits.add(j);
    }return [...hits].sort((a,b)=>a-b);
 };
 for(const r of t)for(const l of r.loops)for(const w of l.directions){
  const es=E.get(w.edge);if(es?.length!==1){I.push({edge:w.edge,status:'ambiguous native edge'});continue;}
  const e=es[0],f=N.get(e.values.fin),o=N.get(f.values.other),c=N.get(e.values.curve);
  assert(c.name==='CIRCLE'&&f.name===o.name&&f.name==='FIN');
  assert(c.values.owner===e.index&&!c.values.geometric_owner&&!(f.values.curve||o.values.curve));
  const A=p.nodes.filter(x=>x.type===81&&[e.index,f.index,o.index,c.index].includes(x.values.owner));
  const attr=A.map(x=>{const d=N.get(x.values.definition),id=N.get(d?.values.identifier);return {name:id?.values.string,fields:x.values.fields.map(v=>{const n=N.get(v);const t=n?.values.values;
     return [n?.name??null,typeof t==='string'?t.length:null,typeof t==='string'&&/^[0-9]+\0?$/.test(t),
       typeof t==='string'&&Number(t.replace(/\0+$/,''))===e.values.node_id];})}});
  const wraps=p.nodes.filter(n=>n.type===133&&n.values.basis_curve===c.index);
  const owners=[c.values.owner,c.values.geometric_owner].map(k=>N.get(k)?.name??null);
  const arcFinCurves=[f,o].map(x=>N.get(x.values.curve)?.name??null);
  const s=N.get(N.get(o.values.vertex).values.point).values.pvec;
  const z=N.get(N.get(f.values.vertex).values.point).values.pvec;
  const {centre:center,normal,radius}=c.values;
  const a1=G.sub(s,center),a2=G.sub(z,center);
  const half=w.ifSimpleSweep==='half';
  const unsigned=G.unit(half?G.cross(normal,a1):G.add(a1,a2));
  const polar=unsigned.map(x=>x*radius*(half?senseCircle(c):1));
  const candidateMid=G.add(center,polar),alternative=G.sub(center,polar);
  const signature=Object.fromEntries([...safeEntries].map(([k,b])=>[k,[center,s,z,candidateMid,alternative,[...center,radius],[...s,...z],[...z,...s]].map(x=>find(b,x))]));
  const nearby=[];
  const rf=safeEntries.get('rf');
  for(const at of signature.rf?.[6]??[])for(let i=Math.max(0,at-1024);i+6<Math.min(rf.length,at+1024);i++){
    if(rf[i]!==255||rf[i+1]!==255)continue;
    const n=rf.readUInt16LE(i+4), t=rf.subarray(i+6,i+6+n).toString('latin1');
    if(n>=3&&n<=65&&/^mo[A-Za-z_0-9]+_c$/.test(t))nearby.push([i,t]);
  }
  I.push({edge:w.edge,signature,nearby,curve:c.values.node_id,wraps:wraps.map(n=>[n.index,n.values.owner,n.values.geometric_owner]),owners,arcFinCurves,attr,attributePointers:[e,f,o,c].map(n=>n.values.attributes_groups||0)});
 }
 const archive=L.archive(raw);
 const ordinary=archive.names.filter(n=>new RegExp('(?:^|/)Config-'+q.sel.selected+'-(?:ResolvedFeatures|LWDATA|FeatureBodies(?:/LocalBodies)?)$', 'i').test(n));
 out.push({h,group,config:q.sel.selected,I,ordinary,wrapperCount:p.nodes.filter(n=>n.type===133).length});
}
assert.equal(targets.size,0);
assert.equal(out.reduce((n,p)=>n+p.I.length,0),109);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));

