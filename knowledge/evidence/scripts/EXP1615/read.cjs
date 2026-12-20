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
function affine(points){
 const O=points[0];let a=null,b=null,n=null,c=null;
 for(let i=1;i<points.length;i++){
    const X=points[i], d=X.a.map((x,k)=>x*O.w-O.a[k]*X.w);
    if(!a){if(!zero(d))a={i,d};continue;}
    if(!b){const n0=cross(a.d,d);if(!zero(n0)){b={i,d};n=n0;}continue;}
    const t=dot(n,d);
    if(t){c={i,sign:sign(t)};break;}
 }
 return {rank:c?3:b?2:a?1:0,witness:[0,a?.i,b?.i,c?.i].filter(x=>x!==undefined),sign:c?.sign??null,
       normal:n,origin:O};
}
function checkOffset(M,P,N,F,E,f,old){
 const rf=F.get(f.id),s=N.get(rf?.values.surface),base=N.get(s?.values.surface),vv=s?.values;
 assert(rf.index===old.face&&rf?.name==='FACE'&&s?.name==='OFFSET_SURF'&&f.surface.type==='offset'&&old.chain.length===1&&
        old.body===f.body&&s.index===old.chain[0].index&&base?.name===old.basisType&&base?.values.sense===old.basisSense);
 assert(vv.sense===base.values.sense&&vv.offset!==null&&Number.isFinite(vv.offset)&&vv.offset!==0);
 const basis=base.name==='SWEPT_SURF'?N.get(base.values.section):base;
 const q=controls(N,basis);
 const meta=base.name==='B_SURFACE'?N.get(base.values.data):N.get(basis?.values.data);
 const hints={data:meta?.name??null,analytic:N.get(meta?.values.analytic_form)?.name??null,
              swept:N.get(meta?.values.swept_form)?.name??null,spun:N.get(meta?.values.spun_form)?.name??null};
 let scope={face:f.id,rawFace:rf.index,basis:base.name,basisNode:base.values.node_id,sourceSense:vv.sense,faceSense:rf.values.sense,
            trueOffset:vv.true_offset,offsetSign:sign(vv.offset),check:vv.check,hints};
 if(!q)return {...scope,status:'unsupported literal control carrier',section:basis?.name??null};
 const rank=affine(q.points);
 let dirParallel=null;
 if(base.name==='SWEPT_SURF'){
    if(!base.values.sweep.every(Number.isFinite)||vec(base.values.sweep).every(x=>!x)){
        return {...scope,status:'invalid sweep word',section:basis.name};
    }
    const d=vec(base.values.sweep);
    dirParallel=rank.normal?dot(rank.normal,d)===0n:null;
    // Avoid rounding a non-integral product in the synthetic translated homogeneous row.
    const extended=q.points.map(x=>({a:x.a.map(y=>y*fixed),w:x.w*fixed}));
    extended.push({a:rank.origin.a.map((x,i)=>x*fixed+d[i]*rank.origin.w),w:rank.origin.w*fixed});
    const total=affine(extended);
    scope={...scope,section:basis.name,sectionRank:rank.rank,sweepInSectionPlane:dirParallel};
    scope.rank=total.rank;scope.witness=total.witness.map(i=>i===q.points.length?'translated section origin':i);scope.sign=total.sign;
 }else{scope.rank=rank.rank;scope.witness=rank.witness;scope.sign=rank.sign;}
 const endpoints={};
 for(const l of f.loops)for(const co of l.coedges){
    const e=E.get(co.edge),raw=N.get(e?.values.curve);
    const name=raw?.name??'FIN-only';endpoints[name]=(endpoints[name]??0)+1;
 }
 const exactCylinderExcluded=scope.rank===3&&!q.rational&&q.weightPositive&&q.domains.every(d=>d.continuousInterior&&!d.periodic);
 return {...scope,exactCylinderExcluded,controls:q.points.length,rational:q.rational,weightPositive:q.weightPositive,domains:q.domains,
     finiteOwnedCarrierTypes:endpoints,
     status:scope.rank===3?(q.weightPositive&&q.domains.every(d=>d.clamped&&!d.periodic)?'nonplanar over full clamped basis':'nonplanar control hull, unclamped or periodic basis')
         :scope.rank===2?'exact planar basis candidate':'degenerate affine rank'};
}
const old=new Map(JSON.parse(fs.readFileSync(process.env.OFFSETS)).map(r=>[r.h,r])),out=[];
for(const [group,root] of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h),o=old.get(h);
 if(!q||!o||q.group!==group)continue;old.delete(h);
 assert(o.group===group&&o.code===q.code&&o.config===q.sel.selected);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E]=maps(P,N);
 const fs0=M.faces.filter(f=>f.surface.type==='offset');
 assert(fs0.length===o.faces.length);
 out.push({h,group,code:q.code,config:q.sel.selected,faces:fs0.map(f=>checkOffset(M,P,N,F,E,f,o.faces.find(x=>x.face===F.get(f.id).index)))});
}
assert(old.size===0&&out.reduce((n,r)=>n+r.faces.length,0)===70);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
