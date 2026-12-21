const accepted=new Set(JSON.parse(fs.readFileSync(S+'/EXP2026/inventory.json')).solids.map(x=>x.fileSHA256));
const counts={},cases=[];
const bytes=Buffer.alloc(8),scale=1n<<1074n,mask=(1n<<52n)-1n;
function dyadic(x){
 assert(Number.isFinite(x));
 bytes.writeDoubleLE(x);
 const bits=bytes.readBigUInt64LE(),e=Number((bits>>52n)&2047n),m=bits&mask;
 const n=e?((1n<<52n)|m)<<BigInt(e-1):m;
 return bits>>63n?-n:n;
}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n), nz=a=>a.some(x=>x!==0n);
function rank(pts){
 const p=pts[0];
 let d,q;
 for(const a of pts.slice(1)){
   const t=a.slice(0,3).map((x,i)=>x*p[3]-p[i]*a[3]);
   if(!nz(t))continue;
   if(!d){d=t;continue;}
   if(!q){const k=cross(t,d);if(nz(k))q=k;continue;}
   if(dot(q,t))return [3,null];
 }
 return [q?2:d?1:0,q];
}
function controls(surface,N){
 const nr=N.get(surface.values.nurbs),d=N.get(surface.values.data);
 if(nr?.name!=='NURBS_SURF'||d?.name!=='SURFACE_DATA')return null;
 const v=nr.values,vr=N.get(v.bspline_vertices);
 if(vr?.name!=='BSPLINE_VERTICES'||![3,4].includes(v.vertex_dim)||v.vertex_dim!==(v.rational?4:3))return null;
 const flat=vr.values.vertices;
 if(flat?.length!==vr.length||flat.length!==v.vertex_dim*v.n_u_vertices*v.n_v_vertices||!flat.every(Number.isFinite))return null;
 const axes=[];
 for(const j of ['u','v']){
  const k=N.get(v[j+'_knots']),m=N.get(v[j+'_knot_mult']),z=v['n_'+j+'_knots'],n=v['n_'+j+'_vertices'],p=v[j+'_degree'];
  if(k?.name!=='KNOT_SET'||m?.name!=='KNOT_MULT'||!Number.isInteger(n)||!Number.isInteger(p)||!(0<p&&p<n&&z>1))return null;
  const ka=k.values.knots,ma=m.values.mult;
  if(!ka||!ma||ka.length!==ma.length||ka.length<z||
     !ka.slice(z).every(x=>x===0||x===null)||!ma.slice(z).every(x=>x===0))return null;
  const K=ka.slice(0,z),M=ma.slice(0,z);
  if(!K.every((x,i)=>Number.isFinite(x)&&(!i||x>K[i-1]))||
     !M.every(x=>Number.isInteger(x)&&x>=1&&x<=p+1)||M.reduce((a,b)=>a+b,0)!==n+p+1)return null;
  const full=K.flatMap((x,i)=>Array(M[i]).fill(x));
  const occupied=[];for(let a=p;a<n;a++){if(full[a]<full[a+1])occupied.push(a);}
  axes.push({p,n,occupied,clamped:!v[j+'_periodic']&&M[0]===p+1&&M.at(-1)===p+1,tail:ka.length-z});
 }
 const pts=[];
 for(let i=0;i<flat.length;i+=v.vertex_dim){
  const p=flat.slice(i,i+v.vertex_dim).map(dyadic);
  if(p.length===3)p.push(scale);
  if(p[3]<=0n)return null;
  pts.push(p);
 }
 return {nr,d,p:pts,rat:v.rational,axes};
}
function main(){
  for(const [mode,root] of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
   if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
   const raw=fs.readFileSync(path.join(root,f)),h=hash(raw),q=proof.get(h);
   if(!q||q.group!==mode)continue;
   proof.delete(h);
   const M=graph(raw,q),g=M.sourceParsed,N=new Map(g.nodes.map(n=>[n.index,n])), H=new Set(g.hidden??[]);
   const c=counts[mode]??={},bump=(k,n=1)=>c[k]=(c[k]??0)+n;
   bump('graphs');
   const S=new Map();
   for(const b of g.nodes){
     if(b.name!=='BODY'||H.has(b.index)||b.values.body_type!==1)continue;
     bump('solidBodies');
     const rg=new Set(g.nodes.filter(n=>n.name==='REGION'&&n.values.body===b.index).map(n=>n.index));
     const sh=new Set(g.nodes.filter(n=>n.name==='SHELL'&&(n.values.body===b.index||rg.has(n.values.region))).map(n=>n.index));
     for(const f of g.nodes.filter(n=>n.name==='FACE'&&(sh.has(n.values.shell)||sh.has(n.values.front_shell))))S.set(f.index,b);
   }
   const plane=[];
   for(const [fid,body]of S){
    const f=N.get(fid),s=N.get(f.values.surface);
    if(s?.name==='PLANE')plane.push([f,s,body]);
   }
   for(const [fid,body]of S){
    const f=N.get(fid),s=N.get(f.values.surface);
    if(s?.name!=='B_SURFACE')continue;
    bump('splineFaceUses');
    if(N.get(s.values.owner)?.name!=='FACE'||N.get(N.get(s.values.owner).values.surface)?.index!==s.index){
      bump('ownerRefused');continue;
    }
    const ctl=controls(s,N);
    if(!ctl){bump('arrayRefused');continue;}
    const [k,n]=rank(ctl.p);bump('rank'+k);
    const [u,v]=ctl.axes;
    if(u.tail||v.tail)bump('tailAxesFaceUses');
    if(u.clamped&&v.clamped){
      bump('ordinaryBothClamped');
      for(const ui of u.occupied)for(const vi of v.occupied){
        const local=[];
        for(let a=ui-u.p;a<=ui;a++)
         for(let b=vi-v.p;b<=vi;b++)local.push(ctl.p[a*v.n+b]);
        const [r,A]=rank(local);bump('cellRank'+r);
        if(r!==2)continue;
        const peers=plane.filter(([x,y,b])=>body.index===b.index&&nz(y.values.normal.map(dyadic))&&
           local.every(p=>dot(y.values.normal.map(dyadic),p.slice(0,3))*scale===
                          p[3]*dot(y.values.normal.map(dyadic),y.values.pvec.map(dyadic)))).map(x=>x[0].index);

      }
    }
    if(!(u.clamped&&v.clamped)){
      const t=ctl.nr.values;
      cases.push({h,mode,code:q.code,cfg:q.sel.selected,body:body.index,face:fid,node:s.index,nurbs:ctl.nr.index,rational:ctl.rat,
        axes:[{periodic:t.u_periodic,closed:t.u_closed,degree:u.p,n:u.n},{periodic:t.v_periodic,closed:t.v_closed,degree:v.p,n:v.n}]});
    }
    if(k!==2)continue;
    const exact=[], parallel=[];
    for(const [other,a,own] of plane){
      if(own.index!==body.index)continue;
      const n0=a.values.normal.map(dyadic),o=a.values.pvec.map(dyadic);
      if(!nz(n0)||nz(cross(n0,n)))continue;
      parallel.push(other.index);
      if(ctl.p.every(p=>dot(n0,p.slice(0,3))*scale===p[3]*dot(n0,o)))exact.push(other.index);
    }
    const nFaces=[...S.values()].filter(b=>b.index===body.index).length;
    cases.push({h,mode,code:q.code,cfg:q.sel.selected,body:body.index,face:fid,node:s.index,nurbs:ctl.nr.index,
      otherPlaneFaces:parallel,exactOtherPlaneFaces:exact,rational:ctl.rat,nFaces,alreadyInventoried:accepted.has(h)});
   }
 }
}
main();assert.equal(proof.size,0);
console.log(JSON.stringify({counts,cases:cases.sort((a,b)=>a.h.localeCompare(b.h)||a.face-b.face)}));
