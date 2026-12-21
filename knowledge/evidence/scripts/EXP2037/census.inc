const inventory=JSON.parse(fs.readFileSync(S+'/EXP2026/inventory.json'));
const accepted=new Set([...inventory.solids,...inventory.sheets,...inventory.additionalSourceCases].map(x=>x.fileSHA256));
const counts={}, queue=[];
const bump=(d,k)=>d[k]=(d[k]??0)+1;
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 const c=counts[group]??={};bump(c,'graphs');
 const M=graph(raw,q),g=M.sourceParsed,N=new Map(g.nodes.map(n=>[n.index,n])), H=new Set(g.hidden??[]);
 const tagged=g.nodes.filter(n=>n.type===12&&!H.has(n.index));
 assert(tagged.length===M.bodies.length);
 for(const b of tagged){
  const kind=b.values.body_type;
  bump(c,'bodyType'+kind);
  if(kind!==1)continue;
  const regions=g.nodes.filter(n=>n.type===19&&n.values.body===b.index), rr=new Set(regions.map(n=>n.index));
  const shells=g.nodes.filter(n=>n.type===13&&(n.values.body===b.index||rr.has(n.values.region)));
  const shellIDs=new Set(shells.map(n=>n.index)), faces=g.nodes.filter(n=>n.type===14&&[n.values.shell,n.values.front_shell].some(s=>shellIDs.has(s)));
  assert(faces.length===M.faces.filter(f=>f.body===b.index).length);
  const ownEdges=g.nodes.filter(n=>n.type===16&&n.values.owner===b.index);
  const anc=new Map(faces.map(n=>[n.index,n.index]));
  function root(i){while(anc.get(i)!==i)i=anc.get(i);return i;}
  const fset=new Set(faces.map(n=>n.index)), crossings=[];
  let bad=0;
  for(const e of ownEdges){
   const a=N.get(e.values.fin),z=N.get(a?.values.other);
   const f=a?.type===17?N.get(a.values.loop)?.values.face:null,
         j=z?.type===17?N.get(z.values.loop)?.values.face:null;
   if(a?.type!==17||z?.type!==17||z.values.other!==a.index||a.values.edge!==e.index||z.values.edge!==e.index||!fset.has(f)||!fset.has(j)){bad++;continue;}
   anc.set(root(f),root(j));
   if(N.get(f).values.front_shell!==N.get(j).values.front_shell)crossings.push(e.index);
  }
  const components=new Map();
  for(const f of faces){
   const k=root(f.index);if(!components.has(k))components.set(k,[]);components.get(k).push(f);
  }
  const V=regions.filter(r=>r.values.type==='V').length;
  bump(c,'solidDistinctFaces'+String(components.size!==1));
  if(V>1)bump(c,'extraVoidRegions');
  if(V>1||components.size>1||shells.length>2||!faces.length||!regions.length){
   const summary=nodes=>{const m={};for(const a of nodes)bump(m,N.get(a.values.surface)?.name??'missing');return m;};
   const rp=regions.map(r=>[r.index,r.values.type,shells.filter(s=>s.values.region===r.index).map(s=>s.index)]);
   const fp=[...components.values()].map(v=>[v.length,summary(v),[...new Set(v.map(f=>f.values.front_shell))],[...new Set(v.map(f=>f.values.shell))],v.length<=3?v.map(z=>[z.index,z.values.surface,z.values.loop]):null]);
   queue.push({h,group,config:q.sel.selected,code:q.code,body:b.index,alreadyInventoried:accepted.has(h),faces:faces.length,edges:ownEdges.length,
    bad,regionShells:rp,unownedShells:shells.filter(s=>!rr.has(s.values.region)).map(s=>s.index),components:fp,crossingVoidEdges:crossings.length});
  }
 }
}
assert(proof.size===0);
console.log(JSON.stringify({counts,queue:queue.sort((a,b)=>a.h.localeCompare(b.h)||a.body-b.body)}));
