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
function exactBody(P,N,B,M){
 const walk=(i,t,n,p,w)=>{
    const seen=new Set(),r=[];let last=0;
    for(;i;){const x=N.get(i);if(x?.name!==t||x.values[p]!==last||seen.has(i)||!w(x))return null;
       seen.add(i);r.push(i);last=i;i=x.values[n];}
    return r;
 };
 const same=(a,b)=>a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(x=>b.includes(x));
 const regions=walk(B.values.region,'REGION','next','previous',x=>x.values.body===B.index);
 if(regions?.length!==2)return null;
 const solid=regions.map(i=>N.get(i)).find(x=>x.values.type==='S'),empty=regions.map(i=>N.get(i)).find(x=>x.values.type==='V');
 const sh=N.get(solid?.values.shell),vo=N.get(empty?.values.shell);
 if(sh?.name!=='SHELL'||vo?.name!=='SHELL'||sh.values.next||vo.values.next||
    sh.values.region!==solid.index||vo.values.region!==empty.index||
    sh.values.body!==B.index||![0,B.index].includes(vo.values.body)||B.values.shell!==sh.index||sh.values.front_face||vo.values.face||
    sh.values.edge||vo.values.edge||sh.values.vertex||vo.values.vertex)return null;
 const faceOwner=x=>x.values.shell===sh.index&&x.values.front_shell===vo.index;
 const faces=walk(sh.values.face,'FACE','next','previous',faceOwner),rev=walk(vo.values.front_face,'FACE','next_front','previous_front',faceOwner);
 const edges=walk(B.values.edge,'EDGE','next','previous',x=>x.values.owner===B.index);
 const vertices=walk(B.values.vertex,'VERTEX','next','previous',x=>x.values.owner===B.index);
 if(!faces||!rev||!edges||!vertices||!same(faces,rev)||faces.length!==M.faces.length||!M.faces.every(f=>f.body===B.index)||
    !same(edges,P.nodes.filter(x=>x.name==='EDGE'&&x.values.owner===B.index).map(x=>x.index))||
    !same(vertices,P.nodes.filter(x=>x.name==='VERTEX'&&x.values.owner===B.index).map(x=>x.index)))return null;
 return {solid:solid.index,void:empty.index,shell:sh.index,reverseShell:vo.index,faces,rev,edges,vertices};
}
const H='1b5b108bee03f045f2987a10d17173c4b3c9198d3183af0508bfe4f85418f22a',out=[],U=exact(1);
function rawRead(M,P,N,F,E){
 const f=N.get(67),s=N.get(f.values.surface), c=N.get(s.values.profile), b=N.get(c.values.nurbs);
 const body=N.get(N.get(f.values.shell).values.body);
 assert(f.name==='FACE'&&s.name==='SPUN_SURF'&&s.index===63&&s.values.owner===f.index&&c.name==='B_CURVE'&&c.values.owner===body.index&&
        body.name==='BODY'&&body.values.body_type===1&&M.bodies.length===1&&M.bodies[0].type==='solid');
 const A=vec(s.values.axis),X=vec(s.values.x_axis),O=vec(s.values.base);
 assert(dot(A,A)===U*U&&dot(X,X)===U*U&&dot(A,X)===0n);
 const z=b.values, knots=N.get(z.knots).values.knots,mult=N.get(z.knot_mult).values.mult,v=N.get(z.bspline_vertices).values.vertices;
 assert(!z.rational&&!z.periodic&&!z.closed&&z.vertex_dim===3&&z.degree===3&&z.n_vertices===6&&z.n_knots===4&&
        knots.length===4&&v.length===18&&eq(mult,[4,1,1,4])&&knots.every((x,i)=>Number.isFinite(x)&&(!i||x>knots[i-1])));
 const cpts=Array.from({length:6},(_,i)=>vec(v.slice(3*i,3*i+3)));
 const axial=cpts.map(x=>dot(A,subtract(x,O))), radial=cpts.map(x=>dot(X,subtract(x,O)));
 const axisSign=sign(axial[1]-axial[0]);
 const radialSign=sign(radial[1]-radial[0]);
 const radialMonotone=radialSign!==0&&radial.every((x,i)=>!i||sign(x-radial[i-1])===radialSign);
 const ratio=radial.slice(1).map((r,i)=>[radial[i]-r,axial[i]-axial[i+1]]).sort((a,b)=>sign(a[0]*b[1]-b[0]*a[1]));
 assert(radialSign===-1&&radialMonotone&&ratio.every(x=>x[0]>0n&&x[1]>0n));
 const monotone=axisSign!==0&&axial.every((x,i)=>!i||sign(x-axial[i-1])===axisSign);
 assert(axisSign&&monotone&&radial.every(x=>x>0n)&&cpts.every(x=>dot(cross(A,X),subtract(x,O))===0n));
 const bodyProof=exactBody(P,N,body,M);
 assert(bodyProof&&bodyProof.faces.includes(f.index));
 const sf=M.faces.find(x=>F.get(x.id)?.index===f.index);
 assert(sf?.body===body.index&&sf.surface.type==='spun'&&sf.sameSense===(sense(f.values.sense)*sense(s.values.sense)===1));
 const rings=[],marked=new Set(); let ptr=f.values.loop;
 for(const dl of sf.loops){
    const l=N.get(ptr),a=N.get(l?.values.fin),o=N.get(a?.values.other),e=N.get(a?.values.edge),q=N.get(e?.values.curve);
    const other=N.get(N.get(o?.values.loop)?.values.face),p=N.get(other?.values.surface);
    assert(dl.coedges.length===1&&l?.name==='LOOP'&&l.values.face===f.index&&a?.name==='FIN'&&a.values.loop===ptr&&
      a.values.forward===a.index&&a.values.backward===a.index&&o?.name==='FIN'&&o.values.other===a.index&&
      a.values.sense!==o.values.sense&&a.values.vertex===0&&o.values.vertex===0&&!a.values.curve&&!o.values.curve&&
      e?.name==='EDGE'&&e.values.owner===body.index&&o.values.edge===e.index&&
      e.values.fin===(a.values.sense==='+'?a.index:o.index)&&other?.name==='FACE'&&bodyProof.faces.includes(other.index)&&
      dl.coedges[0].sense===(a.values.sense==='+')&&E.get(dl.coedges[0].edge)?.index===e.index&&
      M.edges.get(dl.coedges[0].edge).v===null&&q?.name==='CIRCLE'&&!marked.has(e.index));
    marked.add(e.index);
    const Q=vec(q.values.normal),C=vec(q.values.centre),W=vec(q.values.x_axis),R=exact(q.values.radius),delta=subtract(C,O);
    const h=dot(A,delta);
    const zero=x=>x.every(x=>x===0n);
    assert(dot(Q,Q)===U*U&&dot(W,W)===U*U&&dot(Q,W)===0n&&zero(cross(Q,A))&&zero(cross(delta,A))&&R>0n);
    const fit=[0,cpts.length-1].map(i=>({i,axial:axial[i]===h,radial:radial[i]===R*U,
       axialDeltaSquared:(axial[i]-h)*(axial[i]-h),radialDeltaSquared:(radial[i]-R*U)*(radial[i]-R*U)}));
    const winding=sign(dot(Q,A))*sense(q.values.sense)*sense(a.values.sense)*sense(s.values.sense)*sense(f.values.sense);
    function powerDelta(x){
       let z=x,e=-4296; if(!z)return {zero:true};
       while(z%2n===0n){z/=2n;e++;}
       return {n:z.toString(),exp:e};
    }
    const reduce=(n,d,exp)=>{
       if(!n)return {zero:true};
       assert(d>0n);
       const sg=sign(n);if(n<0n)n=-n;
       let a=n,b=d;while(b){const t=a%b;a=b;b=t;}n/=a;d/=a;
       while(n%2n===0n){n/=2n;exp++;}
       while(d%2n===0n){d/=2n;exp--;}
       return {sign:sg,n:n.toString(),d:d.toString(),exp};
    };
    const profileRadiusMiss=(h<axial[0]&&h>axial.at(-1)&&R*U===radial[0])?{
       axialDistanceFromT0Metres:reduce(axial[0]-h,1n,-2148),
       ringRadiusMinusNativeProfileIntervalMetres:[ratio[0],ratio.at(-1)].map(([n,d])=>reduce((axial[0]-h)*n,d,-2148))
    }:null;
    let peerIdentity=false,peerCone=null;
    if(p?.name==='PLANE'){
       const axis=vec(p.values.normal),origin=vec(p.values.pvec);
       peerIdentity=!zero(axis)&&zero(cross(axis,A))&&dot(axis,subtract(C,origin))===0n;
    }
    if(p?.name==='CONE'){
       const w=p.values,d=vec(w.axis),o0=vec(w.pvec),S=exact(w.sin_half_angle),K=exact(w.cos_half_angle),r0=exact(w.radius);
       const X=(R-r0)*K,Y=dot(d,subtract(C,o0))*S;
       peerIdentity=!zero(d)&&zero(cross(d,A))&&zero(cross(subtract(C,o0),d))&&
          K>0n&&sign(X)===sign(Y)&&X*X*dot(d,d)===Y*Y;
       assert(K>0n&&dot(d,d)>0n);
       peerCone={lhsSign:sign(X),rhsSign:sign(Y),
         differenceOfSquaredEquationSidesMetres2:reduce(X*X*dot(d,d)-Y*Y,K*K*dot(d,d),-2148)};
    }
    // Exact axial uniqueness: any ring at a native terminal height can only meet
    // that single terminal cross-section of this strictly monotone profile.
    rings.push({edge:dl.coedges[0].edge,rawEdge:e.index,fin:a.index,peer:o.index,peerFace:other.index,peerSurface:p?.name,
      loop:ptr,winding,peerIdentity,unitRingNormalAndFrame:true,coaxialRingCentre:true,uniformRadialDifferenceAtRingLevel:true,profileRadiusMiss,peerCone,matches:fit.map(t=>({endpoint:t.i,axial:t.axial,radial:t.radial,
          radialSquaredMetres:powerDelta(t.radialDeltaSquared),axialSquaredMetres:powerDelta(t.axialDeltaSquared)})),
      inAxialDomain:h>=(axisSign===1?axial[0]:axial.at(-1))&&h<=(axisSign===1?axial.at(-1):axial[0]),
      levelOrder:sign(h-axial[0]),endOrder:sign(h-axial.at(-1))});
    ptr=l.values.next;
 }
 assert(!ptr&&rings.length===2);
 assert(rings[0].endOrder===0&&rings[0].winding===1&&rings[1].winding===-1&&rings[1].profileRadiusMiss);
 assert(rings[0].matches.at(-1).axial&&rings[0].matches.at(-1).radial&&rings[0].peerIdentity&&!rings[1].peerIdentity);
 return {face:f.index,source:s.index,body:body.index,profile:c.index,rawProfileDegree:z.degree,
     polynomialWeights:'implicit unit',domain:[knots[0],knots.at(-1)],expandedKnotCount:mult.reduce((a,b)=>a+b),
     meridianProjectedAxialStrictMonotone:axisSign,meridianProjectedRadialStrictMonotone:radialSign,strictlyPositiveRadialControlHull:true,
     profileSense:c.values.sense,surfaceSense:s.values.sense,faceSense:f.values.sense,
     literalPoleRecordsAbsent:s.values.start.every(x=>x===null)&&s.values.end.every(x=>x===null)&&
       s.values.start_param===null&&s.values.end_param===null,
     rawBodyProof:bodyProof,rings};
}
for(const name of fs.readdirSync(NET,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(NET,name)),h=hash(raw),q=proof.get(h);
 if(h!==H||!q)continue;proof.delete(h);assert(q.sel.selected===0&&q.code===10000);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E]=maps(P,N);
 out.push({h,group:'net',code:q.code,config:q.sel.selected,...rawRead(M,P,N,F,E)});
}
assert(out.length===1);
console.log(JSON.stringify(out));
