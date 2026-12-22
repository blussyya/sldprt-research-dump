   if(I.index===161){
      const C0=N.get(165), head=get(C0,'owner','EDGE');
      assert(C0?.name==='CIRCLE'&&head?.index===159&&get(head,'owner')===B);
      const all=g.nodes.filter(e=>e.name==='EDGE'&&get(e,'curve')===C0);
      const seen=[];
      let z=head,q=null;
      while(z&&!seen.includes(z.index)){
         assert(get(z,'curve')===C0&&get(z,'owner')===B);
         if(q)assert(get(z,'previous_on_curve')===q);
         const p=get(z,'next_on_curve','EDGE');
         if(p)assert(get(p,'previous_on_curve')===z);
         seen.push(z.index);q=z;z=p;
      }
      assert((z===head||z===null)&&seen.length===2&&all.length===2&&all.every(x=>seen.includes(x.index)));
      if(!z)assert(pointer(head,'previous_on_curve')?.value===0&&pointer(q,'next_on_curve')?.value===0);
      base.sharedCircle={owner:head.index,seen,returnsHead:!!z,edges:[]};
      const circleRaw=[['centre',24],['normal',24],['x_axis',24],['radius',8]].map(([k,n])=>raw(C0,k,n).toString('hex'));
      base.sharedCircle.circleRaw=circleRaw;
      function precisions(node,fields){
        return fields.map(k=>[node.name,node.index,k,raw(node,k,8)?.toString('hex')??null]);
      }
      const pr=[];
      const er=N.get(164),ec=N.get(52),ei=N.get(11),vert=N.get(126);
      assert(er?.name==='EDGE'&&ec?.name==='EDGE'&&ei?.name==='EDGE'&&vert?.name==='VERTEX');
      for(const E0 of [er,ec,ei]){
         const fo=get(E0,'fin','FIN'),fw=get(fo,'other','FIN');
         assert(get(E0,'owner')===B&&[fo,fw].some(f=>get(f,'vertex')===vert));
         pr.push(...precisions(E0,['tolerance']));
      }
      const ff=new Set();
      for(const E0 of [er,ec,ei]){
         const fn=get(E0,'fin','FIN');
         for(const f0 of [fn,get(fn,'other','FIN')]){
            const lp=get(f0,'loop','LOOP'), face0=get(lp,'face','FACE');
            assert(face0);
            ff.add(face0);
         }
      }
      for(const F0 of Array.from(ff).sort((a,b)=>a.index-b.index))pr.push(...precisions(F0,['tolerance']));
      pr.push(...precisions(vert,['tolerance']),...precisions(B,['res_linear','res_size']));
      base.sharedCircle.precision=pr;
      for(const id of seen){
         const e0=N.get(id),u=get(e0,'fin','FIN'),w=get(u,'other','FIN');
         assert(u&&w&&get(w,'other')===u&&get(u,'edge')===e0&&get(w,'edge')===e0);
         const y=[u,w].map(f=>{
           assert(pointer(f,'curve')?.value===0);
           const L0=get(f,'loop','LOOP'),F0=get(L0,'face','FACE'),S0=get(F0,'surface');
           const J=get(F0,'shell','SHELL'),K0=get(J,'region','REGION'),V=get(f,'vertex','VERTEX'),P=get(V,'point','POINT');
           assert(S0&&get(K0,'body')===B&&get(V,'owner')===B&&get(P,'owner')===V);
           return [f.index,L0.index,F0.index,S0.index,V.index,P.index,raw(P,'pvec',24).toString('hex')];
         });
         base.sharedCircle.edges.push([id,y]);
      }
   }
