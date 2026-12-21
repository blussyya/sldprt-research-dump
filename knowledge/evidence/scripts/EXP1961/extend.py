"""Add physical slot declarations and distinct reciprocal basis-use checks."""
from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
a=" const accepted=[],withheld=[];"
b=""" const checked=[],accepted=[],withheld=[];
 const definitions=g.edits.find(e=>e.type===133)?.fields??[];
 const exactDefinition=f=>definitions.filter(d=>d.name===f&&d.kind==='p'&&d.count===1).length===1;
 const usesCache=new Map();
 function use(n){
   if(usesCache.has(n.index))return usesCache.get(n.index);
   const basis=to(n,'basis_curve');
   if(!basis||!curveTypes.has(basis.type)||!typed(basis))return [null,'missingBasis',null,0];
   const root=to(basis,'geometric_owner');
   if(root?.type!==141||!typed(root))return [basis.type,'noTypedBasisRing',null,0];
   const nodes=new Set(),ownerHits=[];
   let q=root;
   while(q?.type===141&&typed(q)&&!nodes.has(q.index)){
     if(ptr(q,'shared_geometry')!==basis.index)return [basis.type,'wrongSharedGeometry',null,nodes.size];
     const next=to(q,'next'),prev=to(q,'previous');
     if(next?.type!==141||prev?.type!==141||ptr(next,'previous')!==q.index||ptr(prev,'next')!==q.index)
       return [basis.type,'nonReciprocal',null,nodes.size];
     if(ptr(q,'owner')===n.index)ownerHits.push(q.index);
     nodes.add(q.index);
     q=next;
   }
   const result=[basis.type,
     q?.index===root.index?(ownerHits.length===1?'uniqueBasisUse':ownerHits.length?'multipleUses':'trimNotInBasisRing'):'noRootClosure',
     ownerHits.length===1?ownerHits[0]:null,nodes.size];
   usesCache.set(n.index,result);return result;
 }
"""
assert s.count(a)==1
s=s.replace(a,b)
needle="   assert(!shifts.some(q=>q[1]));"
assert s.count(needle)==1
s=s.replace(needle,needle+"""
   assert(n.type===133&&exactDefinition(f));
   const id=I.get(n.index),ordered=definitions.filter(d=>d.name===f||['node_id','attributes_groups','owner','next','previous','geometric_owner','sense'].includes(d.name));
   const at=ordered.findIndex(d=>d.name===f),prev=S.get(n.index+':TRIMMED_CURVE.'+ordered[at-1]?.name),next=S.get(n.index+':TRIMMED_CURVE.'+ordered[at+1]?.name);
   assert(id.end<=a&&prev?.end===a&&next?.start===z);
   const rel=use(n),goRef=incoming.filter(x=>x[1]==='GEOMETRIC_OWNER'&&x[2]==='owner');
   const strong=rel[1]==='uniqueBasisUse'&&goRef.length===1&&goRef[0][0]===rel[2];
   checked.push([a,z,k,n.index,v,d?.[0]??(c?'BODY-list':null),d?.[1]??null,d?.[2]??c?.[0]??null,rel,strong,users.length,shifts]);
""")
s=s.replace("return {accepted,withheld,missing};","return {checked,accepted,withheld,missing};")
print(s,end='')
