function names(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),atoms=new Map(),facts=new Map(),ar=[];
 for(const n of nodes){
  if(n.name!=='ATTRIBUTE')continue;
  const def=N.get(n.values.definition),id=N.get(def?.values.identifier),o=N.get(n.values.owner);
  if(def?.name!=='ATTRIB_DEF'||id?.name!=='ATT_DEF_ID'||!o)continue;
  if(id.values.string==='ATOM_ID_2001'&&o.name==='BODY'){
   const w=n.values.fields.flatMap(p=>{
    const v=N.get(p);return v?.name==='INT_VALUES'&&Array.isArray(v.values.values)?v.values.values:[];
   });
   if(w.length!==1||!Number.isInteger(w[0])||w[0]<=0)continue;
   const set=atoms.get(o.index)??new Set();
   set.add(w[0]);atoms.set(o.index,set);
   const links=facts.get(o.index)??[];
   const value=n.values.fields.filter(p=>N.get(p)?.name==='INT_VALUES');
   if(value.length===1)links.push([n.index,def.index,id.index,value[0]]);
   facts.set(o.index,links);
  }
  if(id.values.string==='FACE_ID_2001'&&o.name==='FACE'){
   const d=N.get(n.values.fields?.[2]),w=d?.values.values;
   if(d?.name!=='INT_VALUES'||!Array.isArray(w)||w.length<5||w[3]!==0)continue;
   ar.push([o,w]);
  }
 }
 const M=new Map(),cache=new Map();M.atoms=atoms;M.atomFacts=facts;
 for(const [o,w] of ar){
   if(!cache.has(o.index))cache.set(o.index,whichBody(o,N));
   const B=cache.get(o.index),t=atoms.get(B),a=t?.size===1?t.values().next().value:null;
   const key=w[1]+':'+(w[2]>>>0),r=M.get(key)??[];
   r.push([o.index,B,a,w[0],w.slice(4)]);
   M.set(key,r);
 }
 return M;
}
