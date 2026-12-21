const good=v=>Array.isArray(v)&&v.length===3&&v.every(x=>Number.isFinite(x)&&Math.abs(x)<Number.MAX_VALUE);
function faceLoops(face,N){
 let id=face.values.loop;
 const seen=new Set();
 while(id&&!seen.has(id)){
    const l=N.get(id);
    if(l?.name!=='LOOP'||l.values.face!==face.index)return null;
    seen.add(id);id=l.values.next;
 }
 return id===0&&seen.size?seen:null;
}
function orderFor(l,N,fid){
 if(l?.name!=='LOOP'||l.values.face!==fid)return null;
 let id=l.values.fin;
 const out=new Set();
 while(id&&!out.has(id)){
  const f=N.get(id),n=N.get(f?.values.forward),b=N.get(f?.values.backward);
  if(f?.name!=='FIN'||f.values.loop!==l.index||n?.name!=='FIN'||b?.name!=='FIN'||
     n.values.loop!==l.index||b.values.loop!==l.index||n.values.backward!==id||b.values.forward!==id)return null;
  out.add(id);id=n.index;
 }
 return id===l.values.fin&&out.size?out:null;
}
const plus=(a,b)=>[a[0]+b[0],a[1]+b[1]];
const sq=([l,h])=>[l<=0n&&h>=0n?0n:l*l<h*h?l*l:h*h,l*l>h*h?l*l:h*h];
const inorm=a=>a.reduce((z,w)=>plus(z,sq(w)),[0n,0n]);
function radialBox(p,o,d,r){
  const v=p.map((w,i)=>subtractInterval(w,o[i]));
  const x=[[1,2],[2,0],[0,1]].map(([i,j])=>subtractInterval(mul(v[i],d[j]),mul(v[j],d[i])));
  return subtractInterval(inorm(x),mul(sq(r),inorm(d)));
}
function example(point,origin,axis,radius){
  const [a,b]=radialBox(point.map(cell),origin.map(cell),axis.map(cell),cell(radius));
  return a>0n?1:b<0n?-1:0;
}
assert.deepEqual([example([5,4,7],[3,4,0],[0,0,2],2),
    example([6,4,7],[3,4,0],[0,0,2],2),example([4,4,7],[3,4,0],[0,0,2],2)],[0,1,-1]);
const records=[];
const expectedFiles=proof.size;
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(x=>[x.index,x])),[F,E,V]=maps(p,N);
 const hidden=new Set(p.hidden??[]),owners=new Set();let ambiguousBodies=0;
 for(const b of M.bodies.filter(b=>b.type==='solid')){
    const a=p.nodes.filter(x=>x.name==='BODY'&&!hidden.has(x.index)&&x.values.highest_node_id===b.id&&x.values.body_type===1);
    const shells=new Set(b.regions.flatMap(r=>r.shells.map(s=>s.index)));
    const match=a.filter(x=>shells.has(x.values.shell));
    const y=match.length===1?match:a;
    if(y.length!==1){ambiguousBodies++;continue;}
    owners.add(y[0].index);
 }
 const ownerFace=f=>N.get(f?.values.shell)?.values.body||N.get(f?.values.front_shell)?.values.body;
 const count={},distinct={},result=new Map(),loopCache=new Map(),faceCache=new Map(),tested=new Set(),surfaces=new Set(),points=new Set(),witness={};
 const digest=createHash('sha256');
 for(const [id,e]of M.edges){
   const a=E.get(id),bd=N.get(a?.values.owner);
   if(!owners.has(bd?.index))continue;
   const o=N.get(a.values.fin),u=N.get(o?.values.other);
   if(o?.name!=='FIN'||u?.name!=='FIN'||o===u||o.values.edge!==a.index||u.values.edge!==a.index||
      u.values.other!==o.index||o.values.sense!=='+'||u.values.sense!=='-'){
     add(count,'unbound reciprocal FIN pair');continue;
   }
   for(const f of [o,u]){
     assert(!tested.has(f.index));tested.add(f.index);
     const l=N.get(f.values.loop),face=N.get(l?.values.face);
     if(l?.name!=='LOOP'||face?.name!=='FACE'||ownerFace(face)!==bd.index||hidden.has(face.index)){
       add(count,'own selected LOOP or FACE unproved');continue;
     }
     if(!faceCache.has(face.index))faceCache.set(face.index,faceLoops(face,N));
     if(!faceCache.get(face.index)?.has(l.index)){add(count,'LOOP not in owned FACE chain');continue;}
     if(!loopCache.has(l.index))loopCache.set(l.index,orderFor(l,N,face.index));
     if(!loopCache.get(l.index)?.has(f.index)){add(count,'incomplete own LOOP chain');continue;}
     const carrier=N.get(face.values.surface);
     if(carrier?.name!=='CYLINDER'){add(count,'no direct literal CYLINDER');continue;}
     add(count,'candidate direct CYLINDER');
     if(carrier.values.owner!==face.index){
        add(count,carrier.values.owner?'different nonnull CYLINDER owner':'null or omitted CYLINDER owner');continue;
     }
     const vertex=N.get(f.values.vertex),pt=N.get(vertex?.values.point);
     if(vertex?.name!=='VERTEX'||vertex.values.owner!==bd.index||pt?.name!=='POINT'||
        pt.values.owner!==vertex.index||!e.v?.some(k=>V.get(k)?.index===vertex.index)){
       add(count,'own referenced POINT or reciprocal owner unproved');continue;
     }
     const P=pt.values.pvec,O=carrier.values.pvec,A=carrier.values.axis,radius=carrier.values.radius;
     if(![P,O,A].every(good)||!Number.isFinite(radius)||radius>=Number.MAX_VALUE||radius<=0||!A.some(Boolean)){
        add(count,'nonfinite extreme, zero axis or nonpositive radius');continue;
     }
     const role=pt.index+':'+carrier.index;
     add(count,f.values.curve?'checked with alternate FIN curve':'checked without alternate FIN curve');
     let r=result.get(role);
     if(!r){
        const dx=subtract(vec(P),vec(O)),axis=vec(A),rr=exact(radius);
        const num=norm(cross(dx,axis))-rr*rr*norm(axis);
        const Q=radialBox(P.map(cell),O.map(cell),A.map(cell),cell(radius));
        const effect=Q[0]>0n?1:Q[1]<0n?-1:0;
        assert(!effect||num!==0n&&sign(num)===effect);
        if(!num)assert(!effect);
        const k=!num?'literal exact control':effect?'literal mismatch excludes':'literal mismatch overlaps';
        r={k,effect};result.set(role,r);add(distinct,k);
        if(effect)add(distinct,effect>0?'excluded outside':'excluded inside');
        surfaces.add(carrier.index);points.add(pt.index);
        if(!witness[k])witness[k]=[a.index,f.index,face.index,vertex.index,pt.index,carrier.index,sign(num),effect];
     }
     add(count,r.k);
     if(r.effect)add(count,r.effect>0?'excluded outside':'excluded inside');
     digest.update(JSON.stringify([a.index,f.index,face.index,pt.index,carrier.index,r.k,r.effect])+'\n');
   }
 }
 records.push({h,group,config:q.sel.selected,code:q.code,solidBodies:owners.size,ambiguousBodies,
               count,distinct,surfaces:surfaces.size,points:points.size,witness,digest:digest.digest('hex')});
}
assert(proof.size===0&&records.length===expectedFiles);
assert(expectedFiles===1214);
console.log(JSON.stringify(records.sort((a,b)=>a.h.localeCompare(b.h))));
