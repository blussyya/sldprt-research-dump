{
const Z=require(R+'/src/container/modern'),zip=require('node:zlib');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const want=new Map(JSON.parse(fs.readFileSync(process.argv[7],'utf8')).rows),out=[];
const codec={inflate:zip.inflateSync,inflateRaw:zip.inflateRawSync};
const rp=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i,
      pp=/^(?:Contents\/)?Config-(\d+)-Partition$/i;
function cacheNames(nodes,filter){
 const N=new Map(nodes.map(x=>[x.index,x])),M=new Map();
 for(const n of nodes){
  if(n.type!==81)continue;
  const d=N.get(n.values.definition),id=N.get(d?.values.identifier),ty=id?.values.string;
  if(d?.type!==80||id?.type!==79||!['FACE_ID_2001','EDGE_ID_2001'].includes(ty))continue;
  const face=ty==='FACE_ID_2001',o=N.get(n.values.owner),values=N.get(n.values.fields?.[2]),w=values?.values.values;
  if(o?.type!==(face?14:16)||values?.type!==82||!Array.isArray(w)||w.length<5)continue;
  const k=w[1]+':'+(w[2]>>>0);
  if(!filter.has(k))continue;
  const body=face?N.get(o.values.shell)?.values.body||N.get(o.values.front_shell)?.values.body:o.values.owner;
  if(N.get(body)?.type!==12)continue;
  const a=M.get(k)??[];
  a.push({kind:face?'face':'edge',body,owner:o.index,stored:o.values.node_id??null,t:w[0],v:w.slice(4),attr:n.index,valueNode:values.index});
  M.set(k,a);
 }
 return M;
}
function selected(M){
 const p=M.sourceParsed,N=new Map(p.nodes.map(x=>[x.index,x])),hidden=new Set(p.hidden??[]),out=new Set();
 for(const b of M.bodies.filter(x=>x.type==='solid')){
  const all=p.nodes.filter(n=>n.type===12&&!hidden.has(n.index)&&n.values.highest_node_id===b.id&&n.values.body_type===1);
  const heads=new Set(b.regions.flatMap(x=>x.shells.map(y=>y.index)));
  const only=all.filter(x=>heads.has(x.values.shell)),ok=only.length===1?only:all;
  if(ok.length===1)out.add(ok[0].index);
 }
 return out;
}
const shifts=[-4,-2,2,4],high=t=>32768<=t&&t<65535;
function count(M,row,allowed){
 const fit=(x,v)=>x.t===row.t&&x.v.length===3&&x.v.every((w,i)=>w===v[i]);
 const W=(M.get(row.key)??[]).filter(x=>!allowed||allowed.has(x.body));
 const hit=[...new Map(W.filter(x=>fit(x,row.words)).map(x=>[x.kind+':'+x.body+':'+x.owner,
              [x.kind,x.body,x.owner,x.stored,x.attr,x.valueNode]])).values()];
 return {count:hit.length,hit,shift:row.shift.map(v=>W.some(x=>fit(x,v))),
         sameTypeOtherWords:W.filter(x=>x.t===row.t&&x.v.length===3&&!fit(x,row.words)).length,
         widerEqualPrefix:W.filter(x=>x.t===row.t&&x.v.length>3&&row.words.every((v,j)=>x.v[j]===v)).length};
}
for(const file of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,file)),h=hash(raw),target=want.get(h);if(!target)continue;
 want.delete(h);
 const q=proof.get(h);assert(q&&q.group==='original');
 const A=Z.isOLE2(raw)?O.read(raw):null,dir=A?A.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 function read(e){
  assert(e&&(rp.test(e.name)||pp.test(e.name)));
  const b=A?Buffer.from(A.stream(e)):zip.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  assert.equal(b.length,e.size);if(!A)assert.equal(Z.crc32(b),e.crc);
  return b;
 }
 const files=new Map(),K=new Set(),rows=[];
 for(const [i,a,t,words,size]of target){
  if(!files.has(i)){
   const e=dir[i],m=rp.exec(e?.name??'');assert(m);files.set(i,[+m[1],read(e)]);
  }
  const [cfg,b]=files.get(i);assert.equal(b.length,size);
  assert(high(b.readUInt16LE(a-16))&&b.readUInt16LE(a-14)<32767&&high(b.readUInt16LE(a-12)));
  const doc=b.readUInt16LE(a-10),o=b.readUInt32LE(a-8),stamp=b.readUInt32LE(a-4);
  assert(doc>0&&doc<32767&&o>0&&stamp>=720000000&&stamp<=2200000000);
  const v=p=>[0,4,8].map(d=>b.readInt32LE(p+d));
  assert.deepEqual(v(a),words);
  const key=o+':'+stamp;K.add(key);rows.push({cfg,i,a,t,words,key,shift:shifts.map(d=>v(a+d))});
 }
 const active=graph(raw,q),solid=selected(active),A0=cacheNames(active.sourceParsed.nodes,K),sources=new Map();
 for(const e of dir){
  const m=pp.exec(e.name);if(!m)continue;
  const cfg=+m[1];assert(!sources.has(cfg));sources.set(cfg,e);
 }
 assert(sources.size>=3&&sources.has(q.sel.selected));
 const cfgs=[...sources.keys()].sort((a,b)=>a-b),store=new Map();
 const byCfg=new Map();
 for(const r of rows){const L=byCfg.get(r.cfg)??[];L.push(r);byCfg.set(r.cfg,L);}
 function check(cfg,history){
  if(store.has(cfg)&&(!history||store.get(cfg).done))return store.get(cfg);
  const e=sources.get(cfg);assert(e);
  const frames=P.sections(read(e),0,codec);
  assert(!frames.error&&frames.out[0]?.kind==='partition');
  const bytes=Buffer.from(frames.out[0].body),parsed=X.parse(bytes,true);
  assert(!parsed.error&&parsed.terminated&&parsed.consumed===parsed.total);
  const v={head:cacheNames(parsed.nodes,K),hash:hash(bytes),physical:dir.indexOf(e),done:history,bytes,parsed,
           deltaStatus:'not run',steps:0,match:new Map()};
  if(history&&frames.out[1]?.kind==='deltas'){
   const targets=byCfg.get(cfg)??[],keys=new Set(targets.map(r=>r.key));
   const r=delta(Buffer.from(frames.out[1].body),{bytes,parsed},X,(step,live)=>{
    v.steps++;
    const L=cacheNames([...live.values()],keys);
    for(const r of targets){
     if(!L.has(r.key))continue;
     const k=r.i+':'+r.a,n=count(L,r);
     if(!n.count&&!n.shift.some(Boolean))continue;
     const old=v.match.get(k)??{hits:0,shifts:0,first:null};
     if(n.count){
      old.hits++;
      old.first??=[step.id,n.count,n.hit];
     }
     old.shifts+=n.shift.some(Boolean);v.match.set(k,old);
    }
   });
   v.deltaStatus=r.error||Object.keys(r.mismatch??{}).length?'refused':'checked';
   if(v.deltaStatus==='refused'){v.steps=0;v.match.clear();}
  }else if(history)v.deltaStatus='no history frame';
  store.set(cfg,v);return v;
 }
 function rawMatch(frame,hit,r){
   const [kind,body,owner,stored,attribute,val]=hit;
   const {bytes,parsed}=frame,N=new Map(parsed.nodes.map(x=>[x.index,x])),o=N.get(owner),n=N.get(attribute),v=N.get(val);
   assert.equal(o?.type,kind==='face'?14:16);assert.equal(o.values.node_id??null,stored);assert.equal(N.get(body)?.type,12);
   const b=kind==='face'?N.get(o.values.shell)?.values.body||N.get(o.values.front_shell)?.values.body:o.values.owner;
   const def=N.get(n?.values.definition),id=N.get(def?.values.identifier);
   assert.equal(b,body);assert(n?.type===81&&n.values.owner===owner&&n.values.fields[2]===val&&def?.type===80&&id?.type===79);
   assert.equal(id.values.string,kind.toUpperCase()+'_ID_2001');
   const slot=parsed.spans.find(x=>x.node===val&&x.label==='INT_VALUES.values'),w=v?.values.values;
   assert(v?.type===82&&Array.isArray(w)&&w.length===7&&slot?.end-slot?.start===28);
   assert(w[0]===r.t&&w[1]+':'+(w[2]>>>0)===r.key&&r.words.every((x,i)=>w[i+4]===x));
   assert(w.every((x,i)=>x===bytes.readInt32BE(slot.start+4*i)));
   const f=files.get(r.i)[1],expected=Buffer.alloc(12);
   w.slice(4).forEach((x,j)=>expected.writeInt32LE(x,4*j));
   assert(expected.equals(f.subarray(r.a,r.a+12)));
   assert(!shifts.some(x=>expected.equals(f.subarray(r.a+x,r.a+x+12))));
   const surface=N.get(o.values[kind==='face'?'surface':'curve']);
   const fields={PLANE:['pvec','normal','x_axis'],CYLINDER:['pvec','axis','x_axis','radius'],
                  CONE:['pvec','axis','x_axis','radius','sine','cosine'],TORUS:['pvec','axis','x_axis','major_radius','minor_radius'],
                  SPHERE:['pvec','axis','x_axis','radius']}[surface?.name]??[];
   const carrierBytes=fields.map(k=>{
    const x=parsed.spans.find(x=>x.node===surface.index&&x.label===surface.name+'.'+k), v=surface.values[k];
    if(!x||v===undefined)return null;
    const values=Array.isArray(v)?v:[v];
    assert(x.end-x.start===8*values.length&&values.every((n,i)=>Object.is(n,bytes.readDoubleBE(x.start+8*i))));
    return bytes.subarray(x.start,x.end);
   });
   return {slots:[frame.physical,frame.hash,slot.start+16,slot.end],carrier:[surface?.index??null,surface?.name??null],
           signature:fields.length&&carrierBytes.every(Boolean)?hash(Buffer.concat(carrierBytes)):null};
 }
 for(const r of rows){
  const {cfg,i,a,t}=r,own=check(cfg,true),other=cfgs.filter(c=>c!==cfg&&c!==q.sel.selected).slice(0,2);
  assert.equal(other.length,2);
  const sib=other.map(c=>{const b=check(c,false);return [c,b.hash,count(b.head,r)];});
  const ownHead=count(own.head,r),current=count(A0,r,solid);
  let rawPrimary=null;
  if(current.count===1&&!sib.some(s=>s[2].count)&&!current.shift.some(Boolean)){
   assert.equal(ownHead.count,1);
   const x=rawMatch(own,ownHead.hit[0],r),y=rawMatch(check(q.sel.selected,false),current.hit[0],r);
   rawPrimary={own:x.slots,selected:y.slots,ownCarrier:x.carrier,selectedCarrier:y.carrier,
               literalAnalyticCarrierWordsEqual:x.signature&&y.signature?x.signature===y.signature:null};
  }
  out.push({h,c:q.code,i,a,t,cfg,selected:q.sel.selected,selectedSolids:solid.size,ownHead,
            ownPrimary:[own.physical,own.hash],ownHistory:own.match.get(i+':'+a)??null,ownSteps:own.steps,
            ownHistoryStatus:own.deltaStatus,active:current,siblings:sib,rawPrimary});
 }
}
assert.equal(want.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
}
