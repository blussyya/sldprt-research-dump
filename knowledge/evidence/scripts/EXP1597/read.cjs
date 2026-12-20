const cylinderProof=new Map(JSON.parse(fs.readFileSync(process.env.CYLS)).map(r=>[r.h,r]));
function finiteSphere(f,M,N,F,E,V,cylinder){
 const bad=(status,where)=>({status,face:f.id,where});
 const a=F.get(f.id),s=N.get(a?.values.surface);
 if(a?.name!=='FACE'||s?.name!=='SPHERE'||s.values.node_id!==f.surface.node)return bad('literal SPHERE binding refused');
 const direction=sense(a.values.sense)*sense(s.values.sense);
 if((direction===1)!==f.sameSense)return bad('SPHERE FACE orientation refused');
 const b=N.get(N.get(a.values.shell||a.values.front_shell)?.values.body);
 if(b?.name!=='BODY'||b.index!==f.body)return bad('raw BODY ownership refused');
 if(!f.loops.length)return bad('no trim loop');
 if(f.loops.length>2)return bad('more than two trim loops');
 const raw=s.values,X0=vec(raw.x_axis),A0=vec(raw.axis),C=vec(raw.centre),R=exact(raw.radius);
 if(zero(X0)||zero(A0)||dot(X0,A0)!==0n||R<=0n)return bad('invalid exact sphere frame');
 const rings=[],seen=new Set(),vertices=new Set();
 let ax;
 let i=a.values.loop;
 for(const [j,g]of f.loops.entries()){
   const l=N.get(i),n=N.get(l?.values.fin);
   if(g.coedges.length!==1)return bad('not a single native circular FIN',j);
   const v=g.coedges[0],e=E.get(v.edge),q=M.edges.get(v.edge),peer=N.get(n?.values.other),first=N.get(e?.values.fin);
   if(l?.name!=='LOOP'||l.values.face!==a.index||n?.name!=='FIN'||n.values.loop!==i||
      n.values.forward!==n.index||n.values.backward!==n.index||peer?.name!=='FIN'||peer.values.other!==n.index||
      e?.name!=='EDGE'||e.values.owner!==b.index||e.index!==n.values.edge||e.index!==peer.values.edge||
      first?.name!=='FIN'||first.values.sense!=='+'||
      (n.values.sense==='+'?first.index!==n.index:first.index!==peer.index)||
      sense(n.values.sense)!==-sense(peer.values.sense)||(n.values.sense==='+')!==v.sense)
      return bad('ring ownership or reciprocal FIN refused',j);
   if(seen.has(e.index))return bad('reused ring EDGE',j);
   seen.add(e.index);
   const otherLoop=N.get(peer.values.loop),other=N.get(otherLoop?.values.face),c=N.get(e.values.curve);
   if(otherLoop?.name!=='LOOP'||other?.name!=='FACE'||other.index===a.index||
      ![other.values.shell,other.values.front_shell].some(k=>N.get(k)?.values.body===b.index))
       return bad('opposed FIN face not a different face of BODY',j);
   if(c?.name!=='CIRCLE'||q?.curve.type!=='circle'||q.curve.node!==c.values.node_id||
      (sense(c.values.sense)===1)!==q.sameSense||q.tolerant||q.pcurves.length||n.values.curve||peer.values.curve)
       return bad('literal CIRCLE or auxiliary FIN refused',j);
   const r=exact(c.values.radius),D=vec(c.values.normal),X=vec(c.values.x_axis),O=vec(c.values.centre),u=subtract(O,C);
   if(r<=0n||zero(D)||zero(X)||dot(D,X)!==0n)return bad('invalid exact circle frame',j);
   if(!zero(cross(u,D)))return bad('circle centre is off its radial axis',j);
   if(dot(u,u)+r*r!==R*R)return bad('circle radius and level fail exact sphere identity',j);
   if(!ax)ax=D;
   if(!zero(cross(D,ax)))return bad('trim rings do not share a coaxial bound',j);
   if(n.values.vertex!==peer.values.vertex)return bad('not a full ring by raw endpoint roles',j);
   const vertex=n.values.vertex;
   if(vertex){
       if(vertices.has(vertex)||!q.v?.every(id=>V.get(id)?.index===vertex))return bad('reused or unbound seam',j);
       vertices.add(vertex);
       const w=N.get(vertex),p=N.get(w?.values.point);
       if(w?.name!=='VERTEX'||w.values.owner!==b.index||p?.name!=='POINT')return bad('unowned native seam',j);
       const d=subtract(vec(p.values.pvec),O);
       if(dot(d,D)!==0n||dot(d,d)!==r*r)return bad('seam not on literal sphere ring',j);
   }else if(q.v!==null)return bad('unexpected decoded endpoint',j);
   const level=dot(u,ax),orientation=sign(dot(D,ax))*sense(c.values.sense)*sense(n.values.sense)*direction;
   assert(orientation);
   const peerSurface=N.get(other.values.surface);
   let exactPeerPlane=null;
   if(peerSurface?.name==='PLANE'){
       const A=vec(peerSurface.values.normal),U=vec(peerSurface.values.pvec);
       exactPeerPlane=!zero(A)&&zero(cross(A,D))&&dot(A,subtract(O,U))===0n;
   }
   let exactTangentCylinder=null;
   if(peerSurface?.name==='CYLINDER'&&zero(u)){
      const vs=peerSurface.values,T=vec(vs.axis),Qc=vec(vs.pvec);
      const native=cylinder?.rows.find(x=>x.face===other.values.node_id);
      const matchingRing=native?.rings?.filter(x=>x.ring===e.values.node_id&&x.peerFace===a.values.node_id)??[];
      exactTangentCylinder=native?.status==='strict exact annular band'&&matchingRing.length===1&&
         !zero(T)&&zero(cross(T,D))&&zero(cross(subtract(O,Qc),T))&&exact(vs.radius)===r&&
         sense(vs.sense)*sense(other.values.sense)===direction;
   }
   rings.push({ordinal:j,edge:e.values.node_id,greatCircle:zero(u),level,orientation,
       role:orientation===1?'retain above':'retain below',peerKind:peerSurface?.name??null,peerFace:other.values.node_id,
       exactPeerPlane,exactTangentCylinder,hasSeam:!!vertex,chartAxis:zero(cross(D,A0)),
       rawChain:hash(Buffer.from(JSON.stringify([a.index,l.index,n.index,e.index,peer.index,c.index,vertex])))});
   i=l.values.next;
 }
 if(i)return bad('extra raw loop outside selected profile');
 if(rings.length===2){
    const [L,U]=rings.slice().sort((u,v)=>sign(u.level-v.level));
    if(L.level===U.level||L.orientation!==1||U.orientation!==-1)return bad('rings do not bound one directed band');
 }
 return {face:f.id,status:rings.length===1?'strict exact spherical cap':'strict exact spherical band',
     rings:rings.map(({level,...r})=>r)};
}
const reports=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
    const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(n=>[n.index,n])),[F,E,V]=maps(p,N);
    const rows=M.faces.filter(f=>f.surface.type==='sphere').map(f=>finiteSphere(f,M,N,F,E,V,cylinderProof.get(h)));
    if(rows.length)reports.push({h,group,code:q.code,config:q.sel.selected,faces:M.faces.map(f=>[f.id,f.surface.type]),rows});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(reports.sort((a,b)=>a.h.localeCompare(b.h))));
