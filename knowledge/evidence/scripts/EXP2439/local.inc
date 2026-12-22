 function local(e,f,q,t,sp,face,host,F,Q){
   if(!F||!Q)return null;
   function precision(n,k='tolerance'){
     const s=span(n,k),d=g.edits.find(x=>x.type===n.type)?.fields.find(x=>x.name===k);
     if(s)assert(d?.kind==='f'&&d.count===1&&d.transmit!==false);else assert(!d||d.transmit===false);
     return toleranceRecord(xt,k==='tolerance'?n:{...n,values:{...n.values,tolerance:n.values[k]}},s,{field:k});
   }
   const kinds={PLANE:['pvec','normal','x_axis'],CYLINDER:['pvec','axis','x_axis','radius']};
   const p=kinds[host.name];
   const a=Object.fromEntries((p??[]).map(k=>{
      const s=span(host,k);assert(s&&s.start>=host.start&&s.end<=host.end);
      return [k,xt.subarray(s.start,s.end).toString('hex')];
   }));
   function refs(n,fields){
      return fields.map(k=>{
        const s=span(n,k);return s&&xt.subarray(s.start,s.end).toString('hex');
      });
   }
   return {v:[ptr(f,'vertex'),ptr(q,'vertex')],precision:[precision(e),precision(face),precision(to(f,'vertex')),precision(to(q,'vertex')),precision(sp,'tolerance_to_original')],
      planar:host.name==='PLANE'?planarTrim(t,sp,host,F,Q):null,host:a,point:[vec(F,'pvec').toString('hex'),vec(Q,'pvec').toString('hex')],
      trim:[vec(t,'point_1').toString('hex'),vec(t,'point_2').toString('hex')],
      storedTrimParameters:refs(t,['parm_1','parm_2'])};
 }
