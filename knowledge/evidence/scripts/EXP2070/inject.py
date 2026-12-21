from pathlib import Path
import sys
raw=Path(sys.argv[1]).read_text()
p=raw[raw.index('  const select='):raw.index('  const F=N.get')]
q=raw[raw.index("  const axes=['u'"):raw.index('  out.push')]
q=q.replace("   assert(t.axes[i].periodic===periodic&&t.axes[i].closed===closed&&t.axes[i].degree===d&&t.axes[i].n===n);\n","")
print("""function inspect(b,x,t,proof){
 const N=new Map(x.nodes.map(n=>[n.index,n])), spans=new Map(x.spans.map(z=>[z.node+':'+z.label,z]));
 const pool=x.nodes.filter(n=>n.name==='NURBS_SURF'&&(n.values.u_periodic||n.values.v_periodic));
 const rows=[],refused=[];
"""+p+"""
 for(const ns of pool){
  try{
  const [bs,...multiple]=x.nodes.filter(n=>n.name==='B_SURFACE'&&n.values.nurbs===ns.index);
  assert(bs&&!multiple.length&&ref(bs,'nurbs')===ns);
  const D=ref(bs,'data'),F=ref(bs,'owner'),V=ref(ns,'bspline_vertices');
  assert(D?.name==='SURFACE_DATA'&&F?.name==='FACE'&&V?.name==='BSPLINE_VERTICES'&&ref(F,'surface')===bs);
  const SH=ref(F,'shell'),RG=ref(SH,'region'),B0=ref(RG,'body');
  assert(SH.name==='SHELL'&&RG.name==='REGION'&&B0?.name==='BODY');
"""+q+"""
  rows.push({h:proof.h,code:proof.code,cfg:proof.config,kind:'LocalBodies',sourceHash:proof.expandedDigest,
             stream:proof.stream,frame:proof.frame,face:F.index,rawFace:F.index,rawBody:B0.index,rawOwner:F.index,
             surface:bs.index,nurbs:ns.index,dim,rat,axes,controls:vals(V,'vertices','f')});
  }catch(e){ if(e.name!=='AssertionError'&&e.name!=='TypeError')throw e;refused.push([ns.index,e.name]);}
 }
 return {nativePeriodic:pool.length,rows,refused};
}""")
