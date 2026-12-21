function profileOnly(b,g){
 const by=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const ids=g.spans.filter(s=>s.label==='node_index'),I=new Map(g.nodes.map((n,i)=>[n.index,ids[i]]));
 assert(ids.length===g.nodes.length&&!g.header.littleEndian);
 const counts={},bump=(x)=>counts[x]=(counts[x]??0)+1;
 function ptr(a){
  if(a<0||a+2>b.length)return null;
  const lo=b.readInt16BE(a);
  if(lo>0)return [lo-1,2];
  if(!lo||a+4>b.length)return null;
  const hi=b.readInt16BE(a+2);
  return hi>0?[hi*32767-lo-1,4]:null;
 }
 function typed(n,shift=0){
  const a=I.get(n.index),q=n.start+shift,p=ptr(a.start+shift);
  return q>=0&&q+2<=b.length&&b.readInt16BE(q)===n.type&&p?.[0]===n.index&&p[1]===a.end-a.start;
 }
 function field(n,k){
  if(!n)return null;
  const a=S.get(n.index+':'+n.name+'.'+k);
  if(!a){assert(!Object.hasOwn(n.values,k));return null;}
  const p=ptr(a.start);
  assert(typed(n)&&a.kind==='p'&&a.start>=n.start&&a.end<=n.end&&p?.[0]===n.values[k]&&a.value===p[0]&&p[1]===a.end-a.start);
  return [a.start,a.end,p[0]];
 }
 const users=new Map();
 for(const n of g.nodes)if(n.type===141){
  const key=n.values.shared_geometry;
  if(!users.has(key))users.set(key,[]);
  users.get(key).push(n.index);
 }
 const rows=[];
 for(const n of g.nodes)if(n.type===68){
  assert(n.name==='SPUN_SURF');
  bump('allSpun');
  const slot=field(n,'profile'),profile=by.get(slot?.[2]);
  if(!profile){bump(slot?.[2]===0?'nullProfile':'missingProfile');continue;}
  assert(typed(profile));
  const anchor=field(profile,'geometric_owner'),node=by.get(anchor?.[2]);
  const seen=new Map();let a=node;
  while(a?.type===141&&!seen.has(a.index)){
   const o=field(a,'owner'),s=field(a,'shared_geometry'),v=field(a,'next'),p=field(a,'previous');
   if(s?.[2]!==profile.index||!o?.[2]||!v?.[2]||!p?.[2])break;
   if(field(by.get(v[2]),'previous')?.[2]!==a.index||field(by.get(p[2]),'next')?.[2]!==a.index)break;
   seen.set(a.index,o[2]);a=by.get(v[2]);
  }
  const owners=[...seen].filter(x=>x[1]===n.index);
  if(!node||a?.index!==node.index||owners.length!==1||
    (users.get(profile.index)??[]).length!==seen.size){bump('unverifiedRing');continue;}
  for(const d of [-4,-2,2,4]){
   bump('shiftTrials');
   const p=ptr(slot[0]+d);
   if(p?.[0]===profile.index&&p[1]===slot[1]-slot[0]){
    bump('isolatedShiftMatch');if(typed(n,d))bump('compoundShiftMatch');
   }
  }
  rows.push([n.index,slot[0],slot[1],profile.index,profile.name,anchor[0],owners[0][0],seen.size]);
  bump('checked');bump('target '+profile.name);bump('width '+(slot[1]-slot[0]));
 }
 return {spans:0,take:0,verifiedBytes:0,verifiedSpans:0,geometryOverlayBytes:0,counts,associations:rows};
}
