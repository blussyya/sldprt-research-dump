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
function sameSet(a,b){
 return a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(x=>b.includes(x));
}
function chain(N,start,type,next,prev,guard){
 const out=[],seen=new Set();
 for(let k=start,last=0;k;){
   const a=N.get(k);
   if(a?.name!==type||seen.has(k)||a.values[prev]!==last||!guard(a))return null;
   seen.add(k);out.push(k);last=k;k=a.values[next];
 }
 return out;
}
function certify(M,P,N,F,E,bands,cones){
 const bad=(status,face=null)=>({status,face});
 const hidden=new Set(P.hidden??[]);
 const body=P.nodes.filter(x=>x.name==='BODY'&&!hidden.has(x.index));
 if(body.length!==1||M.bodies.length!==1||body[0].values.body_type!==1||M.bodies[0].type!=='solid'||
    body[0].values.highest_node_id!==M.bodies[0].id)return bad('not one selected raw solid BODY');
 const B=body[0],k=B.index;
 const rs=chain(N,B.values.region,'REGION','next','previous',a=>a.values.body===k);
 if(rs?.length!==2||!sameSet(rs,P.nodes.filter(x=>x.name==='REGION'&&x.values.body===k).map(x=>x.index)))
      return bad('not exactly two complete BODY regions');
 const [solid,empty]=['S','V'].map(c=>rs.map(x=>N.get(x)).find(n=>n.values.type===c));
 if(!solid||!empty)return bad('not a solid with one void region');
 const sh=N.get(solid.values.shell),vo=N.get(empty.values.shell);
 if(sh?.name!=='SHELL'||vo?.name!=='SHELL'||sh.values.next||vo.values.next||
    sh.values.region!==solid.index||vo.values.region!==empty.index||
    sh.values.body!==k||![0,k].includes(vo.values.body)||B.values.shell!==sh.index||
    sh.values.front_face||vo.values.face||sh.values.edge||vo.values.edge||sh.values.vertex||vo.values.vertex)
      return bad('native solid/void shell binding');
 const mr=M.bodies[0].regions;
 if(mr.length!==2||!mr.some(x=>x.type==='solid'&&x.shells.length===1&&x.shells[0].index===sh.index&&!x.shells[0].reversed.length)||
    !mr.some(x=>x.type==='void'&&x.shells.length===1&&x.shells[0].index===vo.index&&!x.shells[0].faces.length))
      return bad('reader solid/void orientation mismatch');
 const a0=M.faces.map(f=>F.get(f.id).index);
 const sb=chain(N,sh.values.face,'FACE','next','previous',x=>x.values.shell===sh.index&&x.values.front_shell===vo.index);
 const sv=chain(N,vo.values.front_face,'FACE','next_front','previous_front',x=>x.values.shell===sh.index&&x.values.front_shell===vo.index);
 if(!sb||!sv||!sameSet(sb,a0)||!sameSet(sv,a0)||!M.faces.every(x=>x.body===k))
      return bad('raw solid and reversed void do not share all faces');
 if(M.vertices.size||B.values.vertex||P.nodes.some(x=>x.name==='VERTEX'&&x.values.owner===k))
      return bad('native vertex or seam needs separate proof');
 if([...M.edges.values()].some(e=>e.tolerant||e.curve.type!=='circle'||e.v!==null||e.pcurves.length))
      return bad('not exactly the required direct vertexless ring edges');
 const ro=chain(N,B.values.edge,'EDGE','next','previous',e=>e.values.owner===k);
 if(!ro||!sameSet(ro,[...M.edges.keys()].map(k=>E.get(k)?.index))||
    !sameSet(ro,P.nodes.filter(x=>x.name==='EDGE'&&x.values.owner===k).map(x=>x.index)))
      return bad('BODY edge chain differs from selected rings');
 const first=M.faces.find(x=>x.surface.type==='torus');
 const t0=N.get(F.get(first.id).values.surface);
 const A=vec(t0.values.axis),C=vec(t0.values.centre),AA=dot(A,A);
 if(!AA)return bad('zero reference axis');
 const segments=[],uses=new Map(),axes=[],point=new Map(),rawFins=new Set(),rawLoops=new Set();
 const id=(z,r)=>`${z}:${r}`,pack=(z,r)=>{const k=id(z,r);point.set(k,[z,r]);return k;};
 for(const f of M.faces){
    const raw=F.get(f.id),s=N.get(raw.values.surface), v=s.values;
    const d=vec(s.name==='PLANE'?v.normal:v.axis), o=vec(s.name==='TORUS'?v.centre:v.pvec);
    if(zero(A)||zero(d)||!zero(cross(A,d)))return bad('not on common axis or its normal',f.id);
    if(s.name!=='PLANE'&&!zero(cross(subtract(o,C),A)))return bad('noncoaxial wall',f.id);
    const fs=sense(v.sense)*sense(raw.values.sense),sg=sign(dot(d,A))*fs;
    if(s.name==='CYLINDER'||s.name==='CONE'){
      const band=(s.name==='CYLINDER'?bands:cones)?.rows.find(x=>x.face===f.id);
      if(band?.status!==(s.name==='CYLINDER'?'strict exact annular band':'strict exact conical band')||
         band.rings.some(x=>x.hasNativeSeamVertex))return bad('non-torus band refused',f.id);
    }
    const pts=[],ws=[],ringIDs=[],peerKinds=[];
    let arc=null;
    let ptr=raw.values.loop;
    for(const dl of f.loops){
        const l=N.get(ptr), e=E.get(dl.coedges[0].edge), fin=N.get(l?.values.fin), cr=N.get(e?.values.curve), ot=N.get(fin?.values.other);
        if(l?.name!=='LOOP'||l.values.face!==raw.index||rawLoops.has(ptr)|| fin?.name!=='FIN'||rawFins.has(fin.index)||
           fin.values.forward!==fin.index||fin.values.backward!==fin.index||fin.values.loop!==ptr||
           fin.values.edge!==e.index||fin.values.curve||fin.values.vertex||ot?.name!=='FIN'||
           ot.values.other!==fin.index||ot.values.edge!==e.index||ot.values.vertex||ot.values.curve||
           sense(fin.values.sense)!==-sense(ot.values.sense)||
           e.values.fin!==(fin.values.sense==='+'?fin.index:ot.index)||
           dl.coedges[0].sense!==(fin.values.sense==='+')||cr?.name!=='CIRCLE')return bad('raw ring/FIN mismatch',f.id);
        rawFins.add(fin.index);rawLoops.add(ptr);ptr=l.values.next;
        const rr=cr.values,r=exact(rr.radius),p=vec(rr.centre),n=vec(rr.normal),x=vec(rr.x_axis);
        if(r<=0n||zero(n)||zero(x)||dot(n,x)!==0n||!zero(cross(n,A))||!zero(cross(subtract(p,C),A))||
           (s.name==='PLANE'&&dot(d,subtract(p,o))!==0n))return bad('ring not exactly placed',f.id);
        const z=dot(subtract(p,C),A),pk=pack(z,r);
        ringIDs.push(e.values.node_id);
        const otherFace=N.get(N.get(ot.values.loop)?.values.face);
        peerKinds.push(N.get(otherFace?.values.surface)?.name??null);
        pts.push(pk);ws.push(sign(dot(n,A))*sense(rr.sense)*sense(fin.values.sense));
        if(!uses.has(e.index))uses.set(e.index,[]);
        uses.get(e.index).push([fin.index,ot.index,pk,f.id]);
    }
    if(ptr)return bad('extra raw loop',f.id);
    if(s.name==='TORUS'){
        const major=exact(v.major_radius),minor=exact(v.minor_radius),z0=dot(subtract(o,C),A);
        if(major<=minor||minor<=0n||zero(vec(v.x_axis))||dot(vec(v.x_axis),d)!==0n||pts.length!==2)
            return bad('not a positive nonsingular torus frame with two rings',f.id);
        const roots=pts.map(k=>point.get(k)).map(([z,r])=>[z-z0,r-major]);
        const tests=roots.map(([z,r])=>z*z+r*r*AA===minor*minor*AA);
        if(tests.includes(false)){
            const sq=roots.map(([z,r])=>{
                let nu=z*z+r*r*AA-minor*minor*AA,de=AA,exp=-2148;
                if(!nu)return {sign:0};
                const sg=sign(nu);
                if(nu<0n)nu=-nu;
                let a=nu,b=de;while(b){const c=a%b;a=b;b=c;}nu/=a;de/=a;
                while(nu%2n===0n){nu/=2n;exp++;}
                while(de%2n===0n){de/=2n;exp--;}
                return {sign:sg,n:nu.toString(),d:de.toString(),exp};
            });
            return {...bad('ring fails exact native torus radial and axial equation',f.id),rings:ringIDs,ringPass:tests,
              squaredMeridianCircleResidualsM2:sq};
        }
        assert(roots.every(([z,r])=>[r+1n,r-1n].every(t=>z*z+t*t*AA!==minor*minor*AA)));
        const tangent=roots.map(([z,r],i)=>z===0n&&r!==0n&&peerKinds[i]==='CYLINDER'||
            r===0n&&z!==0n&&peerKinds[i]==='PLANE');
        if(tangent.includes(false))return bad('not exact cylinder and plane tangent peer roles',f.id);
        if(ws[0]===-1&&ws[1]===1){pts.reverse();roots.reverse();ws.reverse();}
        if(ws[0]!==1||ws[1]!==-1)return bad('torus FINs do not select one directed band',f.id);
        const [u,w]=roots,det=u[0]*w[1]-u[1]*w[0];
        if(u.every(Boolean)||w.every(Boolean)||!pts.every(k=>point.get(k)[1]>0n))
             return bad('exact endpoints are not meridian extrema',f.id);
        const quarter=det!==0n, half=!quarter&&u[0]===-w[0]&&u[1]===-w[1]&&u[1]===0n;
        if(quarter&&sign(det)!==-fs)return bad('FINs select complementary three-quarter arc',f.id);
        if(!quarter&&!half)return bad('not a guarded radial-monotone half or quarter arc',f.id);
        const a=point.get(pts[0]),b=point.get(pts[1]), min=(x,y)=>x<y?x:y,max=(x,y)=>x>y?x:y;
        const radialSide=half?sign(u[0])*-fs:0;
        arc={quarter,radialSide,tangent, reversedBranchWouldFail:quarter&&sign(-det)!==-fs, box:[[min(a[0],b[0]),max(a[0],b[0])],
            half?[major+(radialSide<0?-minor:0n),major+(radialSide>0?minor:0n)]:
                 [min(a[1],b[1]),max(a[1],b[1])]]};
    }else if(s.name==='PLANE'){
        if(pts.length===1){const [z]=point.get(pts[0]);axes.push(pack(z,0n));pts.push(axes.at(-1));ws.push(0);}
        const rr=pts.map(k=>point.get(k)[1]);
        if(sg*sign(rr[1]-rr[0])>=0){pts.reverse();ws.reverse();}
        if(point.get(pts[0])[0]!==point.get(pts[1])[0]||pts[0]===pts[1]||
           ws[0]!== (point.get(pts[0])[1]===0n?0:1)||ws[1]!== (point.get(pts[1])[1]===0n?0:-1))
             return bad('cap winding disagrees with directed meridian',f.id);
    }else{
        if(fs*sign(point.get(pts[1])[0]-point.get(pts[0])[0])<=0){pts.reverse();ws.reverse();}
        if(point.get(pts[0])[0]===point.get(pts[1])[0]||ws[0]!==1||ws[1]!==-1)
             return bad('wall winding disagrees with directed meridian',f.id);
    }
    segments.push({p:pts[0],q:pts[1],face:f.id,type:s.name,arc});
 }
 if(uses.size!==ro.length||rawFins.size!==2*ro.length||P.nodes.some(x=>x.name==='FIN'&&ro.includes(x.values.edge)&&!rawFins.has(x.index)))
    return bad('body ring chain has unaccounted FINs');
 if(new Set([...uses.values()].map(u=>u[0][2])).size!==uses.size)return bad('coincident distinct ring keys');
 if([...uses.values()].some(u=>u.length!==2||u[0][0]!==u[1][1]||u[1][0]!==u[0][1]||u[0][2]!==u[1][2]||u[0][3]===u[1][3]))
    return bad('ring is not shared by exactly two reciprocal FINs');
 if(axes.length){
   if(axes.length!==2||axes[0]===axes[1])return bad('not exactly two distinct disk closures');
   const ends=axes.map(k=>segments.findIndex(e=>e.q===k));
   if(ends.filter(i=>i>=0).length!==1)return bad('disk-cap directions are not opposite');
   const j=ends[0]>=0?0:1;segments.push({p:axes[j],q:axes[1-j],type:'axis',face:null});
 }
 const by=new Map(segments.map(s=>[s.p,s]));
 if(by.size!==segments.length||new Set(segments.map(s=>s.q)).size!==segments.length)
   return bad('branching meridian');
 const cycle=[];let u=segments[0].p;
 do{const s=by.get(u);if(!s||cycle.length>=segments.length)return bad('open meridian');cycle.push(s);u=s.q;}while(u!==segments[0].p);
 if(cycle.length!==segments.length)return bad('more than one meridian cycle');
 const orientation=(a,b,c)=>sign((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]));
 const between=(a,b,p)=>a.every((x,i)=>p[i]>= (x<b[i]?x:b[i])&&p[i]<= (x>b[i]?x:b[i]));
 const hits=(a,b,c,d)=>{
   const [w,x,y,z]=[orientation(a,b,c),orientation(a,b,d),orientation(c,d,a),orientation(c,d,b)];
   return (w*x<0&&y*z<0)||(!w&&between(a,b,c))||(!x&&between(a,b,d))||(!y&&between(c,d,a))||(!z&&between(c,d,b));
 };
 let arcControls=0;
 const lo=(a,b)=>a<b?a:b,hi=(a,b)=>a>b?a:b;
 for(const arc of cycle.filter(s=>s.arc))for(const other of cycle){
     if(arc===other)continue;
     const [a,b]=[point.get(other.p),point.get(other.q)];
     const box=other.arc?.box??a.map((x,i)=>[lo(x,b[i]),hi(x,b[i])]);
     const clip=box.map((x,i)=>[hi(x[0],arc.arc.box[i][0]),lo(x[1],arc.arc.box[i][1])]);
     if(clip.some(x=>x[0]>x[1])){arcControls++;continue;}
     const shared=[arc.p,arc.q].find(k=>k===other.p||k===other.q);
     // If a rectangle overlap is a horizontal or vertical line, the circular arc
     // meets it only at its extreme endpoint, unless it is not on the arc box boundary.
     if(shared){
        const xyz=point.get(shared);
        const fixed=clip.findIndex((x,i)=>x[0]===x[1]&&x[0]===xyz[i]&&
               arc.arc.box[i].includes(x[0])&&(!other.arc||other.arc.box[i].includes(x[0])));
        if(fixed>=0){
          const additional=[arc.p,arc.q].filter(k=>k!==shared&&point.get(k)[fixed]===xyz[fixed]);
          if(additional.every(k=>{const z=point.get(k)[1-fixed];return z<clip[1-fixed][0]||z>clip[1-fixed][1];})){
             arcControls++;continue;
          }
        }
     }
     return {...bad('torus arc enclosure not separated from another meridian segment',arc.face),other:other.face};
 }
 let area=0n,nonadjacent=0;
 for(let i=0;i<cycle.length;i++){
   const {p,q}=cycle[i], a=point.get(p),b=point.get(q);area+=a[0]*b[1]-a[1]*b[0];
   for(let j=i+1;j<cycle.length;j++){
      const other=cycle[j],c=point.get(other.p),d=point.get(other.q);
      if(cycle[i].q===other.p||other.q===cycle[i].p){
         const [start,joint,end]=cycle[i].q===other.p?[a,b,d]:[c,d,b];
         if(!orientation(start,joint,end)&&(between(start,joint,end)||between(joint,end,start)))return bad('adjacent edges overlap');
      }else{
         nonadjacent++;if(hits(a,b,c,d))return bad('nonadjacent meridian intersection');
      }
   }
 }
 if(area>=0n)return bad('meridian not clockwise');
 return {status:'exact bounded torus whole shell',body:B.index,solidRegion:solid.index,voidRegion:empty.index,
         solidShell:sh.index,voidShell:vo.index,bodyEdgeChain:ro,solidFaceChain:sb,voidReversedFaceChain:sv,
         meridian:cycle.map(({type,face})=>({type,face})),ringCount:uses.size,
         nonadjacentTests:nonadjacent,clockwise:true,reversedOrderWouldFail:-area>0n,
         arcControls,torusArcs:cycle.filter(s=>s.arc).map(s=>({face:s.face,quarter:s.arc.quarter,radialSide:s.arc.radialSide,guardedTangentPeerRoles:s.arc.tangent,reversedBranchWouldFail:s.arc.reversedBranchWouldFail})),
         exactMeridianDigest:hash(Buffer.from(JSON.stringify(cycle.map(s=>[s.p,s.q]))))};
}const get=k=>new Map(JSON.parse(fs.readFileSync(process.env[k])).map(x=>[x.h,x]));
const cyl=get('CYLS'), cone=get('CONES'), out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;proof.delete(h);
 if(q.native.bodies!==1)continue;
 const M=graph(raw,q);
 if(!M.faces.some(f=>f.surface.type==='torus')||M.faces.some(f=>!['plane','cone','cylinder','torus'].includes(f.surface.type)))continue;
 const base={h,group,config:q.sel.selected,code:q.code,faceCount:M.faces.length};
 if(M.faces.some(f=>!f.loops.length)){out.push({...base,status:'untrimmed native face outside scope'});continue;}
 if(M.faces.some(f=>f.loops.some(l=>l.coedges.length!==1||M.edges.get(l.coedges[0].edge)?.curve.type!=='circle'))){
   out.push({...base,status:'not all loops are single native circle carriers'});continue;
 }
 if(cyl.has(h))assert(cyl.get(h).config===q.sel.selected);
 if(cone.has(h))assert(cone.get(h).config===q.sel.selected);
 const P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E]=maps(P,N);
 out.push({...base,...certify(M,P,N,F,E,cyl.get(h),cone.get(h))});
}
assert(!proof.size&&out.length===89);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
