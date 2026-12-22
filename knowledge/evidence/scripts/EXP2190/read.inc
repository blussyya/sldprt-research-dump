const audit=JSON.parse(fs.readFileSync(PROOF)).rows;
const inv=JSON.parse(fs.readFileSync(S+'/EXP2082/inventory.json'));
const excluded=new Set(['solids','sheets','additionalSourceCases'].flatMap(k=>inv[k].map(r=>r.fileSHA256)));
const admitted=new Map(inv.solids.filter(r=>inv.solids.filter(s=>s.fileSHA256===r.fileSHA256).length===1).map(r=>[r.fileSHA256,r]));
const roster=new Map(audit.filter(q=>q.sel.selected!=null&&q.explicit?.bodies===1&&q.native?.bodies===1&&q.all?.bodies===1&&q.explicit.faces===q.primaryFaces&&q.localKeptFaces===0&&!q.localUnreadable&&!q.primaryUnreadable&&!q.explicit.errors&&(!excluded.has(q.h)||admitted.has(q.h))).map(q=>[q.h,q]));
const count={},classes=new Map(),decoded=new Map(),zlib=require('node:zlib');
const count1=k=>count[k]=(count[k]??0)+1;
for(const [group,root] of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=roster.get(h);
 if(!q||q.group!==group)continue;
 roster.delete(h); count1('pinnedSelectedSingleCandidate');
 const a=L.archive(raw),n=q.sel.selected, known=admitted.get(h);
 assert(+a.code===+q.code);
 if(known)assert(known.config===n);
 const m=a.names.filter(x=>new RegExp('^(?:Contents/)?(?:Config-'+n+'-)?Partition$','i').test(x)&&(!/^(Contents\/)?Partition$/i.test(x)||n===0));
 if(m.length!==1){count1('notUniquePrimaryName');continue;}
 const localName=a.names.some(s=>new RegExp('^(?:Contents/)?Config-'+n+'-FeatureBodies/LocalBodies$','i').test(s));
 const sb=a.read(m[0]), p=P.sections(sb,0,{inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync});
 const transmits=(p.out??[]).filter(x=>x.kind==='partition');
 if(p.error||transmits.length!==1){count1('notExactlyOnePrimaryTransmit');continue;}
 const bytes=Buffer.from(transmits[0].body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.total!==g.consumed){count1('incomplete');continue;}
 const bodies=L.bodies(g);
 if(bodies.length!==1||bodies[0].member!==1||bodies[0].type!=='solid'||g.nodes.filter(r=>r.name==='BODY').length!==1){count1('notExactlyOneRawSolid');continue;}
 const digest=hash(bytes), v=classes.get(digest)??{bytes,data:[]};
 assert(bytes.equals(v.bytes));
 v.data.push({h,group,code:+q.code,config:n,selection:q.sel.why,localName,wholeProof:known?.wholeProof??null});
 decoded.set(h,{digest,length:bytes.length,known:!!known});
 classes.set(digest,v); count1('eligible');if(localName)count1('namedLocalStreamNeverOpened');
}
assert.equal(roster.size,0);
const pairedSizes=new Map();
for(const v of classes.values()) for(const r of v.data){
  const k=v.bytes.length,t=pairedSizes.get(k)??[0,0];t[r.wholeProof?0:1]++;pairedSizes.set(k,t);
  count1(r.wholeProof?'certifiedSource':'notInInventory');
}
const crossSize=[...pairedSizes.values()].filter(x=>x.every(Boolean));
count.crossInventorySameLengthGroups=crossSize.length;
count.crossInventorySameLengthPairs=crossSize.reduce((n,[a,b])=>n+a*b,0);
const needed=new Set(), pairs=[];
for(const [length,t] of pairedSizes){
 if(!t.every(Boolean))continue;
 const candidates=[...decoded].filter(([,r])=>r.length===length);
 for(const [a,x] of candidates)for(const [b,y] of candidates){
  if(!x.known||y.known)continue;
  needed.add(a);needed.add(b);pairs.push([a,b,length]);
 }
}
assert(pairs.length===26);
const inputs=new Map();
for(const v of classes.values())for(const r of v.data)if(needed.has(r.h)){
 const g=X.parse(v.bytes,true);
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
 const idx=new Map(g.nodes.map((n,i)=>[n.index,i]));
 assert(idx.size===g.nodes.length);
 const fields=new Map();
 for(const a of g.spans){
  if(a.node===undefined||a.label==='node_index')continue;
  const y=fields.get(a.node)??[];
  if(a.kind==='p'){
   const x=[];let k=a.start;
   const word=i=>g.header.littleEndian?v.bytes.readInt16LE(i):v.bytes.readInt16BE(i);
   while(k<a.end){
    const w=word(k);k+=2;
    assert(w!==0);
    let n=w-1;
    if(w<0){const q=word(k);assert(q>0);k+=2;n=q*32767-w-1;}
    x.push(n===0?['null']:idx.has(n)?['node',idx.get(n)]:['unresolved',n]);
   }
   assert(k===a.end);
   y.push([a.label,a.kind,x]);
  }else y.push([a.label,a.kind,v.bytes.subarray(a.start,a.end).toString('hex')]);
  fields.set(a.node,y);
 }
 inputs.set(r.h,{r,nodes:g.nodes.map(n=>[n.name,fields.get(n.index)??[]]),
   unowned:g.spans.filter(x=>x.node===undefined&&x.label!=='node_index').map(x=>x.label)});
}
const report=pairs.sort((a,b)=>a[0].localeCompare(b[0])||a[1].localeCompare(b[1])).map(([a,b,length])=>{
 const A=inputs.get(a),B=inputs.get(b),ka=A.nodes.map(n=>n[0]),kb=B.nodes.map(n=>n[0]);
 let first=null, firstNativePayload=null, diffCount=0;
 for(let i=0;i<Math.max(ka.length,kb.length);i++){
  if(ka[i]!==kb[i]){
   first??={position:i,family:'nodeType',a:ka[i]??null,b:kb[i]??null};
   firstNativePayload??={position:i,family:'nodeType',a:ka[i]??null,b:kb[i]??null};
   break;
  }
  const x=A.nodes[i][1],y=B.nodes[i][1];
  for(let j=0;j<Math.max(x.length,y.length);j++){
   if(JSON.stringify(x[j])===JSON.stringify(y[j]))continue;
   const f={position:i,fieldIndex:j,family:'field',type:ka[i],
    a:x[j]?.[0]??null,b:y[j]?.[0]??null,kind:x[j]?.[1]??null};
   first??=f; diffCount++;
   if(!/\.node_id$/.test(f.a??'')||f.a!==f.b)firstNativePayload??=f;
  }
 }
 function multiset(k){
    return Object.fromEntries([...new Set(k)].sort().map(t=>[t,k.filter(z=>z===t).length]));
 }
 const ta=multiset(ka),tb=multiset(kb);
 const differingTypes=[...new Set([...Object.keys(ta),...Object.keys(tb)])].sort()
   .filter(k=>(ta[k]??0)!==(tb[k]??0)).map(k=>[k,ta[k]??0,tb[k]??0]);
 const geo=/^(POINT|LINE|CIRCLE|ELLIPSE|PLANE|CYLINDER|CONE|SPHERE|TORUS|TRIMMED_CURVE|BSPLINE_VERTICES|KNOT_SET)\.(pvec|centre|normal|axis|x_axis|direction|radius|major_radius|minor_radius|sin_half_angle|cos_half_angle|point_1|point_2|parm_1|parm_2|vertices|knots)$/;
 const geom=arr=>{
    const m=new Map();
    for(const [,fields] of arr)for(const q of fields)if(geo.test(q[0])){
      const z=m.get(q[0])??[];z.push(JSON.stringify(q.slice(1)));m.set(q[0],z);
    }
    return m;
 };
 const ga=geom(A.nodes),gb=geom(B.nodes);
 const differingGeometryFields=[...new Set([...ga.keys(),...gb.keys()])].sort().filter(k=>
   JSON.stringify((ga.get(k)??[]).sort())!==JSON.stringify((gb.get(k)??[]).sort()));
 return {a:A.r,b:B.r,length,counts:[ka.length,kb.length],differingTypes,differingGeometryFields,first,firstBeyondSavedNodeID:firstNativePayload,
   identicalOrderedTypedGraph:first===null,differingFieldsBeforeTypeBreak:diffCount};
});
console.log(JSON.stringify({count,pairs:report},null,0));
