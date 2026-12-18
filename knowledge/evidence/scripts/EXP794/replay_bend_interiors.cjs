'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const file=path.resolve(__dirname,'../EXP790/replay_template_cylinders.cjs');
let body=fs.readFileSync(file,'utf8');
const change=(a,b)=>{if(body.split(a).length!==2) throw Error(a);body=body.replace(a,()=>b);};
change("new Map([['636b653d',[12000,.001905]],['f6facc43',[18000,.2032]],['86514282',[14000,.0019]]])", "new Map([['86514282',[14000,.0019]]])");
change('const groups=new Map(),values=new Map(),hits=[];', `const groups=new Map(),values=new Map(),hits=[],trims=[];
  const G=require(p.join(reader,'src/geom/eval.js'));
  const f64=(f,k)=>Array.from(N.get(f).values[k]);
  const knot=(i,j)=>{const m=f64(i,'mult'),k=f64(j,'knots');return m.flatMap((n,x)=>Array(n).fill(k[x]));};
  const curve=n=>{
   if(n?.type!==133)return null;
   const sp=N.get(n.values.basis_curve);
   if(sp?.type!==137)return null;
   const B=N.get(N.get(sp.values.b_curve).values.nurbs).values;
   const q=f64(B.bspline_vertices,'vertices'), dim=B.vertex_dim;
   if(B.rational||dim!==2)throw Error('unsupported sample pcurve');
   const c={type:'bspline',degree:B.degree,knots:knot(B.knot_mult,B.knots),ctrl:Array.from({length:B.n_vertices},(_,j)=>[q[2*j],q[2*j+1],0])};
   const S=N.get(sp.values.surface),v=S.values;
   let surf;
   if(S.type===51)surf={type:'cylinder',p:v.pvec,a:G.unit(v.axis),x:G.unit(v.x_axis),r:v.radius};
   else if(S.type===124){
    const d=N.get(v.nurbs).values, ctrl=[], weights=[], flat=f64(d.bspline_vertices,'vertices');
    for(let i=0;i<d.n_u_vertices;i++){
     ctrl.push([]);weights.push([]);
     for(let j=0;j<d.n_v_vertices;j++){
      const k=(i*d.n_v_vertices+j)*d.vertex_dim,w=d.rational?flat[k+d.vertex_dim-1]:1;
      ctrl[i].push(flat.slice(k,k+3).map(x=>x/w));weights[i].push(w);
     }
    }
    surf={type:'bspline',du:d.u_degree,dv:d.v_degree,ctrl,weights:d.rational?weights:null,
      ku:knot(d.u_knot_mult,d.u_knots),kv:knot(d.v_knot_mult,d.v_knots),uPeriodic:!!d.u_periodic,vPeriodic:!!d.v_periodic,
      uClosed:!!d.u_closed,vClosed:!!d.v_closed};
   }else throw Error('unhandled trim surface '+S.type);
   const samples=Array.from({length:17},(_,i)=>{
    const tr=n.values.parm_1+(n.values.parm_2-n.values.parm_1)*i/16;
    const [u,v]=G.curvePoint(c,tr);
    return G.surfaceEval(surf,u,v).p;
   });
   return [S.type,samples];
  };`);
change('if(!owner)continue;', `if(!owner)continue;
  if(Math.abs(S.values.radius-.0019)<=1e-9||Math.abs(S.values.radius-.0029)<=1e-9){
   const loops=[];
   let l=v.values.loop;
   while(l){
    const L=N.get(l),start=L.values.fin,fins=[];
    let f=start;
    do{
     const F=N.get(f),V=N.get(F.values.vertex),E=N.get(F.values.edge),C=N.get(E?.values?.curve);
     const mainC=N.get(F.values.curve),otherC=N.get(N.get(F.values.other)?.values?.curve);
     const geo=(v,level=0)=>{
      if(!v||level>5)return null;
      const Q=v.values;
      const pointers=v.type===133?[Q.basis_curve]:v.type===137?[Q.b_curve,Q.original]:[124,134].includes(v.type)?[Q.nurbs,Q.data]:
       v.type===38?[Q.chart,Q.start,Q.end]:[126,136].includes(v.type)?[Q.bspline_vertices,
        Q.u_knot_mult??Q.knot_mult,Q.u_knots??Q.knots,Q.v_knot_mult,Q.v_knots]:[];
      return [v.index,v.type,Q,pointers.filter(Boolean).map(x=>geo(N.get(x),level+1))];
     };
     const a=N.get(F.values.other),n=N.get(N.get(a?.values?.loop)?.values?.face),ns=N.get(n?.values?.surface);
     const xyz=N.get(V.values.point).values.pvec;
     if(!xyz)throw Error('missing vertex');
     fins.push([f,V.index,xyz,C?.type??0,ns?.type??0,ns?.values?.pvec,ns?.values?.axis??ns?.values?.normal,n?.index,F.values.sense,[geo(C),geo(mainC),geo(otherC),geo(ns)], [curve(mainC),curve(otherC)]]);
     f=F.values.forward;if(fins.length>1000)throw Error('bad loop');
    }while(f!==start);
    loops.push(fins);l=L.values.next;if(loops.length>1000)throw Error('bad loops');
   }
   trims.push([v.index,S.values.pvec,S.values.axis,S.values.radius,loops]);
  }`);
change('return {hits,radii:', 'return {trims,hits,radii:');
vm.compileFunction(body,['require'],{filename:file})(require('node:module').createRequire(file));
