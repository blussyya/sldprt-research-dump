const H=[];
const add=(a,k)=>a[k]=(a[k]??0)+1;
for(const [group,root]of [['original',ORI],['net',NET]])for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,n)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;proof.delete(h);
 const M=graph(raw,q),G=M.sourceParsed,N=new Map(G.nodes.map(n=>[n.index,n])),hidden=new Set(G.hidden??[]);
 for(const n of G.nodes){
  if(n.name!=='EDGE'||hidden.has(n.values.owner))continue;
  const p=N.get(n.values.fin),o=N.get(p?.values.other);
  for(const f of [p,o]){
    let c=N.get(f?.values.curve),tw=0,d=N.get(n.values.curve),wd=0;
    while(c?.name==='TRIMMED_CURVE'&&tw++<3)c=N.get(c.values.basis_curve);
    while(d?.name==='TRIMMED_CURVE'&&wd++<3)d=N.get(d.values.basis_curve);
    if(c?.name!=='SP_CURVE')continue;
    const s=N.get(c.values.surface),b=N.get(N.get(c.values.b_curve)?.values.nurbs)?.values;
    if(d?.name!=='CIRCLE'||s?.name!=='PLANE')continue;
    const cc=N.get(f.values.curve),cv=d.values,zz=s.values,other=N.get(f.values.other),loop=N.get(f.values.loop),face=N.get(loop?.values.face),body=N.get(n.values.owner);
    const peer=N.get(N.get(other?.values.loop)?.values.face);
    const members=new Set(); let cur=loop?.values.fin;
    for(;cur&&!members.has(cur);cur=N.get(cur)?.values.forward)members.add(cur);
    const topo=p?.name==='FIN'&&o?.name==='FIN'&&p.values.sense==='+'&&o.values.sense==='-'&&p.values.edge===n.index&&o.values.edge===n.index&&o.values.other===p.index&&
       members.has(f.index)&&cur===loop.values.fin&&N.get(f.values.forward)?.values.backward===f.index&&N.get(f.values.backward)?.values.forward===f.index&&
       body?.name==='BODY'&&[face,peer].every(F=>F?.name==='FACE'&&[F.values.shell,F.values.front_shell].some(i=>N.get(i)?.values.body===body.index));
    const vp=[o.values.vertex,p.values.vertex].map(i=>N.get(N.get(i)?.values.point)?.values.pvec??null);
    const nv=b;
    H.push({h,group,code:q.code,config:q.sel.selected,edge:n.values.node_id,fin:f.index,topo,sameSurface:face?.values.surface===s.index,
      joinOriginal:c.values.original===n.values.curve, originalType:N.get(c.values.original)?.name??null,
      tSense:cc.values.sense,spSense:c.values.sense,finSense:f.values.sense,primarySense:cv.sense,wd,
      wp:[cc.values.point_1,cc.values.point_2], domain:[cc.values.parm_1,cc.values.parm_2],
      primaryParams:wd===1?[N.get(n.values.curve).values.parm_1,N.get(n.values.curve).values.parm_2]:null,
      vertex:vp,
      surf:[zz.pvec,zz.normal,zz.x_axis],circ:[cv.centre,cv.normal,cv.x_axis,cv.radius],
      degree:nv?.degree,dim:nv?.vertex_dim,rational:nv?.rational,
      knots:N.get(nv.knots)?.values.knots,mult:N.get(nv.knot_mult)?.values.mult,ctrl:N.get(nv.bspline_vertices)?.values.vertices});
  }
 }
}
assert.equal(proof.size,0);console.log(JSON.stringify(H));
