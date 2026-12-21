{
const Z=require(R+'/src/container/modern'),zip=require('node:zlib');
const I=new Map(),out=[],norm=[-4,-2,2,4];
const K=Buffer.alloc(16);K.writeDoubleLE(1e100);K.writeDoubleLE(1e100,8);
const high=x=>32768<=x&&x<65535;
for(const [group,file]of [['original',process.argv[7]],['net',process.argv[8]]]){
 for(const r of JSON.parse(fs.readFileSync(file,'utf8'))){
  const all=I.get(r.h)??[];
  if(r.guard&&r.nonzero&&r.hits){
   all.push({...r,group});
   I.set(r.h,all);
  }
 }
}
function prefix(b,z){
 if(z<0||z+40>b.length||!high(b.readUInt16LE(z)))return false;
 const a=b.readUInt32LE(z+2),v=b.readUInt32LE(z+6),k=b.readUInt32LE(z+10);
 return ((a===1&&v===0)||(a===0xffffffff&&v===0xffffffff))&&k>=1&&k<=4096
   &&b.subarray(z+22,z+38).equals(K)&&b.readUInt16LE(z+38)===0;
}
function id(b,a){
 if(a<0||a+16>b.length||!high(b.readUInt16LE(a))||!high(b.readUInt16LE(a+4))
    ||b.readUInt16LE(a+2)!==0||b.readUInt16LE(a+6)>=32767)return null;
 const w=b.readUInt32LE(a+8),t=b.readUInt32LE(a+12);
 return w>0&&w<65536&&t>=700000000&&t<=2200000000?[w+':'+t,b.readUInt16LE(a+6)]:null;
}
function selected(M){
 const p=M.sourceParsed,N=new Map(p.nodes.map(x=>[x.index,x])),hidden=new Set(p.hidden??[]),ret=new Set();
 let refused=0;
 for(const b of M.bodies.filter(x=>x.type==='solid')){
  const all=p.nodes.filter(n=>n.type===12&&!hidden.has(n.index)&&n.values.highest_node_id===b.id&&n.values.body_type===1);
  const heads=new Set(b.regions.flatMap(x=>x.shells.map(y=>y.index)));
  const only=all.filter(x=>heads.has(x.values.shell));
  const allowed=only.length===1?only:all;
  if(allowed.length===1)ret.add(allowed[0].index);else refused++;
 }
 return {N,ret,refused};
}
function names(N,solids){
 const ret=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const def=N.get(n.values.definition),ident=N.get(def?.values.identifier),type=ident?.values.string;
  if(def?.type!==80||ident?.type!==79||!['FACE_ID_2001','EDGE_ID_2001'].includes(type))continue;
  const face=type==='FACE_ID_2001', o=N.get(n.values.owner),x=N.get(n.values.fields?.[2]),w=x?.values.values;
  if(o?.type!==(face?14:16)||x?.type!==82||!Array.isArray(w)||w.length<5)continue;
  const body=face?N.get(o.values.shell)?.values.body||N.get(o.values.front_shell)?.values.body:o.values.owner;
  if(!solids.has(body))continue;
  const key=w[1]+':'+(w[2]>>>0),a=ret.get(key)??[];
  a.push([face?'face':'edge',body,o.index,o.values.node_id??null,w[0],w.length-4,w[4]]);
  ret.set(key,a);
 }
 return ret;
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,file)),h=hash(raw),want=I.get(h);
 if(!want||want[0].group!==group)continue;
 I.delete(h);
 const A=Z.isOLE2(raw)?O.read(raw):null,dir=A?A.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const q=proof.get(h), cache=new Map();let active=null;
 for(const r of want){
  const {i,c,cfg,a,z,dg}=r;
  if(!cache.has(i)){
   const e=dir[i],m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i.exec(e?.name??'');assert(m);
   const b=A?Buffer.from(A.stream(e)):zip.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
   assert.equal(b.length,e.size);if(!A)assert.equal(Z.crc32(b),e.crc);
   assert.equal(hash(b),dg);assert.equal(+m[1],cfg);cache.set(i,b);
  }
  const b=cache.get(i),l=id(b,a-16),rr=id(b,z+40);
  assert(l&&prefix(b,z)&&[8,12,16,20].includes(z-a));assert.equal(!!rr,r.following);
  const sameKey=l[0]===rr?.[0], word=b.readInt32LE(a);
  assert(word>0&&word<65536);
  const base={h,i,c,cfg,a,z,group,sameKey,following:!!rr,localDocument:l[1]===0,priorExact:r.hits.length>0};
  if(!q){out.push({...base,status:'outside independent selected-source scope'});continue;}
  assert.equal(q.group,group);assert.equal(q.code,c);
  if(q.sel.selected!==cfg){out.push({...base,status:'another configuration is selected'});continue;}
  if(!active){
   const M=graph(raw,q),p=selected(M);
   active=[p.ret.size,p.refused,names(p.N,p.ret)];
  }
  const [solidCount,refused,A0]=active,x=A0.get(l[0])??[],y=A0.get(rr?.[0])??[];
  const candidates=x.filter(v=>v[5]===1&&v[6]===word),
    wider=x.filter(v=>v[5]!==1&&v[6]===word),
    competitors=x.filter(v=>v[5]===1&&v[6]!==word),
    rHits=y.filter(v=>v[6]===word),shift=norm.map(d=>x.some(v=>v[5]===1&&v[6]===b.readInt32LE(a+d)));
  const unique=[...new Map(candidates.map(v=>[v.slice(0,3).join(':'),v.slice(0,6)])).values()];
   let rawPrimary=null;
  if(unique.length===1&&!refused&&rr&&!sameKey&&!rHits.length&&!wider.length&&!competitors.length&&!shift.some(Boolean)){
   const [kind,body,owner,stored,type,count]=unique[0];assert.equal(count,1);
   const label=dir[i].name.replace(/-ResolvedFeatures$/i,'-Partition');
   let parts=dir.filter(e=>e.name===label);
   if(!parts.length&&cfg===0&&dir.filter(e=>/Config-\d+-ResolvedFeatures$/i.test(e.name)).length===1)
    parts=dir.filter(e=>/^(?:Contents\/)?Partition$/i.test(e.name));
   assert.equal(parts.length,1);
   const p0=parts[0],data=A?Buffer.from(A.stream(p0)):zip.inflateRawSync(raw.subarray(p0.dataStart,p0.dataStart+p0.compSize),{maxOutputLength:Math.max(1,p0.size)});
   assert.equal(data.length,p0.size);if(!A)assert.equal(Z.crc32(data),p0.crc);
   const p1=P.sections(data,0,{inflate:zip.inflateSync,inflateRaw:zip.inflateRawSync});
   assert(!p1.error&&p1.out[0]?.kind==='partition');
   const src=Buffer.from(p1.out[0].body),g=X.parse(src,true);
   assert(!g.error&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian);
   const N=new Map(g.nodes.map(n=>[n.index,n])),own=N.get(owner);
   assert.equal(own?.type,kind==='face'?14:16);
   assert.equal(own.values.node_id??null,stored);
   assert.equal(kind==='face'?(N.get(own.values.shell)?.values.body||N.get(own.values.front_shell)?.values.body):own.values.owner,body);
   assert.equal(N.get(body)?.type,12);
   const attr=[];
   for(const node of N.values()){
    if(node.type!==81||node.values.owner!==owner)continue;
    const def=N.get(node.values.definition), name=N.get(def?.values.identifier), val=N.get(node.values.fields?.[2]);
    if(def?.type!==80||name?.type!==79||name.values.string!==kind.toUpperCase()+'_ID_2001'||val?.type!==82)continue;
    const span=g.spans.find(x=>x.node===val.index&&x.label==='INT_VALUES.values'), t=val.values.values;
    if(t.length!==5||t[0]!==type||t[1]+':'+(t[2]>>>0)!==l[0]||t[4]!==word)continue;
    assert(span&&span.end-span.start===20);
    assert(t.every((v,j)=>v===src.readInt32BE(span.start+4*j)));
    const last=span.start+16;
    assert(Buffer.from(src.subarray(last,last+4)).reverse().equals(b.subarray(a,a+4)));
    assert(!norm.some(d=>Buffer.from(src.subarray(last,last+4)).reverse().equals(b.subarray(a+d,a+d+4))));
    attr.push([node.index,val.index,last,last+4]);
   }
   assert.equal(attr.length,1);
   const carrier=N.get(own.values[kind==='face'?'surface':'curve']);
   rawPrimary=[dir.indexOf(p0),hash(src),attr[0],carrier?.index??null,carrier?.name??null];
  }
  out.push({...base,status:'selected source checked',solidCount,refused, priorOnly:r.hits.length>0&&unique.length===0,
   stampCount:x.length, hits:unique, wider:wider.length,competitors:competitors.length,right:rHits.length,shift,rawPrimary});
 }
}
assert.equal(I.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
}
