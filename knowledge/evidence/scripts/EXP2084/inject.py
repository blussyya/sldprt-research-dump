from pathlib import Path
import sys
raw=Path(sys.argv[1]).read_text()
p=raw[raw.index('  const select='):raw.index('  const F=N.get')]
q=raw[raw.index("  const axes=['u'"):raw.index('  out.push')]
q=q.replace("   assert(t.axes[i].periodic===periodic&&t.axes[i].closed===closed&&t.axes[i].degree===d&&t.axes[i].n===n);\n","")
print("""function inspect(b,x,t,proof){
 if(!/^(?:a4ecc6f5|c292e7e2)/.test(proof.h))return null;
 const N=new Map(x.nodes.map(n=>[n.index,n])), spans=new Map(x.spans.map(z=>[z.node+':'+z.label,z]));
 const rows=[], errors=[],incoming=new Map();
 for(const n of x.nodes)for(const r of n.pointers){
  const v=incoming.get(r.target)??[];v.push([n.index,r.field]);incoming.set(r.target,v);
 }
"""+p+"""
 for(const I of x.nodes.filter(n=>n.name==='INTERSECTION')){
  if(I.values.surface?.length!==2||I.values.surface.map(i=>N.get(i)?.name).join('/')!=='PLANE/B_SURFACE')continue;
  try{
  const C=ref(I,'chart'),R=ref(I,'intersection_data'),B=refs(I,'surface');
  if(C?.name!=='CHART'||R?.name!=='INTERSECTION_DATA')continue;
  for(const [target,field] of [[C,'chart'],[R,'intersection_data']])assert.deepEqual(incoming.get(target.index),[[I.index,field]]);
  const bs=B[1], ns=ref(bs,'nurbs'), D=ref(bs,'data'),V=ref(ns,'bspline_vertices'), pl=B[0];
  assert(ns.name==='NURBS_SURF'&&D.name==='SURFACE_DATA'&&V.name==='BSPLINE_VERTICES');
  const own=ref(bs,'owner');
  assert(own.name==='FACE'&&ref(own,'surface')===bs);
  const code=word(R,'uv_type','u'),count=word(C,'chart_count','d');
  assert(code===4&&C.length===count&&R.length===count*4);
"""+q+"""
  const limits=['start','end'].map(k=>{const a=ref(I,k);assert(a.name==='LIMIT'); return [a.index,a.values.type,vals(a,'hvec',spans.get(a.index+':LIMIT.hvec')?.kind)];});
  rows.push({curve:I.index,support:B.map(s=>[s.index,s.name]),xyz:vals(C,'hvec',spans.get(C.index+':CHART.hvec')?.kind),data:vals(R,'values','f'),
    chart:C.index,id:R.index,count,face:own.index,surface:bs.index,nurbs:ns.index,dim,rat,axes,controls:vals(V,'vertices','f'),limits,
    plane:['pvec','normal'].map(k=>vals(pl,k,spans.get(pl.index+':PLANE.'+k)?.kind))});
  }catch(e){if(e.name!=='AssertionError'&&e.name!=='TypeError')throw e; errors.push([I.index,e.name]);}
 }
 return rows.length||errors.length?{rows,errors}:null;
}""")
