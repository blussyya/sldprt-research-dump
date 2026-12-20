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
const zero=a=>a.every(x=>x===0n);
const out=[];
const old=new Map();
for(const r of JSON.parse(fs.readFileSync(process.env.SPUN))){
 if(r.rows?.length===2&&r.rows.some(q=>q.status==='other or FIN-only carrier'&&q.type===null)){
   if(!old.has(r.h))old.set(r.h,[]);old.get(r.h).push(r);
 }
}
function getCurve(N,n,surface,periodic){
 const a=N.get(n.values.curve),b=N.get(a?.values.basis_curve),c=N.get(b?.values.b_curve),n0=N.get(c?.values.nurbs),q=n0?.values;
 if(a?.name!=='TRIMMED_CURVE'||b?.name!=='SP_CURVE'||b.values.surface!==surface||c?.name!=='B_CURVE'||
    !q||q.vertex_dim!==2||q.rational||q.periodic!==periodic||q.closed!==periodic)return null;
 const W=N.get(q.knots)?.values.knots,M=N.get(q.knot_mult)?.values.mult,V=N.get(q.bspline_vertices)?.values.vertices;
 if(!W||!M||!V||W.length!==M.length||W.length<q.n_knots||V.length!==q.n_vertices*2||
    !V.every(Number.isFinite))return null;
 const k=W.slice(0,q.n_knots),m=M.slice(0,q.n_knots),sum=m.reduce((a,b)=>a+b,0);
 if(W.slice(q.n_knots).some(x=>x!==null)||M.slice(q.n_knots).some(x=>x!==0)||
    !k.every((x,i)=>Number.isFinite(x)&&(!i||k[i-1]<x))||!m.every(x=>x>0&&Number.isInteger(x)&&x<=q.degree+1)||
    (!periodic&&(m[0]!==q.degree+1||m.at(-1)!==q.degree+1))||sum!==q.n_vertices+q.degree+1)return null;
 const span=[a.values.parm_1,a.values.parm_2];
 if(!a.values.point_1.every(Number.isFinite)||!a.values.point_2.every(Number.isFinite)||
    span[0]===span[1])return null;
 const K=k.flatMap((a,i)=>Array(m[i]).fill(a)), lo=K[q.degree],hi=K[q.n_vertices];
 if(!(hi>lo))return null;
 if(periodic){
    const d=exact(hi)-exact(lo),a=exact(Math.min(...span)),b=exact(Math.max(...span));
    if(b-a!==d||(a-exact(lo))%d!==0n)return null;
 }else if(Math.min(...span)!==lo||Math.max(...span)!==hi)return null;
 return {a,b,c,n0,q,k,m,V,span};
}
function examine(M,P,N,row){
 const f=N.get(row.face),s=N.get(f?.values.surface),c=N.get(s?.values.profile);
 const item=row.rows.find(q=>q.status==='other or FIN-only carrier'&&q.type===null),follow=row.rows.find(q=>q!==item);
 const fin=N.get(item.fin),e=N.get(item.edge),peer=N.get(fin?.values.other),l=N.get(item.loop),lp=N.get(peer?.values.loop);
 const g=N.get(lp?.values.face),pl=N.get(g?.values.surface), body=f=>N.get(f.values.shell)?.values.body||N.get(f.values.front_shell)?.values.body;
 const keys={face:row.face,rawEdge:item.edge,rawFin:item.fin,otherFace:g?.index,otherFin:peer?.index,
             otherBoundaryRawEdge:follow.edge};
 const no=(status,x={})=>({...keys,status,...x});
 if(f?.name!=='FACE'||s?.name!=='SPUN_SURF'||c?.name!=='CIRCLE'||e?.name!=='EDGE'||e.values.curve||
    fin?.name!=='FIN'||peer?.name!=='FIN'||fin.values.other!==peer.index||peer.values.other!==fin.index||
    fin.values.edge!==e.index||peer.values.edge!==e.index||fin.values.sense===peer.values.sense||
    e.values.fin!==(fin.values.sense==='+'?fin.index:peer.index)||fin.values.loop!==l?.index||l.values.face!==f.index||
    fin.values.forward!==fin.index||fin.values.backward!==fin.index||peer.values.forward!==peer.index||peer.values.backward!==peer.index||
    fin.values.vertex||peer.values.vertex||g?.name!=='FACE'||pl?.name!=='PLANE'||body(g)!==body(f)||e.values.owner!==body(f))
       return no('not one reciprocal vertexless loop on each native support');
 const q=getCurve(N,fin,s.index,false),p=getCurve(N,peer,pl.index,true);
 if(!q||!p||q.q.degree!==1||q.q.n_vertices!==2||p.q.degree!==2)
       return no('not a full counted degree-one orbit and polynomial plane chart');
 const [u,a,v,b]=q.V;
 if(u!==v||a===b)return no('not constant profile phase plus variable spin angle');
 const planeN=vec(pl.values.normal),planeX=vec(pl.values.x_axis);
 if(zero(planeN)||zero(planeX)||dot(planeN,planeX)!==0n)return no('invalid opposing plane frame');
 const nonconstant=p.V.some((x,i)=>!Object.is(x,p.V[i%2])&&x!==p.V[i%2]);
 if(!nonconstant)return no('opposing plane polynomial constant');
 const A=vec(s.values.axis),X=vec(s.values.x_axis),C=vec(c.values.centre),O=vec(s.values.base);
 const PN=vec(c.values.normal),PX=vec(c.values.x_axis),U=exact(1);
 if(dot(A,A)!==U*U||dot(X,X)!==U*U||dot(A,X)!==0n||dot(PN,PN)!==U*U||dot(PX,PX)!==U*U||
    dot(PN,PX)!==0n||dot(PN,A)!==0n||dot(PN,subtract(C,O))!==0n)
      return no('spin or generating circle frame outside exact guard',{
         unitSpinAxis:dot(A,A)===U*U,unitSpinReference:dot(X,X)===U*U,spinOrthogonal:dot(A,X)===0n,
         unitProfileNormal:dot(PN,PN)===U*U,unitProfileReference:dot(PX,PX)===U*U,profileFrameOrthogonal:dot(PN,PX)===0n,
         profilePlaneParallelToAxis:dot(PN,A)===0n,profilePlaneContainsBase:dot(PN,subtract(C,O))===0n});

 const v0=subtract(C,O),rho=dot(v0,v0)*U*U-dot(v0,A)*dot(v0,A),r=exact(c.values.radius);
 if(r<=0n||rho<=r*r*U*U)return no('zero or not definitively positive orbit radius');
 return {...keys,status:'strict unchanged FIN carrier mismatch',rawBody:e.values.owner,
    spinC:c.index,spinCarrier:q.a.index,planeCarrier:p.a.index,
    spinPhase:u,spinAngleEndpoints:q.span[0]<q.span[1]?[a,b]:[b,a],
    peerStoredPhaseOrder:p.span[0]<p.span[1]?1:-1,planeControls:p.q.n_vertices,
    planeChartPeriod:p.span[0]<p.span[1]?[p.span[0],p.span[1]]:[p.span[1],p.span[0]],
    peerPolynomial:{knots:p.k,mult:p.m,control:p.V,degree:p.q.degree,count:p.q.n_vertices},
    spinWrapperPointsCoincident:eq(q.a.values.point_1,q.a.values.point_2),
    peerWrapperPointsCoincident:eq(p.a.values.point_1,p.a.values.point_2),
    spinRadiusLowerBaseSquared:{n:rho.toString(),exp:-4296},minorRadius:c.values.radius,
    companionGuard:follow.condition?.length?{identity:follow.joins,peer:follow.peer}:null};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h),a=old.get(h);
 if(!q||!a||q.group!==group)continue;old.delete(h);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(x=>[x.index,x]));
 for(const r of a){assert(q.sel.selected===r.cfg);out.push({h,group,code:q.code,config:q.sel.selected,...examine(M,P,N,r)});}
}
assert(old.size===0&&out.length===23);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.face-b.face)));
