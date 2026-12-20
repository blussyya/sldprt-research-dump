function distanceBin(a,b){
 assert(a>0n&&b>0n);
 const below=k=>k>=0?a<(b<<BigInt(2*k)):(a<<BigInt(-2*k))<b;
 let k=Math.floor((a.toString(2).length-b.toString(2).length)/2);
 while(below(k))k--;
 while(!below(k+1))k++;
 return k;
}
function rawSections(raw,q){
 const A=L.archive(raw), codec={inflate:require('node:zlib').inflateSync,inflateRaw:require('node:zlib').inflateRawSync};
 const isPart=/^(?:Contents\/)?(?:Config-0-)?Partition$/i,isLocal=/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i;
 const ord=A.names.find(n=>isPart.test(n)),loc=A.names.find(n=>isLocal.test(n));
 assert(q.sel.selected===0&&ord);
 const list=P.sections(A.read(ord),0,codec).out.filter(x=>x.kind==='partition').slice(0,1).map(x=>['Partition',x,x.start]);
 if(loc){
  const b=A.read(loc),g=Buffer.from(P.GUID);
  for(let p=b.indexOf(g);p>=4;p=b.indexOf(g,p+1)){
   const end=p+b.readUInt32LE(p-4);
   if(end>b.length)continue;
   const chain=P.sections(b.subarray(0,end),p-4,codec);
   if(!chain.error&&chain.out.length===1&&['partition','plain'].includes(chain.out[0].kind))
       list.push(['LocalBodies',chain.out[0],p-4]);
  }
 }
 const mapped=new Map(),fieldIndex=new Map(),sections=[];
 let offset=0;
 for(const [stream,x,frameAt] of list){
  const b=Buffer.from(x.body),parsed=X.parse(b,true);
  if(parsed.error)continue;
  const section=sections.length;
  assert(parsed.terminated&&parsed.total===parsed.consumed);
  const schema=new Map(parsed.edits.map(x=>[x.type,x.fields]));
  sections.push({section,stream,frameAt,expandedLength:b.length,digest:hash(b),littleEndian:parsed.header.littleEndian});
  for(const n of parsed.nodes)mapped.set(n.index+offset,{n,b,section,schema,le:parsed.header.littleEndian});
  for(const a of parsed.spans.filter(x=>/^(EDGE|VERTEX|FACE)\.tolerance$|^BODY\.res_(linear|size)$/.test(x.label)))
      fieldIndex.set((a.node+offset)+':'+a.label,a);
  offset+=parsed.nodes.reduce((m,n)=>Math.max(m,n.index),0);
 }
 const fields=new Map();
 function read(node,key){
  const id=node.index+':'+node.name+'.'+key;
  if(fields.has(id))return fields.get(id);
  const m=mapped.get(node.index),a=fieldIndex.get(id);
  assert(m?.n.name===node.name&&m.n.values.node_id===(node.values.section_node_id??node.values.node_id));
  assert(node.values.merge_section==null||node.values.merge_section===m.section);
  const selected={id,node:node.index,rawNode:m.n.index,section:m.section,field:key,kind:node.name};
  let value=null;
  if(!a){
   assert(!Object.hasOwn(node.values,key)&&!m.schema.get(m.n.type).some(f=>f.name===key));
   Object.assign(selected,{state:'schema omitted'});
  }else{
   assert(a.kind==='f'&&a.end-a.start===8&&a.start>=m.n.start&&a.end<=m.n.end&&a.value===node.values[key]);
   const b=m.b.subarray(a.start,a.end),f=m.le?b.readDoubleLE():b.readDoubleBE();
   assert(a.value===null?f===-3.14158e13:Object.is(f,a.value));
   const tested=[-4,-2,2,4].filter(t=>a.start+t>=m.n.start&&a.end+t<=m.n.end);
   Object.assign(selected,{state:a.value===null?'null sentinel':f===0?'zero':f>0?'positive':'negative',offset:a.start,
       word:b.toString('hex'),byteOrder:m.le?'le':'be',
       shiftedReads:tested.length,shiftMatches:tested.filter(t=>m.b.subarray(a.start+t,a.end+t).equals(b))});
   if(a.value!==null&&f>0)value=exact(f);
  }
  const result={selected,value};fields.set(id,result);return result;
 }
 return {read,fields,sections};
}

function comparison(square,den,readable){
 return Object.fromEntries(Object.entries(readable).map(([role,{selected,value}])=>[role,[selected.id,
  value===null?selected.state:sign(square-value*value*den)===1?'distance exceeds word':
        square===value*value*den?'distance equals word':'distance below word']]));
}
const out=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw);
 if(h!=='0376487174fb6de90bc45d284800ecb425a989f5621f84fcff42ad8c406f87f9')continue;
 const q=proof.get(h);assert(q?.sel?.selected===0);
 const meta=rawSections(raw,q);
 const M=graph(raw,q),p0=M.sourceParsed,N=new Map(p0.nodes.map(r=>[r.index,r])),[F,E,V]=maps(p0,N);
 for(const b of [5480,5865,8310,8695,9080]){
  const B=N.get(b);
  const local=M.faces.filter(f=>f.body===b),lit=local.filter(f=>N.get(F.get(f.id)?.values.surface)?.name==='PLANE');
  const own=p0.nodes.filter(n=>n.name==='FACE'&&[n.values.shell,n.values.front_shell].some(s=>N.get(s)?.values.body===b));
  assert(B?.name==='BODY'&&B.values.body_type===3&&lit.length===own.length&&
         own.every(a=>lit.some(f=>F.get(f.id)?.index===a.index)));
  const faceRows=[];
  assert(L.bodies(p0).find(x=>x.ptr===b)?.member===1);
  const lin=meta.read(B,'res_linear');
  meta.read(B,'res_size');
  for(const n of p0.nodes.filter(n=>((n.name==='EDGE'||n.name==='VERTEX')&&n.values.owner===b)||own.includes(n)))
       meta.read(n,'tolerance');
  for(const f of lit){
   const a=F.get(f.id),p=N.get(a.values.surface),O=vec(p.values.pvec),A=vec(p.values.normal);
   const g=check(f,M,N,F,E,V),fail=new Map(),edges=new Map();
   const faceWord=meta.read(a,'tolerance');
   for(const l of f.loops)for(const c of l.coedges){
    const e=E.get(c.edge),t=N.get(e?.values.curve);
    assert(t?.name==='LINE'&&e.values.owner===b);
    const x=N.get(e.values.fin),y=N.get(x.values.other);
    assert(x?.name==='FIN'&&y?.name==='FIN'&&x.values.edge===e.index&&y.values.edge===e.index&&
           x.values.sense==='+'&&y.values.sense==='-'&&y.values.other===x.index&&
           [x,y].some(fin=>N.get(fin.values.loop)?.values.face===a.index));
    const base=vec(t.values.pvec),D=vec(t.values.direction),planeNorm=dot(A,A),lineNorm=dot(D,D);
    assert(planeNorm>0n&&lineNorm>0n);
    for(const z of [x,y]){
      const v=N.get(z.values.vertex),pt=N.get(v?.values.point);
      assert(v.values.owner===b&&pt?.name==='POINT');
      const d=vec(pt.values.pvec).map((x,i)=>x-O[i]);
      const plane=dot(d,A),vword=meta.read(v,'tolerance'),eword=meta.read(e,'tolerance');
      if(plane!==0n)fail.set(v.index,[distanceBin(plane*plane,planeNorm<<2148n),
          comparison(plane*plane,planeNorm,{point:vword,planeFace:faceWord,bodyLinear:lin})]);
      const w=vec(pt.values.pvec).map((x,i)=>x-base[i]);
      const line=cross(w,D),square=dot(line,line);
      if(square!==0n)edges.set(e.values.node_id+':'+v.index,[e.values.node_id,v.index,distanceBin(square,lineNorm<<2148n),
          comparison(square,lineNorm,{point:vword,edge:eword,incidentFace:faceWord,bodyLinear:lin})]);
    }
   }
   faceRows.push({face:f.id,planeNonzeroVertices:[...fail].sort((a,b)=>a[0]-b[0]),offLineEndpointUses:[...edges.values()].sort((a,b)=>a[0]-b[0]||a[1]-b[1]),geometry:g.extended?.status??g.contain?.status??g.status});
  }
  const prior=JSON.parse(fs.readFileSync(process.env.OLD)).find(x=>x.body===b);
  assert.deepEqual(faceRows.map(x=>({...x,planeNonzeroVertices:x.planeNonzeroVertices.map(([y,[k]])=>[y,k]),
      offLineEndpointUses:x.offLineEndpointUses.map(y=>y.slice(0,3))})),prior.faces);
  out.push({h,code:q.code,config:q.sel.selected,body:b,faces:faceRows});
 }
 console.log(JSON.stringify({bodies:out,sections:meta.sections,fields:[...meta.fields.values()].map(x=>x.selected)
     .sort((a,b)=>a.id.localeCompare(b.id))}));
 break;
}
assert.equal(out.length,5);

