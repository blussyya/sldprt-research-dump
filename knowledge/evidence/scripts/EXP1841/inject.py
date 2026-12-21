from pathlib import Path
import sys
src,prec,fields=map(Path,sys.argv[1:])
s=src.read_text()
f=fields.read_text().split('function planarTrim')[0]
k=' for(const e of g.nodes)if(e.type===16'
j='comparisons,open]);'
assert s.count(k)==s.count(j)==1
s=s.replace(k,f+"""
 function cylinder(t,sp,h,e,a,b,F,Q){
   assert(h.name==='CYLINDER'&&ptr(sp,'surface')===h.index);
   function tolerance(n){
     const s=span(n,'tolerance');
     const d=g.edits.find(x=>x.type===n.type)?.fields.find(x=>x.name==='tolerance');
     if(s)assert(d?.kind==='f'&&d.count===1&&d.transmit!==false);else assert(!d||d.transmit===false);
     return toleranceRecord(xt,n,s,{});
   }
   const c=to(sp,'b_curve'),n=to(c,'nurbs');
   const ctrl=to(n,'bspline_vertices'),k=to(n,'knots'),m=to(n,'knot_mult');
   let uv=null;
   if(c?.type===134&&n?.type===136&&ctrl?.type===45&&k?.type===128&&m?.type===127){
      uv={flags:['periodic','rational'].map(z=>rawNum(n,z,'l')),
          mult:rawNum(m,'mult','n'),shape:['degree','vertex_dim','n_vertices','n_knots'].map((z,i)=>rawNum(n,z,i<2?'n':'d')),
          controls:rawReal(ctrl,'vertices','f'),knots:rawReal(k,'knots','f'),params:['parm_1','parm_2'].map(z=>rawReal(t,z,'f'))};
   }
   const xyz=['point_1','point_2'].map(z=>rawReal(t,z,'v'));
   const fin=[Q,F].map(q=>q&&rawReal(q,'pvec','v'));
   const tol=[b,a].map(q=>{const v=to(q,'vertex');return v?.type===18&&ptr(v,'owner')===ptr(e,'owner')?tolerance(v):null;});
   return {host:['pvec','axis','x_axis','radius'].map((k,i)=>rawReal(h,k,i===3?'f':'v')),
           xyz,fin,edge:tolerance(e),vertices:tol,uv};
 }
"""+k)
s=s.replace(j,"comparisons,open,host.name==='CYLINDER'?cylinder(t,sp,host,e,f,q,F,Q):null]);")
print(prec.read_text()+s)
