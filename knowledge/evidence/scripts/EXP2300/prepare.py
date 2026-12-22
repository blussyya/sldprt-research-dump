from pathlib import Path
import sys

S=Path(sys.argv[1])
src=(S/'EXP2271/finish.inc').read_text()
sub={
"const all=g.nodes.filter(n=>n.name==='B_SURFACE');":"const all=g.nodes.filter(n=>n.name==='B_CURVE');\n emit('NURBS_CURVE present',g.nodes.filter(n=>n.name==='NURBS_CURVE').length);",
"emit('B_SURFACE present');":"emit('B_CURVE present');",
"n?.name!=='NURBS_SURF'":"n?.name!=='NURBS_CURVE'",
"const directFace=f?.name==='FACE'&&pointer(f,'surface')?.value===b.index?f.index:null;":"const op=pointer(b,'owner'); const directOwner=f?.name??(op?.value===0?'literal null':op?'unresolved':'no checked slot'); emit('owner type '+directOwner);",
"for(const a of ['u','v'])":"for(const a of ['curve'])",
"a+'_degree'":"'degree'","'n_'+a+'_vertices'":"'n_vertices'","'n_'+a+'_knots'":"'n_knots'",
"a+'_periodic'":"'periodic'","a+'_knot_mult'":"'knot_mult'","a+'_knots'":"'knots'",
'state,knots:[K.t.index':'state,ownerSlot:op?[op.value,op.start,op.end]:null, inbound:(refs.get(b.index)??[]).map(([i,k])=>{const x=N.get(i),p=pointer(x,k);assert(p&&p.value===b.index);return [i,x.name,k,p.start,p.end];}),knots:[K.t.index',
"nurbs:n.index,directFace,axis":"nurbs:n.index,directOwner,axis"}
for a,b in sub.items():
 assert a in src,a
 src=src.replace(a,b)
print(src,end='')
