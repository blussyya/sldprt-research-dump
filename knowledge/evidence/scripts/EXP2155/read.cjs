{
const data=JSON.parse(fs.readFileSync(process.argv[7],'utf8'));
const Z=require(R+'/src/container/modern'), zip=require('node:zlib');
const M=new Map(),out=[];
for(const [group,section]of [['original',data.groups.Original],['net',data.groups.Net]]){
 for(const row of section.accepted){
  const t=M.get(row[0])??[];
  t.push({group,row});M.set(row[0],t);
 }
}
function attr(N){
 const atom=new Map(), mod=new Map(), faces=new Map();
 const add=(m,k,v)=>{const a=m.get(k)??[];a.push(v);m.set(k,a);};
 for(const a of N.values()){
  if(a.type!==81)continue;
  const def=N.get(a.values.definition), id=N.get(def?.values.identifier);
  if(def?.type!==80||id?.type!==79)continue;
  const key=id.values.string, owner=N.get(a.values.owner), fields=a.values.fields.map(i=>N.get(i));
  if(owner?.type===12&&['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key)){
   const value=fields.filter(x=>x?.type===82).flatMap(x=>x.values.values);
   if(value.length===1)add(key==='ATOM_ID_2001'?atom:mod,owner.index,value[0]);
  }
  if(owner?.type===14&&key==='FACE_ID_2001'&&fields[2]?.type===82){
   const w=fields[2].values.values;
   if(Array.isArray(w)&&w.length>=5&&w[0]===72)add(faces,owner.index,w[1]);
  }
 }
 return {atom,mod,faces};
}
function radius(s){
 const v=s?.values;
 if(!v)return [];
 if(s.name==='CYLINDER'||s.name==='SPHERE')return [v.radius];
 if(s.name==='TORUS')return [v.minor_radius];
 return s.name==='BLENDED_EDGE'&&v.blend_type==='R'&&v.range?.length===2 ? v.range.map(Math.abs):[];
}
function owned(M,N){
 const hidden=new Set(M.sourceParsed.hidden??[]),out=new Set();
 for(const b of M.bodies.filter(x=>x.type==='solid')){
  const ids=M.sourceParsed.nodes.filter(x=>x.type===12&&!hidden.has(x.index)&&x.values.highest_node_id===b.id&&x.values.body_type===1);
  const shells=new Set(b.regions.flatMap(x=>x.shells.map(y=>y.index)));
  const primary=ids.filter(x=>shells.has(x.values.shell));
  const candidates=primary.length===1?primary:ids;
  if(candidates.length===1)out.add(candidates[0].index);
 }
 return out;
}
const same=(p,v)=>p.length>0&&p.every(x=>Object.is(x,v));
for(const [group,root]of [['original',ORI],['net',NET]])for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,file)),h=hash(raw),prior=M.get(h);
 if(!prior)continue;
 const selected=prior.filter(t=>t.group===group);
 if(!selected.length)continue;
 assert.equal(selected.length,prior.length);M.delete(h);
 const q=proof.get(h),A=Z.isOLE2(raw)?O.read(raw):null,dir=A?A.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const physical=e=>{
  const b=A?Buffer.from(A.stream(e)):zip.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  assert.equal(b.length,e.size);
  if(!A)assert.equal(Z.crc32(b),e.crc);
  return b;
 };
 const read=i=>{
  const e=dir[i],m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i.exec(e?.name??'');
  assert(m);
  return [+m[1],physical(e)];
 };
 const local=new Map();let scoped=null;
 for(const {row}of selected){
  const [h,i,cfg,code,at,feature,atoms,types,priorHits,first]=row;
  if(!local.has(i))local.set(i,read(i));
  const [scope,b]=local.get(i);
  assert(scope===cfg&&b.readUInt32LE(at-4)===0&&Number.isFinite(b.readDoubleLE(at)));
  const firstWasPrimary=first[4]===0&&first[5]===null&&!first[7];
  const base={h,i,cfg,code,at,group,firstWasPrimary};
  if(!q){out.push({...base,status:'not in checked active source cohort'});continue;}
  assert.equal(q.group,group);assert.equal(q.code,code);
  if(q.sel.selected!==cfg){out.push({...base,status:'different selected configuration'});continue;}
  if(!scoped){
   const M0=graph(raw,q),N=new Map(M0.sourceParsed.nodes.map(n=>[n.index,n]));
   scoped=[N,owned(M0,N),attr(N)];
  }
  const [N,owners,A0]=scoped, accepted=[],others=[],offAtom=[],shifts=[0,0,0,0];
  const rawValue=b.readDoubleLE(at), ds=[-4,-2,2,4].map(j=>b.readDoubleLE(at+j));
  for(const n of N.values()){
   if(n.type!==14)continue;
   const body=N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body;
   if(!owners.has(body))continue;
   const s=N.get(n.values.surface),r=radius(s),a=A0.atom.get(body)??[],m=A0.mod.get(body)??[],
         f=A0.faces.get(n.index)??[], named=a.length===1&&m.length===1&&m[0]===feature&&f.includes(feature);
   if(named&&atoms.includes(a[0])){
    for(const [j,v]of ds.entries())shifts[j]+=same(r,v);
    if(same(r,rawValue))accepted.push([body,a[0],n.index,n.values.node_id??null,s.name,n.index===first[1]&&Object.is(n.values.node_id??null,first[2])]);
   }else if(same(r,rawValue)){
    if(named)offAtom.push(n.index);
    else others.push(n.index);
   }
  }
  let rawPrimary=null;
  if(accepted.length===1&&!offAtom.length&&!shifts.some(Boolean)){
   const [body,atom,face,node,kind]=accepted[0], label=dir[i].name.replace(/-ResolvedFeatures$/i,'-Partition');
   let part=dir.filter(e=>e.name===label);
   if(!part.length&&cfg===0&&dir.filter(e=>/Config-\d+-ResolvedFeatures$/i.test(e.name)).length===1)
    part=dir.filter(e=>/^(?:Contents\/)?Partition$/i.test(e.name));
   assert.equal(part.length,1);
   const q0=P.sections(physical(part[0]),0,{inflate:zip.inflateSync,inflateRaw:zip.inflateRawSync});
   assert(!q0.error&&q0.out[0].kind==='partition');
   const bytes=Buffer.from(q0.out[0].body),g=X.parse(bytes,true);
   assert(!g.error&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian);
   const K=new Map(g.nodes.map(x=>[x.index,x])),n=K.get(face),s=K.get(n?.values.surface),f=A0.faces.get(face);
   const key=kind==='TORUS'?'minor_radius':'radius';
   assert(['TORUS','CYLINDER','SPHERE'].includes(kind)&&s?.name===kind&&n?.type===14);
   assert(K.get(n.values.shell)?.values.body===body||K.get(n.values.front_shell)?.values.body===body);
   assert.equal(n.values.node_id,node);assert.equal(K.get(body)?.type,12);
   const sel=N.get(N.get(face).values.surface);
   assert.equal(s.index,sel.index);
   const spans=g.spans.filter(x=>x.node===s.index&&x.label===kind+'.'+key);
   assert.equal(spans.length,1);const [slot]=spans;
   assert.equal(slot.end-slot.start,8);
   assert(bytes.readDoubleBE(slot.start)===rawValue);
   const rawAttrs=attr(K);
   assert.deepEqual(rawAttrs.atom.get(body),[atom]);assert.deepEqual(rawAttrs.mod.get(body),[feature]);
   assert.deepEqual(rawAttrs.faces.get(face),f);
   const be=Buffer.from(bytes.subarray(slot.start,slot.end)).reverse();
   assert.equal(Buffer.compare(be,b.subarray(at,at+8)),0);
   assert(![-4,-2,2,4].some(d=>be.equals(b.subarray(at+d,at+d+8))));
   rawPrimary=[dir.indexOf(part[0]),hash(bytes),s.index,slot.start,slot.end,key];
  }
  out.push({...base,status:'selected source checked',selectedSolidCount:owners.size,
            accepted,offAtomCount:offAtom.length,otherEqualRadiusCount:others.length,shifts,rawPrimary});
 }
}
assert.equal(M.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.at-b.at)));
}
