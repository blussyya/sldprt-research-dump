function auditGeometry(xt,g,N,bodies){
 const slots=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const le=g.header.littleEndian;
 const one=1n<<1074n, am=10n**18n;
 function src(n,k){
   const s=slots.get(n.index+':'+n.name+'.'+k),a=[n.values[k]].flat();
   assert(s&&s.end-s.start===8*a.length);
   return a.map((x,i)=>{
     const p=s.start+8*i, raw=le?xt.readDoubleLE(p):xt.readDoubleBE(p);
     assert(Number.isFinite(x)&&Object.is(x,raw));return exact(x);
   });
 }
 const point=v=>{
   const p=N.get(v?.values.point);
   return v?.type===18&&p?.type===29?{p,v,x:src(p,'pvec')}:null;
 };
 const count={},examples={},byCarrier={};
 const bump=(k)=>count[k]=(count[k]??0)+1;
 const sq=v=>dot(v,v);
 function compare(r,t,w=1n){
   const [n,d,R,z]=r;
   if(R===undefined)return sign(n*w*w-t*t*d);
   const u=(n+z)*w*w+(R*R*w*w-t*t)*d;
   if(u<0n)return -1;
   return sign(u*u-4n*R*R*n*d*w**4n);
 }
 function bound(r){
   let a=0n,b=1n;
   while(compare(r,b*one,am)>0)b*=2n;
   while(b-a>1n){
     const k=(a+b)>>1n;
     if(compare(r,k*one,am)>0)a=k;else b=k;
   }
   return [Number(a),Number(b),compare(r,b*one,am)===0];
 }
 function add(name,e,f,vertex,c,r){
    const s=compare(r,0n);
    assert(s===0||s===1);
    if(!s){bump(name+':exact');return;}
    bump(name+':miss');
    const a={edge:e.index,fin:f.index,vertex:vertex.v.index,point:vertex.p.index,carrier:c.index};
    examples[name]??=a;
    (byCarrier[name]??=[]).push({...a,distanceAM:bound(r)});
 }
 for(const e of g.nodes.filter(n=>n.type===16)){
   const a=N.get(e.values.fin),b=N.get(a?.values.other);
   if(a?.type!==17||b?.type!==17||b.values.other!==a.index||a.values.edge!==e.index||b.values.edge!==e.index){
     bump('EDGE:noReciprocalFIN');continue;
   }
   const cv=N.get(e.values.curve);
   for(const f of [a,b]){
     const p=point(N.get(f.values.vertex));
     if(!p){bump((cv?.name??'unresolved')+':missingVertexPoint');continue;}
     if(p.v.values.owner!==e.values.owner||p.p.values.owner!==p.v.index){bump('endpointOwnerRefusal');continue;}
     if(cv?.type===30&&cv.values.owner===e.index){
       const d=src(cv,'direction'),x=subtract(p.x,src(cv,'pvec')),den=sq(d);
       assert(den>0n);
       const n=sq(cross(d,x));
       assert(n===den*sq(x)-dot(d,x)**2n);
       add('LINE',e,f,p,cv,[n,den]);
     }else if(cv?.type===31&&cv.values.owner===e.index){
       const d=src(cv,'normal'),x=subtract(p.x,src(cv,'centre')),[R]=src(cv,'radius'),den=sq(d);
       assert(den>0n&&R>0n);
       add('CIRCLE',e,f,p,cv,[sq(cross(d,x)),den,R,dot(x,d)**2n]);
     }else bump((cv?.name??'unresolved')+':curveGuardRefusal');
     const l=N.get(f.values.loop),F=N.get(l?.values.face),s=N.get(F?.values.surface);
     if(l?.type!==15||F?.type!==14){bump('FIN:missingOwnedFace');continue;}
     const owner=N.get(F.values.shell),front=N.get(F.values.front_shell);
     const linked=[owner,front].some(n=>n?.values.body===e.values.owner||N.get(n?.values.region)?.values.body===e.values.owner);
     if(!linked){bump('FIN:wrongFaceBody');continue;}
     if(s?.type===50){
       const d=src(s,'normal'),x=subtract(p.x,src(s,'pvec'));
       assert(sq(d)>0n);add('PLANE',e,f,p,s,[dot(x,d)**2n,sq(d)]);
     }else if(s?.type===51){
       const d=src(s,'axis'),x=subtract(p.x,src(s,'pvec')),[R]=src(s,'radius');
       assert(sq(d)>0n&&R>0n);add('CYLINDER',e,f,p,s,[sq(cross(d,x)),sq(d),R,0n]);
     }else bump((s?.name??'unresolved')+':faceGuardRefusal');
   }
 }
 const M=B.build(g),[F,E,V]=maps(g,N);
 const localPlanes=M.faces.filter(f=>f.surface.type==='plane').map(f=>{
   const r=check(f,M,N,F,E,V);
   const face=F.get(f.id), row={face:f.id,transportFace:face?.index,loops:f.loops.length,
       status:r.extended?.status??r.contain?.status??r.status??r.reason??'refused'};
   if(row.status==='strict simple-loop containment'){
      const L=N.get(face.values.loop);
      assert(L?.type===15&&L.values.face===face.index&&L.values.next===0);
      assert(g.nodes.filter(n=>n.type===15&&n.values.face===face.index).length===1);
      const ownedFINs=g.nodes.filter(n=>n.type===17&&n.values.loop===L.index);
      assert(ownedFINs.length===1&&L.values.fin===ownedFINs[0].index);
      row.certificate={loops:r.loops,domains:r.extended,transportLoop:L.index,edges:f.loops.flatMap(l=>l.coedges.map(c=>{
        const e=E.get(c.edge),fin=N.get(e.values.fin),peer=N.get(fin.values.other),cv=N.get(e.values.curve);
        assert(fin.type===17&&peer.type===17&&peer.values.other===fin.index);
        const q={edge:e.index,fin:fin.index,peer:peer.index,curve:cv.index,kind:cv.name,
          faceFINs:[fin,peer].filter(n=>N.get(n.values.loop)?.values.face===face.index).map(n=>n.index)};
        if(cv.type===31){
           const S=N.get(face.values.surface),N0=src(S,'normal'),N1=src(cv,'normal'),X=src(cv,'x_axis');
           assert(!cross(N0,N1).some(Boolean)&&dot(N1,X)===0n);
           assert(dot(N0,subtract(src(cv,'centre'),src(S,'pvec')))===0n);
           assert(src(cv,'radius')[0]>0n&&cv.values.owner===e.index);
           for(const side of [fin,peer]){
             const p=slots.get(side.index+':FIN.vertex');assert(side.values.vertex===0&&p.end-p.start===2);
             assert((le?xt.readInt16LE(p.start):xt.readInt16BE(p.start))===1);
           }
           assert(ownedFINs[0].values.forward===ownedFINs[0].index&&ownedFINs[0].values.backward===ownedFINs[0].index);
           const opposite=N.get(N.get((fin.index===ownedFINs[0].index?peer:fin).values.loop)?.values.face);
           q.neighbourFace=opposite?.index??null;q.neighbourSurface=N.get(opposite?.values.surface)?.name??null;
        }
        return q;
      }))};
   }
   return row;
 });
 const prismCheck=M.faces.every(f=>f.surface.type==='plane')?prism(M,g,N,F,E,V):null;
 const maximum=Object.fromEntries(Object.entries(byCarrier).map(([k,v])=>[k,v.filter(p=>p.distanceAM[1]===Math.max(...v.map(q=>q.distanceAM[1])))]));
 return {count,examples,maximum,localPlanes,prism:prismCheck};
}
