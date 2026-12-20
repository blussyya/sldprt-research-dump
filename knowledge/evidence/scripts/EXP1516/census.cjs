function maps(parsed,N){
 const H=new Set(parsed.hidden??[]);
 let next=parsed.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 const M=[];
 for(const t of [14,16,18]){
  const owner=n=>t===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
  const seen=new Set(),F=new Map();
  for(const n of parsed.nodes.filter(n=>n.type===t).sort((a,b)=>H.has(owner(a))-H.has(owner(b))||a.index-b.index)){
   const id=seen.has(n.values.node_id)?next++:n.values.node_id;seen.add(n.values.node_id);
   if(!H.has(owner(n))) F.set(id,n);
  }
  M.push(F);
 }
 return M;
}
const BITS=Buffer.alloc(8), mask=(1n<<52n)-1n;
function exact(x){
 assert(Number.isFinite(x)); BITS.writeDoubleLE(x);
 const bits=BITS.readBigUInt64LE(),e=Number((bits>>52n)&2047n);
 const n=e?((bits&mask)|(1n<<52n))<<BigInt(e-1):(bits&mask);
 return (bits>>63n)?-n:n;
}
const vec=x=>x.map(exact);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
const sign=x=>x>0?1:x<0?-1:0, sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const subtract=(a,b)=>a.map((x,i)=>x-b[i]);
const squared=x=>dot(x,x);
function containment(L,outer,n,direction,coplanar,placement){
 if(!coplanar)return {status:'not exactly coplanar'};
 if(!placement)return {status:'not exact native curve placement'};
 const O=L[outer],H=L.filter((x,i)=>i!==outer);
 if(H.some(x=>x.type!=='circle'))return {status:'noncircular hole outside scope'};
 let containmentTests=0,convexityTests=0,disjointTests=0;
 if(O.type==='circle'){
  for(const h of H){
   const r=O.radius-h.radius,v=subtract(O.centre,h.centre);containmentTests++;
   if(!(r>0n&&squared(v)<r*r))return {status:'circle not strictly contained'};
  }
 }else{
  const A=O.vertices,orient=BigInt(direction),n2=squared(n);
  for(const [i,a] of A.entries()){
   const j=(i+1)%A.length,e=subtract(A[j],a);
   for(const [k,p] of A.entries()){
    if(k===i||k===j)continue;
    convexityTests++;
    if(orient*dot(n,cross(e,subtract(p,a)))<=0n)return {status:'outer polygon not strictly convex'};
   }
   for(const h of H){
    const m=orient*dot(n,cross(e,subtract(h.centre,a)));containmentTests++;
    if(!(m>0n&&m*m>h.radius*h.radius*squared(e)*n2))return {status:'circle crosses or touches polygon side'};
   }
  }
 }
 for(let i=0;i<H.length;i++)for(let j=i+1;j<H.length;j++){
  const a=H[i],b=H[j],r=a.radius+b.radius;disjointTests++;
  if(squared(subtract(a.centre,b.centre))<=r*r)return {status:'holes touch or overlap'};
 }
 return {status:'strict geometric containment',outer:O.type,holes:H.length,containmentTests,convexityTests,disjointTests};
}

function check(f,M,N,F,E,V){
 const bad=(status,where)=>({face:f.id,status,where});
 const face=F.get(f.id),g=face?.values,p=N.get(g?.surface);
 if(face?.name!=='FACE'||p?.name!=='PLANE'||p.values.node_id!==f.surface.node)return bad('raw face or plane binding');
 const direction=sense(g.sense)*sense(p.values.sense);
 if((direction===1)!==f.sameSense)return bad('raw face orientation mismatch');
 const visits=new Set(),loopset=new Set(),edgeIds=new Set(),faceVertexRaw=new Set(),faceVertexPositions=new Set();
 let link=g.loop,outerCount=0,no=0,maxPlaneResidual=0,maxLineResidual=0,maxCircleAxisCross=0,maxCircleVertexResidual=0,exactOffPlane=0;
 const rings=[],geom=[];let exactPlacement=true;
 const planeN=vec(p.values.normal),O=vec(p.values.pvec);
 while(link){
  const L=N.get(link),a=f.loops[no];
  if(L?.name!=='LOOP'||L.values.face!==face.index||loopset.has(link)||!a)return bad('raw loop ownership',no);
  loopset.add(link);
  let j=0,at=L.values.fin,start=null,last=null,circleWinding=null,circleVertexMode=null,circleGeometry=null;const q=[],chain=[],positions=new Set(),vertices=new Set();
  if(!at)return bad('no native FIN in loop',no);
  do{
   const fin=N.get(at), e=M.edges.get(a.coedges[j]?.edge),edge=E.get(e?.id);
   if(fin?.name!=='FIN'||fin.values.loop!==L.index||visits.has(at)||!e||edge?.index!==fin.values.edge)return bad('raw FIN ownership',no);
   visits.add(at);
   const other=N.get(fin.values.other),fwd=N.get(fin.values.forward),rev=N.get(fin.values.backward),plus=N.get(edge.values.fin);
   if(other?.name!=='FIN'||other.values.other!==fin.index||other.values.edge!==edge.index||
      fwd?.values.backward!==fin.index||rev?.values.forward!==fin.index||plus?.values.sense!=='+'||
      sense(fin.values.sense)!==-sense(other.values.sense)||(a.coedges[j].sense!==(fin.values.sense==='+'))||
      (fin.values.sense==='+'?plus.index!==fin.index:plus.index!==other.index))
      return bad('raw FIN direction or reciprocal link',no);
   chain.push([e.id,fin.index,other.index,other.values.vertex||0,fin.values.vertex||0,fin.values.sense]);
   if(e.tolerant||!edge.values.curve)return bad('FIN-only edge',no);
   const line=N.get(edge.values.curve);
   if(!['LINE','CIRCLE'].includes(line?.name)||line.name.toLowerCase()!==e.curve.type||line.values.node_id!==e.curve.node)
       return bad('not direct line or circle',no);
   if((sense(line.values.sense)===1)!==e.sameSense)return bad('native curve EDGE sense mismatch',no);
   if(line.name==='CIRCLE'){
    const z=line.values;
    if(a.coedges.length!==1||j!==0||fin.values.forward!==at||fin.values.backward!==at)
        return bad('partial or multiple circular FINs',no);
    const i=fin.values.vertex,k=other.values.vertex;
    if(i!==k||!(z.radius>0))return bad('circle has distinct endpoints or invalid radius',no);
    if(edgeIds.has(e.id))return bad('repeated EDGE or seam',no);edgeIds.add(e.id);
    const cn=vec(z.normal),cx=vec(z.x_axis);
    if(dot(cn,cx)!==0n||!cx.some(q=>q!==0n))exactPlacement=false;
    if(cross(cn,planeN).some(x=>x!==0n))return bad('nonparallel circle axis words',no);
    circleWinding=sign(dot(cn,planeN))*sense(z.sense)*sense(fin.values.sense)*direction;
    if(!circleWinding)return bad('zero circle axis',no);
    maxCircleAxisCross=Math.max(maxCircleAxisCross,G.norm(G.cross(e.curve.n,f.surface.n)));
    maxPlaneResidual=Math.max(maxPlaneResidual,Math.abs(G.dot(G.sub(z.centre,p.values.pvec),f.surface.n)));
    if(dot(planeN,vec(z.centre).map((x,j)=>x-O[j]))!==0n)exactOffPlane++;
    if(i){
     if(!e.v?.every(v=>V.get(v)?.index===i))return bad('closed circle vertex mapping',no);
     const point=N.get(N.get(i)?.values.point);
     if(point?.name!=='POINT'||faceVertexRaw.has(i))return bad('reused circular seam vertex',no);
     faceVertexRaw.add(i);
     const pv=point.values.pvec,pk=vec(pv).map(x=>x.toString()).join(',');
     if(faceVertexPositions.has(pk))return bad('reused circle seam position',no);
     faceVertexPositions.add(pk);
     const d=G.sub(pv,z.centre);
     const ex=vec(pv).map((x,j)=>x-exact(z.centre[j])),R=exact(z.radius);
     if(dot(ex,cn)!==0n||dot(ex,ex)!==R*R)exactPlacement=false;
     maxCircleVertexResidual=Math.max(maxCircleVertexResidual,Math.abs(G.norm(d)-z.radius),Math.abs(G.dot(d,e.curve.n)));
     circleVertexMode='one repeated native vertex';
    }else{
     if(e.v!==null)return bad('circle unexpectedly has decoded vertices',no);
     circleVertexMode='no native vertex';
    }
    circleGeometry={type:'circle',centre:vec(z.centre),radius:exact(z.radius)};
    at=fin.values.forward;j++;continue;
   }
   const fi=fin.values.vertex,oi=other.values.vertex;
   if(!fi||!oi)return bad('missing native endpoint',no);
   if(fi===oi)return bad('same raw vertex at both ends',no);
   const vs=[oi,fi],points=vs.map(x=>N.get(N.get(x)?.values.point));
   if(points.some(x=>x?.name!=='POINT')||vs.some(x=>N.get(x)?.name!=='VERTEX'))return bad('raw vertex or point binding',no);
   const ev=(fin.values.sense==='+'?e.v:e.v?.slice().reverse());
   if(!ev?.every((id,i)=>V.get(id)?.index===vs[i]&&eq(M.vertices.get(id).p,points[i].values.pvec)))
       return bad('native endpoint ordering mismatch',no);
   const [P,Q]=points.map(x=>x.values.pvec);
   if(last!==null&&last!==oi)return bad('raw vertex chain does not close',no);
   if(start===null)start=oi;
   if(vertices.has(oi)||faceVertexRaw.has(oi))return bad('reused vertex inside or between loops',no);
   vertices.add(oi);faceVertexRaw.add(oi);
   const pointKey=P.map(x=>exact(x).toString()).join(',');
   if(positions.has(pointKey)||faceVertexPositions.has(pointKey))return bad('duplicate coordinate vertex',no);
   positions.add(pointKey);faceVertexPositions.add(pointKey);
   if(edgeIds.has(e.id))return bad('repeated EDGE or seam',no);
   edgeIds.add(e.id);
   last=fi;q.push(vec(P));
   maxPlaneResidual=Math.max(maxPlaneResidual,Math.abs(G.dot(G.sub(P,p.values.pvec),f.surface.n)));
   if(dot(planeN,vec(P).map((x,i)=>x-O[i]))!==0n)exactOffPlane++;
   for(const X of [P,Q])maxLineResidual=Math.max(maxLineResidual,G.norm(G.cross(G.sub(X,line.values.pvec),e.curve.d)));
   const exactP=vec(P),chord=vec(Q).map((x,i)=>x-exactP[i]),desired=sense(line.values.sense)*sense(fin.values.sense);
   const ld=vec(line.values.direction),lp=vec(line.values.pvec);
   if(sign(dot(chord,ld))!==desired)return bad('source line direction inconsistent',no);
   if(cross(exactP.map((x,i)=>x-lp[i]),ld).some(x=>x!==0n)||cross(chord,ld).some(x=>x!==0n))exactPlacement=false;
   at=fin.values.forward;j++;
  }while(at!==L.values.fin);
  if(circleWinding!==null){
   if(j!==1)return bad('full circle is not a single FIN',no);
   if(circleWinding===1)outerCount++;
   geom.push(circleGeometry);
   rings.push({ordinal:no,finCount:1,winding:circleWinding,shape:'full circle',circleVertexMode,chainDigest:hash(Buffer.from(JSON.stringify(chain)))});
   link=L.values.next;no++;continue;
  }
  if(j!==a.coedges.length||j<3||last!==start)return bad('incomplete raw loop closure',no);
  const twice=q.reduce((acc,v,i)=>acc+dot(planeN,cross(v,q[(i+1)%q.length])),0n);
  const oriented=sign(twice)*direction;if(!oriented)return bad('zero projected signed area',no);
  if(oriented===1)outerCount++;
  geom.push({type:'polygon',vertices:q});
  rings.push({ordinal:no,finCount:j,winding:oriented,shape:'line polygon',chainDigest:hash(Buffer.from(JSON.stringify(chain)))});
  link=L.values.next;no++;
 }
 if(no!==f.loops.length||outerCount!==1)return bad('not exactly one positive winding loop');
 const outer=rings.find(x=>x.winding===1).ordinal;
 const contain=containment(geom,outer,planeN,direction,exactOffPlane===0,exactPlacement);
 if(contain.status==='strict geometric containment'){
   if(geom.length===2&&geom.every(q=>q.type==='circle'))
       contain.reversedRoleControl=containment(geom,1-outer,planeN,-direction,true,true).status;
   if(geom[outer].type==='polygon')
       contain.reversedDirectionControl=containment(geom,outer,planeN,-direction,true,true).status;
 }
 return {face:f.id,status:'closed directed line or full-circle loops',surface:f.surface.node,rawFace:face.values.node_id,
         direction,loops:rings,outerOrdinal:rings.find(q=>q.winding===1).ordinal,maxPlaneResidual,maxLineResidual,maxCircleAxisCross,maxCircleVertexResidual,exactOffPlane,contain};
}
const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(n=>[n.index,n])),[F,E,V]=maps(p,N),rows=[];
 for(const f of M.faces)if(f.surface.type==='plane'&&f.loops.length>1)rows.push(check(f,M,N,F,E,V));
 if(rows.length)out.push({h,group,code:q.code,config:q.sel.selected,rows});
}
assert.equal(proof.size,0);
const redacted=out.map(p=>({...p,rows:p.rows.filter(r=>r.contain).map(r=>({
 face:r.face,surface:r.surface,outerOrdinal:r.outerOrdinal,chainDigests:r.loops.map(l=>l.chainDigest),
 contain:r.contain}))})).filter(p=>p.rows.length);
console.log(JSON.stringify(redacted.sort((a,b)=>a.h.localeCompare(b.h))));
