 const U=exact(1),z=[0n,0n,U];
 assert(top.regions===2&&top.shells===2&&!Object.keys(top.failures).length&&top.vertices===10&&top.edges===15&&
        top.roles.twoAttachedFINs===15&&top.vertexLinks.interiorCycle===10);
 assert(top.regionShells.length===2&&top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null));
 assert(top.faceRosters.map(([,r])=>r.map(([,n,c])=>{assert(n===c[0]&&c[1]===null);return n;}).join(',')).sort().join(';')==='0,7;7,0');
 const fr=faces.map(f=>{const all=framed(f);assert(all.length===1);return {f,s:S(f),b:all[0]};});
 const Cur=fr.filter(o=>o.s.name==='CYLINDER'),cap=fr.filter(o=>o.s.name==='PLANE'&&zero(cross(raw(o.s,'normal'),z)));
 const side=fr.filter(o=>!cap.includes(o)&&!Cur.includes(o));
 assert(Cur.length===1&&cap.length===2&&side.length===4);
 const c=Cur[0],A=raw(c.s,'axis'),X=raw(c.s,'x_axis'),CO=raw(c.s,'pvec'),[R]=raw(c.s,'radius',1);
 assert(equal(A,mul(z,-1))&&sq(X)===U*U&&dot(X,A)===0n&&signOfFace(c.f)===1&&R>0n&&CO[0]===R&&CO[1]===R);
 cap.sort((a,b)=>sign(Opos(a)-Opos(b)));
 function Opos(j){return raw(j.s,'pvec')[2];}
 const Z0=Opos(cap[0]),Z1=Opos(cap[1]);
 assert(Z1>Z0&&equal(normal(cap[0].f),mul(z,-1))&&equal(normal(cap[1].f),z));
 const vv=cap[0].b.map(j=>j.A),W=vv.reduce((m,p)=>p[0]>m?p[0]:m,0n),D=vv.reduce((m,p)=>p[1]>m?p[1]:m,0n);
 assert(W===D&&W>2n*R);
 const levels=[Z0,Z1];
 const shape=[[R,0n],[W,0n],[W,D],[0n,D],[0n,R]];
 const key=p=>shape.findIndex(y=>p[0]===y[0]&&p[1]===y[1]);
 const capProof=[],allCapEdges=new Set();
 const store=[];
 for(let i=0;i<2;i++){
   const q=cap[i],P0=raw(q.s,'pvec'),n=normal(q.f),order=q.b.map(e=>key(e.A));
   assert(q.b.length===5&&new Set(order).size===5&&order.every(x=>x>=0));
   const step=i?1:4;
   assert(order.every((x,j)=>order[(j+1)%5]===(x+step)%5));
   const map=new Map();let arc=null;
   for(const e of q.b){
     assert(e.A[2]===levels[i]&&e.B[2]===levels[i]&&dot(subtract(e.A,P0),n)===0n&&dot(subtract(e.B,P0),n)===0n);
     const a=key(e.A),b=key(e.B);map.set(a,e.a);allCapEdges.add(e.e);
     if(e.c.name==='LINE'){
        assert(!((a===4&&b===0)||(a===0&&b===4)));
        line(e);continue;
     }
     assert(e.c.name==='CIRCLE'&&!arc&&((a===4&&b===0)||(a===0&&b===4)));
     const C0=raw(e.c,'centre'),n0=raw(e.c,'normal'),X0=raw(e.c,'x_axis'),[r]=raw(e.c,'radius',1);
     assert(equal(C0,[R,R,levels[i]])&&r===R&&sq(n0)===U*U&&sq(X0)===U*U&&dot(n0,X0)===0n&&zero(cross(n0,A)));
     const w=subtract(e.A,C0),v=subtract(e.B,C0);
     assert(sq(w)===R*R&&sq(v)===R*R&&dot(w,v)===0n&&dot(w,n0)===0n&&dot(v,n0)===0n);
     const t=mul(cross(n0,w),e.sg),u=mul(cross(n0,v),e.sg);
     assert(dot(t,v)>0n&&zero(cross(t,v))&&dot(u,w)<0n&&zero(cross(u,w)));
     arc={edge:e.e,fin:e.f,circle:e.c.index,orderedQuarter:[a,b]};
   }
   assert(arc!==null);
   store.push(map);capProof.push({face:q.f.face,plane:q.s.index,order,arc});
 }
 assert(allCapEdges.size===10);
 const sideProof=[],generatorOwners=new Map();
 for(const q of [c,...side]){
   const isC=q===c,l=q.b;assert(l.length===4);
   const capSides=l.filter(e=>allCapEdges.has(e.e)),vertical=l.filter(e=>!allCapEdges.has(e.e));
   assert(capSides.length===2&&vertical.length===2);
   assert(capSides.filter(e=>e.A[2]===Z0&&e.B[2]===Z0).length===1&&capSides.filter(e=>e.A[2]===Z1&&e.B[2]===Z1).length===1);
   const k0=key(capSides[0].A),k1=key(capSides[0].B);
   assert(k0>=0&&k1>=0&&k0!==k1&&[key(capSides[1].A),key(capSides[1].B)].sort().join(',')===[k0,k1].sort().join(','));
   for(const e of vertical){
     line(e);const k=key(e.A);assert(k===key(e.B)&&[k0,k1].includes(k));
     assert((e.a===store[0].get(k)&&e.b===store[1].get(k))||(e.b===store[0].get(k)&&e.a===store[1].get(k)));
     const w=generatorOwners.get(e.e)??[];w.push(q.f.face);generatorOwners.set(e.e,w);
   }
   if(isC){
     assert(capSides.every(e=>e.c.name==='CIRCLE')&&[k0,k1].sort().join(',')==='0,4');
     assert(vertical.every(e=>{
       const p=subtract(e.A,[R,R,e.A[2]]);return sq(p)===R*R;
     }));
   }else{
     assert(capSides.every(e=>e.c.name==='LINE'));
     const p=raw(q.s,'pvec'),n=normal(q.f),inside=[W-R,D-R,Z0+1n];
     assert(!zero(n)&&dot(n,z)===0n&&dot(subtract(inside,p),n)<0n&&
        l.every(e=>[e.A,e.B].every(y=>dot(subtract(y,p),n)===0n)));
     assert(shape.every(w=>dot(subtract([...w,Z0],p),n)<=0n));
   }
   sideProof.push({face:q.f.face,type:q.s.name,surface:q.s.index,capEdges:capSides.map(e=>e.e),generators:vertical.map(e=>e.e)});
 }
 assert(generatorOwners.size===5&&[...generatorOwners.values()].every(q=>q.length===2&&q[0]!==q[1]));
 const allUses=new Map();
 for(const q of fr)for(const e of q.b){const r=allUses.get(e.e)??[];r.push(e);allUses.set(e.e,r);}
 assert(allUses.size===15&&[...allUses.values()].every(([a,b,...rest])=>b&&!rest.length&&a.f===b.q&&a.q===b.f&&a.a===b.b&&a.b===b.a&&a.sg===-b.sg));
 return {kind:'square prism with one finite quarter-rounded corner',caps:capProof,sideWalls:sideProof,
         twoShellFaceIncidence:true,solidBoundaryComplete:true,
         cornerRadiusStrictlyBelowHalfSide:R*2n<W,orderedQuarterControls:2,
         oppositeOrientationExcluded:true,axialGeneratorCount:generatorOwners.size};
}
