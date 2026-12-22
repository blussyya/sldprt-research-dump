const audit=[];
function tangentSide(F,N){
 const p=(n,k)=>N.get(n?.values[k]);
 const L=p(F,'loop'),S=p(p(L,'face'),'surface');
 const T=p(F,'curve'),Q=p(T,'basis_curve'),B=p(p(Q,'b_curve'),'nurbs');
 const A=p(S,'nurbs');
 if(T?.name!=='TRIMMED_CURVE'||Q?.name!=='SP_CURVE'||p(Q,'surface')!==S||B?.name!=='NURBS_CURVE')return null;
 return {id:F.index,face:p(L,'face').index,kind:S.name,owned:p(T,'owner')===F,trim:T.index,vertex:F.values.vertex,
         paramCount:Number.isFinite(T.values.parm_1)&&Number.isFinite(T.values.parm_2)?2:0,
         increasing:T.values.parm_1<T.values.parm_2,pcurve:B.index,pd:B.values.degree,pr:B.values.rational,pp:B.values.periodic,
         sd:A?.name==='NURBS_SURF'?[A.values.u_degree,A.values.v_degree]:null,
         sr:A?.name==='NURBS_SURF'?A.values.rational:null,sp:A?.name==='NURBS_SURF'?[A.values.u_periodic,A.values.v_periodic]:null};
}
