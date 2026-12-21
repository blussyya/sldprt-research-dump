const scope=new Map(JSON.parse(fs.readFileSync(process.env.PICK)).map(q=>[key(q.scope.h,q.scope.stream,q.scope.frame),q]));
function inspect(xt,g,t,proof){
 const plan=scope.get(key(proof.h,proof.stream,proof.frame));
 assert(plan&&plan.expandedDigest===proof.expandedDigest);
 const N=new Map(g.nodes.map(n=>[n.index,n])),E=g.nodes.filter(n=>n.name==='EDGE'),T=g.nodes.filter(n=>n.name==='TRIMMED_CURVE');
 const S=new Map(g.spans.filter(s=>s.node!==undefined).map(s=>[s.node+':'+s.label,s]));
 const span=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
 const own=n=>N.get(n?.values.owner)??null;
 const list=(n,k)=>n.values[k].map(x=>N.get(x));
 const type=(n,k)=>n?.name===k;
 const rawP=(n,k)=>{const o=span(n,k);assert(o&&o.kind==='p'&&o.value===n.values[k]);return xt.subarray(o.start,o.end);};
 const rawXYZ=(n,k)=>{const o=span(n,k);assert(o&&o.end>=o.start);return xt.subarray(o.start,o.end);};
 const atoms=(n)=>n?[n.index,n.name]:null;
 const realEq=(a,b)=>a.length===24&&b.length===24&&[0,8,16].every(x=>a.readDoubleBE(x)===b.readDoubleBE(x));
 const rings=new Map();
 const loopWalk=l=>{
   if(!type(l,'LOOP'))return null;
   if(rings.has(l.index))return rings.get(l.index);
   let q=N.get(l.values.fin),first=q;
   const ids=new Set(); let ok=false;
   while(type(q,'FIN')&&q.values.loop===l.index&&!ids.has(q.index)){
     ids.add(q.index);
     const next=N.get(q.values.forward);
     if(!type(next,'FIN')||next.values.backward!==q.index)break;
     if(next===first){ok=true;break;}
     q=next;
   }
   rings.set(l.index,ok?ids:null);
   return rings.get(l.index);
 };
 const rawFin=f=>{
   const p=span(f,'curve');
   if(!p)return ['absent',null];
   const b=rawP(f,'curve');
   if(b.length===2&&b.readUInt16BE()===1){
     assert(!f.values.curve);return ['encodedNull',null];
   }
   const v=N.get(f.values.curve);
   return v?['typed',atoms(v)]:['unresolved',null];
 };
 const out=[];
 for(const t of plan.records){
   const [uv,order,id,di,ci,n]=t.record, I=N.get(id),D=N.get(di),C=N.get(ci);
   assert(type(I,'INTERSECTION')&&type(D,'INTERSECTION_DATA')&&type(C,'CHART'));
   assert(I.values.chart===ci&&I.values.intersection_data===di&&D.values.uv_type===uv&&C.values.chart_count===n);
   assert.deepEqual(list(I,'surface').map(s=>s.name),order);
   const borders=t.coarse, v=span(D,'values');assert(borders.every(([a,b])=>v.start<=a&&b<=v.end));
   const X=rawXYZ(C,'hvec');assert(X.length===24*n);
   const starts=[X.subarray(0,24),X.subarray(X.length-24)];
   const Limit=['start','end'].map(k=>N.get(I.values[k]));
   const L=Limit.map((q,i)=>{
      if(!type(q,'LIMIT'))return {native:atoms(q),tag:null,ownChartEcho:null};
      const value=rawXYZ(q,'hvec');
      return {native:atoms(q),tag:q.values.type,ownChartEcho:value.length===24&&value.equals(starts[i])};
   });
   const declared=list(I,'surface').map(s=>s.index);
   const dir=E.filter(e=>e.values.curve===id);
   const wr=T.filter(t=>t.values.basis_curve===id);
   const w=wr.flatMap(c=>E.filter(e=>e.values.curve===c.index).map(e=>[c,e]));
   const owner=own(I), cand=[];
   if(dir.length===1&&w.length===0&&owner===dir[0])cand.push(['direct',null,dir[0]]);
   if(dir.length===0&&w.length===1&&own(w[0][0])===w[0][1]&&(owner===w[0][0]||owner===own(w[0][1])))
     cand.push(['wrapped',w[0][0],w[0][1]]);
   let route=null;
   if(cand.length===1){
      const [kind,wrap,e]=cand[0], b=own(e), f=N.get(e.values.fin), m=N.get(f?.values.other);
      route={kind,wrapper:atoms(wrap),edge:e.index,body:atoms(b),status:'unboundFIN'};
      if(type(b,'BODY')&&type(f,'FIN')&&type(m,'FIN')&&f!==m&&f.values.edge===e.index&&m.values.edge===e.index&&m.values.other===f.index&&
         ['+','-'].every(k=>[f.values.sense,m.values.sense].includes(k))){
         const pair=[f,m].map(f=>{
            const loop=N.get(f.values.loop),face=N.get(loop?.values.face),s=N.get(face?.values.surface),v=N.get(f.values.vertex),p=N.get(v?.values.point);
            const shell=N.get(face?.values.shell),region=N.get(shell?.values.region);
            let point=null;
            if(type(v,'VERTEX')&&type(p,'POINT')&&own(v)===b&&own(p)===v){
                const q=rawXYZ(p,'pvec');assert(q.length===24);
                point={native:[v.index,p.index],chartEnds:starts.map(s=>s.equals(q)),
                       realChartEnds:starts.map(s=>realEq(s,q)),
                       literalL:Limit.map(t=>type(t,'LIMIT')&&t.values.type==='L'&&rawXYZ(t,'hvec').equals(q)),
                       exactRealL:Limit.map(t=>type(t,'LIMIT')&&t.values.type==='L'&&realEq(rawXYZ(t,'hvec'),q))};
            }
            const ring=loopWalk(loop),viaRegion=type(region,'REGION')&&region.values.body===b.index;
            const scope=Boolean(ring?.has(f.index))&&type(face,'FACE')&&Boolean(s)&&type(shell,'SHELL')&&viaRegion;
            return {fin:f.index,loop:atoms(loop),face:atoms(face),surface:atoms(s),sense:f.values.sense,scope,
                    ringSize:ring?.size??null,bodyWitness:[atoms(shell),atoms(region),viaRegion],
                    point,auxiliary:rawFin(f),vertexless:!f.values.vertex};
         });
         const peers=pair.map(q=>q.surface?.[0]).sort((a,b)=>a-b);
         const expected=[...declared].sort((a,b)=>a-b);
         const good=pair.every(q=>q.scope);
         route.pair=pair;
         route.status=good?(JSON.stringify(peers)===JSON.stringify(expected)?'boundSameSurfacePair':'boundDifferentSurfacePair'):'unboundLoopScope';
         if(route.status==='boundDifferentSurfacePair'){
            const fields=['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'];
            const expectedCone=declared.map(i=>N.get(i)).filter(x=>type(x,'CONE'));
            const attachedCone=peers.map(i=>N.get(i)).filter(x=>type(x,'CONE'));
            route.coneWordComparisons=expectedCone.flatMap(a=>attachedCone.filter(b=>a!==b).map(b=>[
                a.index,b.index,fields.map(k=>[k,rawXYZ(a,k).equals(rawXYZ(b,k))])
            ]));
         }
      }
   }
   out.push({curve:id,companion:di,chart:ci,uv,order,surfaceIDs:declared,coarse:t.currentCoarseBytes,
             routes:{owner:atoms(owner),directRefs:dir.map(e=>e.index),wrapperRefs:w.map(([q,e])=>[q.index,e.index]),route},limits:L});
 }
 return {rows:out};
}
