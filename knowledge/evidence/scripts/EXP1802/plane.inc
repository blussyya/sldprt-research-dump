function rawReal(n,k,kind){
 const s=span(n,k);assert(s?.kind===kind&&s.end-s.start>0&&(s.end-s.start)%8===0&&n.start<=s.start&&s.end<=n.end);
 return [s.start,s.end,xt.subarray(s.start,s.end).toString('hex')];
}
function rawNum(n,k,kind){
 const s=span(n,k);assert(s?.kind===kind);
 const w=kind==='d'?4:kind==='n'?2:1, v=Array.isArray(s.value)?s.value:[s.value];
 assert(v.length*w===s.end-s.start);
 for(let j=0;j<v.length;j++){
   const a=s.start+w*j, x=w===4?xt.readInt32BE(a):w===2?xt.readInt16BE(a):xt[a];
   assert(kind==='l'?(x===0||x===1)&&Boolean(x)===v[j]:x===v[j]);
 }
 return s.value;
}
function planarTrim(t,sp,host,F,Q){
 assert(host.name==='PLANE'&&F&&Q);
 const b=to(sp,'b_curve'),n=to(b,'nurbs');
 assert(b?.type===134&&n?.type===136);
 const c=to(n,'bspline_vertices'),K=to(n,'knots'),M=to(n,'knot_mult');
 assert(c?.type===45&&K?.type===128&&M?.type===127);
 const v={surface:host.index,nurbs:n.index,
    flags:['periodic','rational'].map(k=>rawNum(n,k,'l')),
    n:[rawNum(n,'degree','n'),rawNum(n,'vertex_dim','n'),rawNum(n,'n_vertices','d'),rawNum(n,'n_knots','d')],
    C:rawReal(c,'vertices','f'),K:rawReal(K,'knots','f'),M:rawNum(M,'mult','n'),
    plane:['pvec','normal','x_axis'].map(k=>rawReal(host,k,'v')),p:['parm_1','parm_2'].map(k=>rawReal(t,k,'f')),
    xyz:['point_1','point_2'].map(k=>rawReal(t,k,'v')),fin:[rawReal(Q,'pvec','v'),rawReal(F,'pvec','v')]};
 return v;
}

