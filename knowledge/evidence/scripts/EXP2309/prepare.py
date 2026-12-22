from pathlib import Path
import sys

S=Path(sys.argv[1])
base=(S/'EXP2271/finish.inc').read_text()
end=base.index('\nconst out=[];')
body=""" const faces=g.nodes.filter(n=>n.name==='FACE'), groups=new Map(), found=[];
 const typed=(n,k,t)=>{const p=pointer(n,k);return p?N.get(p.value):null;};
 const expected=(n,k,t)=>{const o=typed(n,k,t);return o?.name===t?o:null;};
 const anySurface=n=>typeof n?.name==='string'&&(n.name.endsWith('_SURF')||['PLANE','CYLINDER','CONE','SPHERE','TORUS','BLEND_BOUND','BLENDED_EDGE','B_SURFACE'].includes(n.name));
 for(const f of faces){
  emit('FACE records');
  const p=pointer(f,'surface');
  if(!p){emit('surface pointer not checked');continue;}
  const s=N.get(p.value);
  if(!p.value){emit('surface pointer literal null');continue;}
  if(!anySurface(s)){emit('surface target missing or unrecognized');continue;}
  emit('checked FACE.surface link');
  const t=groups.get(s.index)??[];t.push(f.index);groups.set(s.index,t);
 }
 function test(s,head,roster,nm,pm){
  if(head?.name!=='FACE'||!roster.includes(head.index))return {class:'head not a linked FACE'};
  const ordered=[],seen=new Set(),steps=[];let f=head;
  for(;;){
   if(f?.name!=='FACE'||!roster.includes(f.index)||pointer(f,'surface')?.value!==s.index)return {class:'nonmatching chain target'};
   if(seen.has(f.index)){
     if(f===head)break;
     return {class:'foreign cycle'};
   }
   const prev=pointer(f,pm), next=pointer(f,nm);
   if(!prev||!next)return {class:'unchecked chain slot'};
   ordered.push(f.index);seen.add(f.index);
   steps.push([f.index,prev.value,next.value,prev.start,prev.end,next.start,next.end]);
   if(next.value===0)break;
   f=N.get(next.value);
  }
  const circular=steps.at(-1)[2]===head.index;
  if(ordered.length!==roster.length)return {class:'incomplete face membership'};
  if(!steps.every(([f,p],j)=>p===(j?ordered[j-1]:circular?ordered.at(-1):0)))return {class:'previous pointer disagreement'};
  return {class:circular?'head-returning ring':'null-terminated chain',ordered,steps};
 }
 for(const [id,roster] of groups){
  emit(roster.length===1?'single-use typed surface':'multi-use typed surface');
  if(roster.length<2)continue;
  const s=N.get(id),p=pointer(s,'owner'),head=N.get(p?.value);
  const fate=test(s,head,roster,'next_on_surface','previous_on_surface');
  emit(fate.class);
  const wrong=test(s,head,roster,'next','previous');
  emit('alternate shell chain: '+wrong.class);
  const scoped=roster.map(i=>{
    const f=N.get(i),sh=expected(f,'shell','SHELL'),rg=expected(sh,'region','REGION');
    const b=expected(rg,'body','BODY');
    return [i,sh?.index??null,rg?.index??null,b?.index??null];
  });
  const sameBody=scoped.every(a=>a[3]!==null&&a[3]===scoped[0][3]);
  if(sameBody)emit('all sharing faces same exact BODY');
  found.push({id,type:s.name,owner:p?[p.value,p.start,p.end]:null,faces:roster.sort((a,b)=>a-b),fate,wrong:wrong.class,sameBody,scoped});
 }
 return {counts,found};
}
"""
print(body+base[end:],end='')
