const plus=(a,b)=>[a[0]+b[0],a[1]+b[1]];
const sq=([l,h])=>[l<=0n&&h>=0n?0n:l*l<h*h?l*l:h*h,l*l>h*h?l*l:h*h];
const idot=(a,b)=>a.reduce((z,w,j)=>plus(z,mul(w,b[j])),[0n,0n]);
const inorm=a=>a.reduce((z,w)=>plus(z,sq(w)),[0n,0n]);
const out=([l,u])=>l>0n?1:u<0n?-1:0;
const ivsub=(a,b)=>a.map((v,j)=>subtractInterval(v,b[j]));
const ivadd=(a,b)=>a.map((v,j)=>plus(v,b[j]));
const rank=([h,i,v])=>hash(Buffer.from(JSON.stringify([h,i,v])));
const kCtrl=([o,p,n,r])=>{
 const O=o.map(cell),P=p.map(cell),N=n.map(cell),R=cell(r),D=ivsub(P,O);
 return [out(idot(D,N)),out(subtractInterval(inorm(D),sq(R)))];
};
assert.deepEqual(kCtrl([[0,0,0],[1,0,0],[0,0,1],1]),[0,0]);
assert.deepEqual(kCtrl([[0,0,0],[adjacent(adjacent(1,true),true),0,0],[0,0,1],1]),[0,1]);
assert.deepEqual(kCtrl([[0,0,0],[1,0,1],[0,0,1],1]),[1,1]);
const nearCenter=[0,0,1], normalControl=[0,0,1];
const neighborA=[-1,0,adjacent(1,false)],neighborB=[1,0,adjacent(1,true)];
assert.deepEqual([kCtrl([nearCenter,neighborA,normalControl,1]),kCtrl([nearCenter,neighborB,normalControl,1])],[[0,0],[0,0]]);
assert.equal(out(idot(ivsub(neighborB.map(cell),neighborA.map(cell)),normalControl.map(cell))),1);
const records=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;
 proof.delete(h);
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(x=>[x.index,x])),[,E,V]=maps(p,N);
 const hidden=new Set(p.hidden??[]),owners=new Set();let ambiguousBodies=0;
 const c={},rejected={},witnesses={};
 const d=require('node:crypto').createHash('sha256');
 function witness(k,e,v,w){
   const sort=rank([h,e,v]);if(!witnesses[k]||sort<witnesses[k][0])witnesses[k]=[sort,e,v,w];
 }
 for(const b of M.bodies.filter(b=>b.type==='solid')){
   const a=p.nodes.filter(x=>x.name==='BODY'&&!hidden.has(x.index)&&x.values.highest_node_id===b.id&&x.values.body_type===1);
   const shells=new Set(b.regions.flatMap(r=>r.shells.map(s=>s.index)));
   const match=a.filter(x=>shells.has(x.values.shell)),y=match.length===1?match:a;
   if(y.length!==1){ambiguousBodies++;continue;}owners.add(y[0].index);
 }
 const ownerFace=f=>N.get(f?.values.shell)?.values.body||N.get(f?.values.front_shell)?.values.body;
 for(const [id,e]of M.edges){
   const a=E.get(id),circle=N.get(a?.values.curve),bd=N.get(a?.values.owner);
   if(!owners.has(bd?.index)||circle?.name!=='CIRCLE')continue;
   add(c,'typedDirectCandidates');
   if(circle.values.owner!==a.index){add(rejected,'CIRCLE owner not this EDGE');continue;}
   const o=N.get(a.values.fin),u=N.get(o?.values.other);
   if(!e.v||e.v.length!==2||!e.v[0]||!e.v[1]||e.v[0]===e.v[1]){add(rejected,'no two distinct stored vertices');continue;}
   if(o?.name!=='FIN'||u?.name!=='FIN'||o.values.edge!==a.index||u.values.edge!==a.index||
      u.values.other!==o.index||o.values.sense!=='+'||u.values.sense!=='-'||
      o.values.curve||u.values.curve){add(rejected,'unbound or auxiliary FIN');continue;}
   const vertices=[N.get(o.values.vertex),N.get(u.values.vertex)],vn=vertices.map(v=>v?.index);
   if(!vertices.every(x=>x?.name==='VERTEX'&&x.values.owner===bd.index)||new Set(vn).size!==2||
       !e.v.map(k=>V.get(k)?.index).every(x=>vn.includes(x))){add(rejected,'unbound endpoint pair');continue;}
   const faces=[o,u].map(f=>{const l=N.get(f.values.loop);return l?.name==='LOOP'?N.get(l.values.face):null;});
   if(faces.some(f=>f?.name!=='FACE'||ownerFace(f)!==bd.index)){add(rejected,'unbound incident FACE');continue;}
   const pts=vertices.map(x=>N.get(x.values.point));
   if(!pts.every((x,i)=>x?.name==='POINT'&&x.values.owner===vertices[i].index&&x.values.pvec?.length===3&&x.values.pvec.every(Number.isFinite))||
      pts[0].index===pts[1].index){add(rejected,'absent or aliased POINT');continue;}
   const {centre,normal,radius}=circle.values;
   if(centre?.length!==3||normal?.length!==3||!centre.every(Number.isFinite)||!normal.every(Number.isFinite)||
      !normal.some(Boolean)||!Number.isFinite(radius)||radius<=0){add(rejected,'invalid literal CIRCLE');continue;}
   add(c,'checkedEdges');
   const O=centre.map(cell),D=normal.map(cell),R=cell(radius),P=pts.map(x=>x.values.pvec.map(cell));
   const diff=ivsub(P[1],P[0]),sum=ivadd(ivsub(P[0],O),ivsub(P[1],O));
   const pair=[out(idot(diff,D)),out(idot(diff,sum))];
   const m=[];
   for(const [i,pt] of pts.entries()){
     const A=ivsub(P[i],O),delta=subtract(vec(pt.values.pvec),vec(centre)),n=vec(normal),r=exact(radius);
     const truth=[sign(dot(delta,n)),sign(norm(delta)-r*r)];
     const one=[out(idot(A,D)),out(subtractInterval(inorm(A),sq(R)))];
     assert(one.every((v,j)=>!v||v===truth[j]));
     const label=!truth.some(Boolean)?'exactEndpoint':one.some(Boolean)?'excludedEndpoint':'overlapEndpoint';
     add(c,label);
     if(truth[0])add(c,'literalPlaneMiss');
     if(truth[1])add(c,'literalRadialMiss');
     if(one[0])add(c,'planeCellExcludes');
     if(one[1])add(c,'radialCellExcludes');
     if(one[0]&&one[1])add(c,'bothCellExclude');
     if(one.some(Boolean))witness('single',a.index,vertices[i].index,[pt.index,circle.index,truth,one]);
     m.push(one);
   }
   if(pair[0])add(c,'centerCancelledPlaneExcludes');
   if(pair[1])add(c,'radiusCancelledRadialExcludes');
   if(pair.some(Boolean)){
      add(c,'pairedExclusion');
      if(m.every(x=>!x.some(Boolean))){
         add(c,'pairOnlyExclusion');witness('pairOnly',a.index,vn,[pts.map(p=>p.index),circle.index,m,pair]);
      }
   }
   d.update(JSON.stringify([a.index,circle.index,vn,pts.map(p=>p.index),m,pair])+'\n');
 }
 assert((c.typedDirectCandidates??0)===(c.checkedEdges??0)+Object.values(rejected).reduce((x,y)=>x+y,0));
 assert(2*(c.checkedEdges??0)===['exactEndpoint','excludedEndpoint','overlapEndpoint'].map(k=>c[k]??0).reduce((a,b)=>a+b,0));
 records.push({h,group,config:q.sel.selected,code:q.code,solidBodies:owners.size,ambiguousBodies,counts:c,rejected,witnesses,digest:d.digest('hex')});
}
assert(proof.size===0&&records.length===1214);
console.log(JSON.stringify(records.sort((a,b)=>a.h.localeCompare(b.h))));
