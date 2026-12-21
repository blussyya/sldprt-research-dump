function sweepOnly(b,g,r){
 const nodes=new Map(g.nodes.map(n=>[n.index,n])),sp=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const indexes=g.spans.filter(s=>s.label==='node_index'),ix=new Map(g.nodes.map((n,i)=>[n.index,indexes[i]]));
 function raw(a){const x=b.readInt16BE(a);return x>0?[x-1,2]:x<0?[b.readInt16BE(a+2)*32767-x-1,4]:null;}
 function bind(n){const a=ix.get(n.index),p=raw(a.start);assert(p[0]===n.index&&p[1]===a.end-a.start&&b.readInt16BE(n.start)===n.type);}
 function get(n,k){const a=sp.get(n.index+':'+n.name+'.'+k);if(!a)return null;bind(n);const p=raw(a.start);assert(a.kind==='p'&&p[0]===a.value&&p[1]===a.end-a.start);return a;}
 const out=[];
 for(const n of g.nodes.filter(n=>n.type===134)){
  const p=get(n,'geometric_owner');if(!p?.value)continue;
  const h=nodes.get(p.value);
  if(h?.type!==141)continue;
  const o=get(h,'owner'),sw=nodes.get(o?.value);
  if(sw?.type!==67)continue;
  const section=get(sw,'section'), shared=get(h,'shared_geometry'),prev=get(h,'previous'),next=get(h,'next');
  assert(section&&shared.value===n.index);
  assert(g.nodes.filter(x=>x.type===141&&x.values.shared_geometry===n.index).length===1);
  const todo=[[section.value,[]]],seen=new Set(),paths=[],refusals=[];
  while(todo.length){
   const [id,steps]=todo.pop(),t=nodes.get(id);
   if(!t){refusals.push([...steps,id?'unresolved':'null']);continue;}
   bind(t);
   if(steps.some(x=>x[0]===id)){refusals.push([...steps,'cycle']);continue;}
   if(id===n.index){paths.push(steps);continue;}
   if(t.type===134){refusals.push([...steps,'differentB_CURVE']);continue;}
   const fields={133:['basis_curve'],137:['b_curve','original']}[t.type]??[];
   if(!fields.length){refusals.push([...steps,t.name]);continue;}
   for(const k of fields){const q=get(t,k);todo.push([q?.value??0,[...steps,[id,t.name,k,q?.start??null]]]);}
  }
  const t=nodes.get(section.value);
  out.push({curve:n.index,head:h.index,swept:sw.index,section:[section.start,section.end,section.value,t?.name??null],
            headAt:p.start,ranges:[['B_CURVE.geometric_owner',p],['SWEPT_SURF.section',section],
             ['GEOMETRIC_OWNER.owner',o],['GEOMETRIC_OWNER.shared_geometry',shared],
             ['GEOMETRIC_OWNER.previous',prev],['GEOMETRIC_OWNER.next',next]].map(([k,z])=>{
               const [value,width]=raw(z.start);
               assert(value===z.value&&width===z.end-z.start&&b.readInt16BE(z.start)>0);
               return [k,z.start,z.end,value,width,[-4,-2,2,4].filter(d=>{const q=raw(z.start+d);return q?.[0]===value&&q[1]===width;})];
             }),auxSelfRing:prev.value===h.index&&next.value===h.index,paths,refusals});
 }
 return {spans:0,take:0,verifiedBytes:0,verifiedSpans:0,geometryOverlayBytes:0,sweptHeads:out};
}
