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
const fixed=exact(1);
function controls(N,b){
 const k=N.get(b.values.nurbs)?.values;
 if(!k||!['B_SURFACE','B_CURVE'].includes(b.name))return null;
 const tensor=b.name==='B_SURFACE',n=tensor?k.n_u_vertices*k.n_v_vertices:k.n_vertices;
 const d=k.vertex_dim||0,c=N.get(k.bspline_vertices)?.values.vertices;
 if(d!==(k.rational?4:3)||!Number.isSafeInteger(n)||n<2||!c||c.length!==n*d||!c.every(Number.isFinite))return null;
 const dimensions=tensor?
     [[k.u_degree,k.n_u_vertices,k.u_knots,k.u_knot_mult,k.u_periodic,k.u_closed],
      [k.v_degree,k.n_v_vertices,k.v_knots,k.v_knot_mult,k.v_periodic,k.v_closed]]:
     [[k.degree,n,k.knots,k.knot_mult,k.periodic,k.closed]];
 const domains=dimensions.map(([p,n,kId,mId,periodic,closed])=>{
     const ks=N.get(kId)?.values.knots,ms=N.get(mId)?.values.mult;
     const valid=ks&&ms&&ks.length===ms.length&&ks.length>=2&&ks.every((x,i)=>Number.isFinite(x)&&(!i||x>ks[i-1]))&&
               ms.every(x=>Number.isInteger(x)&&x>0&&x<=p+1);
     const clamped=valid&&ms[0]===p+1&&ms.at(-1)===p+1&&ms.reduce((a,b)=>a+b,0)===n+p+1;
     return {p,n,valid:!!valid,clamped:!!clamped,continuousInterior:!!clamped&&ms.slice(1,-1).every(x=>x<=p),periodic:!!periodic,closed:!!closed};
 });
 const points=Array.from({length:n},(_,i)=>({a:vec(c.slice(i*d,i*d+3)),w:k.rational?exact(c[i*d+3]):fixed}));
 return {points,rational:k.rational,weightPositive:points.every(p=>p.w>0n),domains};
}
const sq=x=>dot(x,x);
const radicalZero=(a,b,n)=>sign(a)===-sign(b)&&a*a*n===b*b;
const radicalVector=(A,B,n)=>A.map((a,i)=>radicalZero(a,B[i],n));
function squaredPlaneDistance(t,n){
 let a=t*t,b=sq(n),exponent=-2148;
 if(!a)return {positive:false};
 let j=a,k=b;while(k){const x=j%k;j=k;k=x;}
 a/=j;b/=j;
 while(a%2n===0n){a/=2n;exponent++;}
 while(b%2n===0n){b/=2n;exponent--;}
 return {positive:true,n:a.toString(),d:b.toString(),exponent};
}
const off=new Map(JSON.parse(fs.readFileSync(process.env.OFFSETS)).map(x=>[x.h,x]));
const railReport=[];
for(const [group,root] of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h),o=off.get(h);
 if(!q||!o||q.group!==group)continue;off.delete(h);
 assert(o.group===group&&o.code===q.code&&o.config===q.sel.selected);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 for(const f of M.faces.filter(x=>x.surface.type==='offset')){
    const rf=F.get(f.id),s=N.get(rf.values.surface);
    assert(o.faces.some(x=>x.face===rf.index&&x.body===f.body&&x.chain[0].index===s.index));
    for(const co of f.loops.flatMap(l=>l.coedges)){
       const e=E.get(co.edge),rawLine=N.get(e?.values.curve);
       if(rawLine?.name!=='LINE')continue;
       const core={h,group,code:q.code,config:q.sel.selected,face:f.id,offset:s.values.node_id,edge:co.edge};
       const p=N.get(e.values.fin),m=N.get(p?.values.other),a=co.sense?p:m,b=co.sense?m:p;
       const peer=N.get(N.get(b?.values.loop)?.values.face),plane=N.get(peer?.values.surface), model=M.edges.get(co.edge);
       if(p?.name!=='FIN'||m?.name!=='FIN'||p.values.sense!=='+'||m.values.sense!=='-'||p.values.other!==m.index||
          m.values.other!==p.index||e.index!==p.values.edge||e.index!==m.values.edge||
          N.get(N.get(a.values.loop)?.values.face)?.index!==rf.index||e.values.owner!==f.body||
          !M.faces.some(z=>F.get(z.id)?.index===peer?.index&&z.body===f.body)||model.pcurves.length||p.values.curve||m.values.curve||
          plane?.name!=='PLANE'){
            railReport.push({...core,status:'unbound raw LINE, opposite plane or carrier'});continue;
       }
       const v0=N.get(m.values.vertex),v1=N.get(p.values.vertex);
       if(!model.v||model.v.length!==2||v0?.index!==V.get(model.v[0])?.index||v1?.index!==V.get(model.v[1])?.index||
          v0?.name!=='VERTEX'||v1?.name!=='VERTEX'||v0.values.owner!==f.body||v1.values.owner!==f.body){
          railReport.push({...core,status:'unbound exact native vertex pair'});continue;
       }
       const Xs=[v0,v1].map(v=>N.get(v.values.point));
       if(Xs.some(x=>x?.name!=='POINT')){
          railReport.push({...core,status:'no literal point records'});continue;
       }
       const X=Xs.map(p=>vec(p.values.pvec)),L=vec(rawLine.values.pvec), dl=vec(rawLine.values.direction),
              P0=vec(plane.values.pvec), n=vec(plane.values.normal);
       const basis=N.get(s.values.surface),sc=N.get(basis?.values.section),u=sc?.name==='B_CURVE'?controls(N,sc):null;
       if(basis?.name!=='SWEPT_SURF'||s.values.sense!==basis.values.sense||!Number.isFinite(s.values.offset)||
          !u||u.rational||!u.weightPositive||!u.domains.every(x=>x.clamped&&!x.closed&&!x.periodic)||
          !basis.values.sweep.every(Number.isFinite)||zero(dl)||zero(n)){
           railReport.push({...core,status:'unsupported offset source frame or section'});continue;
       }
       const D=vec(basis.values.sweep), d=exact(s.values.offset)*BigInt(sense(basis.values.sense));
       const rawLineParallelSweep=!zero(D)&&zero(cross(dl,D));
       const rawLineParallelPlane=dot(n,dl)===0n;
       const rawLineContainedInPlane=rawLineParallelPlane&&dot(n,subtract(L,P0))===0n;
       const literalOriginPlaneGap2=squaredPlaneDistance(dot(n,subtract(L,P0)),n);
       const savedVertexPlaneGap2=X.map(x=>squaredPlaneDistance(dot(n,subtract(x,P0)),n));
       const rawEndpointLine=X.map(x=>zero(cross(subtract(x,L),dl)));
       const rawEndpointPlane=X.map(x=>dot(n,subtract(x,P0))===0n);
       const pts=u.points.map(x=>x.a);
       const compare=(i,j,tag)=>{
          const terminal=pts[i], du=i===0?subtract(pts[j],terminal):subtract(terminal,pts[j]), C=cross(du,D),nn=sq(C);
          if(!nn)return {tag,status:'singular section derivative crossed with sweep'};
          const cD=C.map(x=>x*d);
          const railInLine=rawLineParallelSweep&&radicalVector(cross(subtract(terminal,L),dl),cross(cD,dl),nn).every(Boolean);
          const planePart0=dot(n,subtract(terminal,P0)),planePart1=dot(n,cD);
          const railInPlane=dot(n,D)===0n&&radicalZero(planePart0,planePart1,nn);
          const exactVertices=X.map(x=>radicalVector(cross(subtract(terminal,x),D),cross(cD,D),nn).every(Boolean));
          const reversedInPlane=dot(n,D)===0n&&radicalZero(dot(n,subtract(terminal,P0)),-dot(n,cD),nn);
          return {tag,status:'exact terminal-offset support check',railInLine,railInPlane,exactVertices,reversedInPlane,terminalBasePointInPlane:planePart0===0n,terminalNormalTangentToPlane:planePart1===0n};
       };
       const endpoints=[compare(0,1,'lower'),compare(pts.length-1,pts.length-2,'upper')];
       const testDirections={planeParallelSweep:dot(n,D)===0n,
         rawLineAndPlaneHaveNoOpenCommonSegment:!rawLineContainedInPlane};
       assert(rawLineParallelSweep&&testDirections.rawLineAndPlaneHaveNoOpenCommonSegment);
       railReport.push({...core,status:'bounded direct sweep rail screen',rawPeer:peer.values.node_id,rawLine:rawLine.values.node_id,
            rawLineParallelSweep,rawLineParallelPlane,rawLineContainedInPlane,rawEndpointLine,rawEndpointPlane,
            testDirections,literalOriginPlaneGap2,savedVertexPlaneGap2,
            nativeLineSense:rawLine.values.sense,nativeBasisSense:basis.values.sense,offsetSign:sign(d), endpoints});
    }
 }
}
assert(!off.size&&railReport.length===4);
console.log(JSON.stringify(railReport.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));
