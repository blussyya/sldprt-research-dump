from pathlib import Path
import sys
raw=Path(sys.argv[1]).read_text()
p=raw[raw.index('  const select='):raw.index('  const F=N.get')]
q=raw[raw.index("  const axes=['u'"):raw.index('  out.push')]
q=q.replace("   assert(t.axes[i].periodic===periodic&&t.axes[i].closed===closed&&t.axes[i].degree===d&&t.axes[i].n===n);\n","")
print("""function inspect(b,x,t,proof){
 if(!proof.h.startsWith('db8a97e2')||proof.frame!==0)return null;
 const N=new Map(x.nodes.map(n=>[n.index,n])), spans=new Map(x.spans.map(z=>[z.node+':'+z.label,z]));
 const rows=[];
"""+p+"""
 for(const i of [171,182,240,277]){
  const I=N.get(i);if(!I)continue;assert(I.name==='INTERSECTION');
  const C=ref(I,'chart'),R=ref(I,'intersection_data'),B=refs(I,'surface');
  assert(C.name==='CHART'&&R.name==='INTERSECTION_DATA'&&B.length===2);
  for(const [target,field] of [[C,'chart'],[R,'intersection_data']]){
    const incoming=x.nodes.flatMap(n=>n.pointers.filter(y=>y.target===target.index).map(y=>[n.index,y.field]));
    assert.deepEqual(incoming,[[I.index,field]]);
  }
  const bs=B.find(s=>s.name==='B_SURFACE'), ns=ref(bs,'nurbs'), D=ref(bs,'data'),V=ref(ns,'bspline_vertices');
  assert(ns.name==='NURBS_SURF'&&D.name==='SURFACE_DATA'&&V.name==='BSPLINE_VERTICES');
  const own=ref(bs,'owner');
  assert(own.name==='FACE'&&ref(own,'surface')===bs);
  const code=word(R,'uv_type','u'),count=word(C,'chart_count','d');
  assert(code===4&&C.length===count&&R.length===count*4);
"""+q+"""
  const limits=['start','end'].map(k=>{const a=ref(I,k);assert(a.name==='LIMIT'); return [a.index,a.values.type,vals(a,'hvec',spans.get(a.index+':LIMIT.hvec')?.kind)];});
  const cn=B.find(s=>s.name==='CONE'), face=ref(cn,'owner');
  const coneFacePeers=x.nodes.filter(w=>w.name==='FACE'&&w.values.surface===cn.index).map(w=>w.index);
  const cone=Object.fromEntries(['axis','pvec','radius','cos_half_angle','sin_half_angle'].map(s=>[s,vals(cn,s,spans.get(cn.index+':CONE.'+s).kind)]));
  const e=ref(I,'owner'), f=ref(e,'fin'), fr=ref(f,'other');
  assert(e.name==='EDGE'&&ref(e,'curve')===I&&f.name==='FIN'&&fr.name==='FIN'
      &&ref(fr,'other')===f&&ref(f,'edge')===e&&ref(fr,'edge')===e);
  const points=[f,fr].map(z=>{
     const L=ref(z,'loop'), F=ref(L,'face'), A=ref(F,'surface'), V0=ref(z,'vertex'), P0=ref(V0,'point');
     assert(L.name==='LOOP'&&F.name==='FACE'&&V0.name==='VERTEX'&&P0.name==='POINT'
          &&ref(V0,'owner')===ref(e,'owner')&&ref(P0,'owner')===V0);
     return {fin:z.index,face:F.index,surface:[A.index,A.name],point:P0.index,at:vals(P0,'pvec',spans.get(P0.index+':POINT.pvec').kind)};
  });
  const alt=N.get(points.find(z=>z.surface[1]==='CONE').surface[0]);
  assert(alt!==cn&&points.some(z=>z.surface[0]===bs.index));
  assert(PointOwner());
  function PointOwner(){
     return points.every(z=>{
        const f=N.get(z.face),sh=ref(f,'shell'),rg=ref(sh,'region');return sh.name==='SHELL'&&rg.name==='REGION'&&ref(rg,'body')===ref(e,'owner');
     });
  }
  const actualCone=Object.fromEntries(['axis','pvec','radius','cos_half_angle','sin_half_angle'].map(s=>[s,vals(alt,s,spans.get(alt.index+':CONE.'+s).kind)]));
  rows.push({curve:i,edge:e.index,cone,actualCone,coneOwner:[face.name,face.index],coneFacePeers,points,support:B.map(s=>[s.index,s.name]),xyz:vals(C,'hvec',spans.get(C.index+':CHART.hvec')?.kind),data:vals(R,'values','f'),
    chart:C.index,id:R.index,count,face:own.index,surface:bs.index,nurbs:ns.index,dim,rat,axes,controls:vals(V,'vertices','f'),limits});
 }
 return rows.length?{rows}:null;
}""")
