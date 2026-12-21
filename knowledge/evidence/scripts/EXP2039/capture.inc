    const links=g.nodes.flatMap(x=>x.pointers.filter(y=>y.target===n.index||y.target===chart.index).map(y=>[x.index,x.name,y.field,y.target]));
    const sole=links.length===2&&links.some(e=>e[0]===own.index&&e[2]==='intersection_data'&&e[3]===n.index)&&
      links.some(e=>e[0]===own.index&&e[2]==='chart'&&e[3]===chart.index);
    const span=(s,k)=>{const p=S.get(s.index+':'+s.name+'.'+k);return p?[p.start,p.end,xt.subarray(p.start,p.end).toString('hex')]:null;};
    for(const f of surfaces)node(f);
    const A=surfaces.map(s=>{
      const k=s.name==='PLANE'?['pvec','normal','x_axis']:s.name==='CYLINDER'?['pvec','axis','x_axis','radius']:[];
      return {id:s.index,type:s.name,dimensions:Object.fromEntries(k.map(f=>[f,span(s,f)])),sense:s.values.sense,
        parent:s.name==='BLEND_BOUND'?s.values.blend:null,selector:s.name==='BLEND_BOUND'?s.values.boundary:null};
    });
    assert(v.every((x,k)=>x===null?xt.subarray(q.start+8*k,q.start+8*k+8).equals(mark):Object.is(x,xt.readDoubleBE(q.start+8*k))));
    assert(chart.values.hvec.every((r,j)=>r.every((x,k)=>Object.is(x,xt.readDoubleBE(xyz.start+24*j+8*k)))));
    const base=span(chart,'base_parameter'),scale=span(chart,'base_scale');
    const limits=['start','end'].map(k=>{
      const n=N.get(ptr(own,k));if(n?.name!=='LIMIT')return null;
      node(n);return [n.index,n.values.type,span(n,'hvec')];
    });
    const blend=N.get(surfaces[1].values.blend);
    const selector=surfaces[1].values.boundary;
    const root=blend?.name==='BLENDED_EDGE'?supportBlend(blend):null;
    function supportBlend(n){
      const q=S.get(n.index+':BLENDED_EDGE.surface');
      if(!q||!Array.isArray(q.value)||q.value.length!==2)return null;
      let at=q.start;
      for(const target of q.value){const a=p(at);assert(a?.[0]===target);at+=a[1];}
      assert(at===q.end);return q.value;
    }
    return {id:n.index,owner:own.index,chart:chart.index,code,sole,rawOwnerLinks:
       ['chart','intersection_data'].map(k=>{const x=span(own,k);return [k,x[0],x[1],ptr(own,k)];}),
       links,data:span(n,'values'),xyz:span(chart,'hvec'),codeSpan:ty.start,chartCount:count,wordCount:n.length,
       startType:N.get(ptr(own,'start'))?.values.type??null,endType:N.get(ptr(own,'end'))?.values.type??null,
       surfaces:A,base,scale,limits,blendTopology:{selector,root,opposite:root?.[1-selector]===surfaces[0].index,direct:root?.[selector]===surfaces[0].index}};
