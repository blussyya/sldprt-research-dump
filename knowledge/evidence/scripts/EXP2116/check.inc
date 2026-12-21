function inspect(xt,g,t,proof){
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.filter(s=>s.node!==undefined).map(s=>[s.node+':'+s.label,s]));
 const slot=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
 const raw=(n,k)=>{
    const s=slot(n,k);assert(s&&s.kind!==null&&s.start>=n.start&&s.end<=n.end);
    return [s.start,s.end,xt.subarray(s.start,s.end).toString('hex')];
 };
 const ptr=(n,k)=>{
    const s=slot(n,k);assert(s?.kind==='p'&&s.value===n.values[k]);
    const w=xt.readInt16BE(s.start);
    const v=w>0?w-1:xt.readInt16BE(s.start+2)*32767-w-1;
    assert(w!==0&&v===s.value);
    return N.get(v);
 };
 const I=g.nodes.filter(n=>n.type===38), out=[];
 for(const e of I){
    const pair=e.values.surface.map(k=>N.get(k));
    if(pair.length!==2||pair.some(n=>!n)||!pair.some(n=>n.type===51)||!pair.some(n=>n.type===54))continue;
    const a=ptr(e,'intersection_data'),c=ptr(e,'chart');
    if(a?.name!=='INTERSECTION_DATA'||a.values.uv_type!==4||c?.name!=='CHART')continue;
    assert(I.filter(z=>z.values.chart===c.index).length===1&&I.filter(z=>z.values.intersection_data===a.index).length===1);
    const order=pair.map(n=>n.name),tor=pair.find(n=>n.type===54),cyl=pair.find(n=>n.type===51);
    const xyz=raw(c,'hvec'),uv=raw(a,'values'),n=c.values.chart_count;
    assert(xyz[1]-xyz[0]===24*n&&[32*n,32*(n+1)].includes(uv[1]-uv[0]));
    const limit=k=>{
      const L=ptr(e,k);
      return L?.name==='LIMIT'?{index:L.index,kind:L.values.type,h:raw(L,'hvec')}:null;
    };
    const owner=N.get(e.values.owner), fin=N.get(owner?.values.fin), mate=N.get(fin?.values.other);
    let fins=null;
    if(owner?.name==='EDGE'&&owner.values.curve===e.index&&fin?.name==='FIN'&&mate?.name==='FIN'&&fin.index!==mate.index&&
       fin.values.edge===owner.index&&mate.values.edge===owner.index&&mate.values.other===fin.index){
       const pair=[fin,mate].map(f=>{
          const v=N.get(f.values.vertex),p=N.get(v?.values.point);
          if(v?.name!=='VERTEX'||p?.name!=='POINT'||v.values.owner!==owner.values.owner||p.values.owner!==v.index)return null;
          const face=N.get(N.get(f.values.loop)?.values.face);
          return {id:f.index,vertex:v.index,point:p.index,surface:face?.values.surface,xyz:raw(p,'pvec')};
       });
       if(pair.every(Boolean))fins={edge:owner.index,rows:pair};
    }
    out.push({curve:e.index,chart:c.index,companion:a.index,order,fins,tor:{id:tor.index,axis:raw(tor,'axis'),x:raw(tor,'x_axis'),origin:raw(tor,'centre'),
         major:raw(tor,'major_radius'),minor:raw(tor,'minor_radius')},
         cyl:{id:cyl.index,axis:raw(cyl,'axis'),x:raw(cyl,'x_axis'),origin:raw(cyl,'pvec'),radius:raw(cyl,'radius')},n,xyz,uv,
         limits:[limit('start'),limit('end')]});
 }
 return {rings:out};
}
