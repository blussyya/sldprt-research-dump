const trimRows=[];
const W=x=>Array.isArray(x)?x.map(W):(()=>{const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');})();
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 const g=graph(raw,q),N=new Map(g.sourceParsed.nodes.map(n=>[n.index,n]));
 const E=new Map(),V=new Map(),F=new Map();
 const hidden=new Set(g.sourceParsed.hidden??[]);
 let next=g.sourceParsed.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 for(const [type,map]of [[14,F],[16,E],[18,V]]){
    const owner=n=>type===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
    const local=new Set();
    for(const n of g.sourceParsed.nodes.filter(n=>n.type===type).sort((a,b)=>hidden.has(owner(a))-hidden.has(owner(b))||a.index-b.index)){
      const id=local.has(n.values.node_id)?next++:n.values.node_id;local.add(n.values.node_id);
      if(!hidden.has(owner(n)))map.set(id,n);
    }
 }
 for(const e of g.edges.values()){
  let target=e.curve,depth=0;while(target.type==='trimmed'){target=target.basis;depth++;}
  if(!depth||target.type!=='circle')continue;
  const z={h,group,config:q.sel.selected,code:q.code,edge:e.id,depth};
  const end=r=>trimRows.push({...z,...r});
  if(depth!==1){end({status:'nested trimmed wrappers'});continue;}
  const edge=E.get(e.id),t=N.get(edge?.values.curve),c=N.get(t?.values.basis_curve);
  if(t?.name!=='TRIMMED_CURVE'||c?.name!=='CIRCLE'||e.curve.node!==t.values.node_id||target.node!==c.values.node_id)
      {end({status:'raw EDGE wrapper binding'});continue;}
  const p=N.get(edge.values.fin),o=N.get(p?.values.other),body=N.get(edge.values.owner);
  if(p?.name!=='FIN'||o?.name!=='FIN'||p.values.sense!=='+'||o.values.sense!=='-'||o.values.other!==p.index||
     p.values.edge!==edge.index||o.values.edge!==edge.index||body?.name!=='BODY')
      {end({status:'raw FIN reversal or owner'});continue;}
  const finRoles=[];
  let ok=true;
  for(const a of [p,o]){
    const l=N.get(a.values.loop),f=N.get(l?.values.face),s=N.get(f?.values.surface);
    if(l?.name!=='LOOP'||f?.name!=='FACE'||![f.values.shell,f.values.front_shell].some(k=>N.get(k)?.values.body===body.index)||
       N.get(a.values.forward)?.values.backward!==a.index||N.get(a.values.backward)?.values.forward!==a.index)
       {ok=false;break;}
    const plane=s?.name==='PLANE'?{p:W(s.values.pvec),n:W(s.values.normal)}:null;
    const parentPC=g.sourceParsed.nodes.filter(z=>z.name==='SP_CURVE'&&[t.index,c.index].includes(z.values.original));
    const pc=parentPC.filter(z=>z.values.surface===s?.index);
    finRoles.push({plane,coupledPCurveCount:pc.length,otherCoupledPCurveCount:parentPC.length-pc.length,node:a.index,loop:l.index,face:f.values.node_id,sense:a.values.sense,ownerSurface:s?.name??null,curveOverride:N.get(a.values.curve)?.name??null});
  }
  if(!ok){end({status:'raw LOOP/face ownership'});continue;}
  const vv=[o.values.vertex||0,p.values.vertex||0];
  let vp=null;
  if(vv.every(Boolean)){
    const v=vv.map(k=>N.get(k)),w=v.map(k=>N.get(k?.values.point));
    if(v.some(k=>k?.name!=='VERTEX')||w.some(k=>k?.name!=='POINT')||e.v?.length!==2||
      !e.v.every((id,i)=>V.get(id)?.index===vv[i]&&JSON.stringify(g.vertices.get(id)?.p)===JSON.stringify(w[i].values.pvec)))
      {end({status:'raw VERTEX POINT binding'});continue;}
    vp=w.map(k=>W(k.values.pvec));
  }else if(vv.some(Boolean)||e.v!==null){end({status:'one missing vertex only'});continue;}
  const {pvec,centre,normal,x_axis,radius,sense}=c.values;
  const a=t.values;
  end({status:'typed direct circle trim',wrapper:t.values.node_id,circle:c.values.node_id,rawSense:[a.sense,sense],edgeSense:e.sameSense,finRoles,
     vertexMode:vv[0]===vv[1]?(vv[0]?'same raw vertex':'vertexless'):'two distinct vertices',
     source:{centre:W(centre),axis:W(normal),x:W(x_axis),radius:W(radius),parameters:W([a.parm_1,a.parm_2]),points:W([a.point_1,a.point_2]),vertices:vp}});
 }
}
assert.equal(proof.size,0);
console.log(JSON.stringify(trimRows.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));

