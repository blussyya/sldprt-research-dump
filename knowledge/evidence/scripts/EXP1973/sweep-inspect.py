from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
a="const companions=data[2],a0=data[0],a1=data[1];"
assert s.count(a)==1
s=s.replace(a,"""const carriers=support.map(s=>{
   const v=s.values;
   const known={
     PLANE:['pvec','normal','x_axis'], CYLINDER:['pvec','axis','x_axis','radius'],
     CONE:['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'], TORUS:['pvec','axis','x_axis','major_radius','minor_radius'],
     SWEPT_SURF:['sweep'], SPUN_SURF:['pvec','axis'], SPHERE:['pvec','axis','x_axis','radius']
   };
   const scalar=Object.fromEntries((known[s.name]??[]).flatMap(k=>{
     const a=span(s,k);
     if(!a)return [];
     if(!Array.isArray(a.value)){
        node(s);assert(a.end-a.start===8&&Object.is(a.value,b.readDoubleBE(a.start)));
        return [[k,[a.start,a.end,b.subarray(a.start,a.end).toString('hex')]]];
     }
     return [[k,rawF64(s,k,a.kind)]];
   }));
   const child=s.name==='SWEPT_SURF'?ref(s,'section'):null;
   let profile=null;
   if(child?.name==='B_CURVE'){
      const n=ref(child,'nurbs');
      assert(n?.type===136);
      const verts=ref(n,'bspline_vertices'),ks=ref(n,'knots'),ms=ref(n,'knot_mult');
      assert(verts?.type===45&&ks?.type===128&&ms?.type===127);
      profile={nurbs:n.index, n:numeric(n,'n_vertices','d'), degree:numeric(n,'degree','n'),
        dim:numeric(n,'vertex_dim','n'), rational:numeric(n,'rational','l'),
        periodic:numeric(n,'periodic','l'), closed:numeric(n,'closed','l'),
        controls:rawF64(verts,'vertices','f'), knots:rawF64(ks,'knots','f'), mults:numeric(ms,'mult','n')};
   }
   return {id:s.index,type:s.name,scalar,child:child?[child.index,child.name]:null,profile};
 });
 """+a)
s=s.replace("kind,count,chart,data,controls});", "kind,count,chart,data,controls,carriers});")
print(s,end='')
