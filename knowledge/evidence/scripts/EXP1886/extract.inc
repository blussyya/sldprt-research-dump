function rounding(xt,g,N,b){
 const fields=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function words(n,k,arity){
   const w=fields.get(n.index+':'+n.name+'.'+k);
   assert(w.end-w.start===8*arity);
   const v=[n.values[k]].flat();
   return v.map((x,i)=>{
      const a=w.start+8*i;
      assert(Number.isFinite(x)&&Object.is(x,xt.readDoubleBE(a)));
      return xt.subarray(a,a+8).toString('hex');
   });
 }
 const rows=[];
 for(const e of g.nodes.filter(n=>n.type===16&&n.values.owner===b.ptr)){
   const a=N.get(e.values.fin),q=N.get(a.values.other);
   assert(a.type===17&&q.type===17&&q.values.other===a.index&&a.values.edge===e.index&&q.values.edge===e.index);
   const c=N.get(e.values.curve);
   for(const f of [a,q]){
      if(!f.values.vertex)continue;
      const v=N.get(f.values.vertex),p=N.get(v.values.point);
      assert(v.type===18&&v.values.owner===b.ptr&&p.type===29&&p.values.owner===v.index);
      const xyz=words(p,'pvec',3);
      const add=(kind,n,where,dir,r)=>rows.push([kind,e.index,f.index,v.index,p.index,n.index,
                  xyz,words(n,where,3),words(n,dir,3),r?words(n,r,1)[0]:null]);
      if(c?.type===30&&c.values.owner===e.index)add('LINE',c,'pvec','direction');
      const F=N.get(N.get(f.values.loop)?.values.face),s=N.get(F?.values.surface);
      if(s?.type===50)add('PLANE',s,'pvec','normal');
      if(s?.type===51)add('CYLINDER',s,'pvec','axis','radius');
   }
 }
 return rows;
}
