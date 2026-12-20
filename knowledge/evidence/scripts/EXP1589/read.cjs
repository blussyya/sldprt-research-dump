{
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
const norm=a=>dot(a,a);
const State=['null sentinel','omitted','zero','positive','negative','nonfinite'];
function val(n,k){
 if(!Object.hasOwn(n.values,k))return 'omitted';
 const v=n.values[k];
 return v===null?'null sentinel':!Number.isFinite(v)?'nonfinite':v===0?'zero':v>0?'positive':'negative';
}
function add(o,k){o[k]=(o[k]??0)+1;}
function diff(p,d,e){return norm(cross(subtract(p,e),d));}
const records=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 const M=graph(raw,q), p=M.sourceParsed,N=new Map(p.nodes.map(x=>[x.index,x])),[F,E,V]=maps(p,N);
 const hidden=new Set(p.hidden??[]), owners=new Set();let ambiguousBodies=0;
 for(const b of M.bodies.filter(b=>b.type==='solid')){
    const a=p.nodes.filter(x=>x.name==='BODY'&&!hidden.has(x.index)&&x.values.highest_node_id===b.id&&x.values.body_type===1);
    const shells=new Set(b.regions.flatMap(r=>r.shells.map(s=>s.index)));
    const match=a.filter(x=>shells.has(x.values.shell));
    const y=match.length===1?match:a;
    if(y.length!==1){ambiguousBodies++;continue;}owners.add(y[0].index);
 }
 const ownerFace=f=>N.get(f?.values.shell)?.values.body||N.get(f?.values.front_shell)?.values.body;
 const S={};
 for(const [r,k] of [['BODY','res_linear'],['EDGE','tolerance'],['FACE','tolerance'],['VERTEX','tolerance']]){
    S[r]=Object.fromEntries(State.map(x=>[x,0]));
    for(const n of p.nodes.filter(x=>x.name===r&&owners.has(r==='BODY'?x.index:r==='FACE'?ownerFace(x):x.values.owner))){
        const f=val(n,k);add(S[r],f);
    }
 }
 const refusals={},comparison={}, witnesses={}, endpoints={exact:0,off:0},control={zeroDirection:0};
 for(const [id,e]of M.edges){
   const a=E.get(id),c=N.get(a?.values.curve),bd=N.get(a?.values.owner);
   if(!owners.has(bd?.index)||c?.name!=='LINE')continue;
   const o=N.get(a.values.fin),u=N.get(o?.values.other);
   if(!e.v||e.v.length!==2||e.v[0]===e.v[1]||o?.name!=='FIN'||u?.name!=='FIN'||o.values.edge!==a.index||
      u.values.edge!==a.index||u.values.other!==o.index||o.values.sense!=='+'||u.values.sense!=='-'||
      o.values.curve||u.values.curve){add(refusals,'unbound or auxiliary FIN');continue;}
   const [v,w]=[N.get(o.values.vertex),N.get(u.values.vertex)];
   if(![v,w].every(x=>x?.name==='VERTEX'&&x.values.owner===bd.index)||
       !sameRawPair([v.index,w.index],e.v.map(k=>V.get(k)?.index))){
       add(refusals,'unbound endpoint pair');continue;
   }
   const faces=[o,u].map(f=>{const l=N.get(f.values.loop);return l?.name==='LOOP'?N.get(l.values.face):null;});
   if(faces.some(f=>f?.name!=='FACE'||ownerFace(f)!==bd.index)){add(refusals,'unbound incident face');continue;}
   const vertices=[v,w],pts=vertices.map(x=>N.get(x.values.point));
   if(!pts.every(x=>x?.name==='POINT'&&x.values.pvec.every(Number.isFinite))||
      !c.values.pvec.every(Number.isFinite)||!c.values.direction.every(Number.isFinite)){
      add(refusals,'unbound literal POINT or LINE');continue;
   }
   const d=vec(c.values.direction),origin=vec(c.values.pvec),dd=norm(d);
   if(!dd){add(refusals,'zero LINE direction');continue;}
   for(const [i,p] of pts.entries()){
      const numerator=diff(vec(p.values.pvec),d,origin);
      endpoints[numerator?'off':'exact']++;
      const roles=[['vertex',vertices[i],'tolerance'],['edge',a,'tolerance'],
        ['positive FIN face',faces[0],'tolerance'],['negative FIN face',faces[1],'tolerance'],['body',bd,'res_linear']];
      for(const [role,n,k] of roles){
          const st=val(n,k);let outcome=st;
          if(st==='positive'){
              const w=exact(n.values[k]), denom=w*w*dd;
              outcome=numerator===denom?'equals positive word':numerator>denom?'above positive word':numerator===0n?'exact with positive word':'below positive word';
              if(numerator){
                  const key=role+': '+outcome, rank=hash(Buffer.from(JSON.stringify([h,a.index,vertices[i].index,n.index,key])));
                  if(!witnesses[key]||rank<witnesses[key].rank)witnesses[key]={rank,edge:id,vertex:vertices[i].values.node_id,
                    node:n.index,wordMetres:n.values[k],
                    comparison:outcome,
                    distanceOverWordApprox:Math.sqrt(Number((numerator<<100n)/denom)*2**-100)};
              }
          }
          add(comparison[role]??={},outcome);
      }
   }
 }
 records.push({h,group,config:q.sel.selected,code:q.code,solidBodies:owners.size,ambiguousBodies,states:S,refusals,endpoints,comparison,witnesses});
}
function sameRawPair(a,b){return a.length===b.length&&a.every(x=>b.includes(x));}
assert(proof.size===0&&records.length===1214);
console.log(JSON.stringify(records.sort((a,b)=>a.h.localeCompare(b.h))));
}
