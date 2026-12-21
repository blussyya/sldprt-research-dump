const plan=new Map(JSON.parse(fs.readFileSync(process.env.PICK)).map(z=>[key(z[0],z[1],z[2]),z]));
function inspect(xt,g,t,p){
 const q=plan.get(key(p.h,p.stream,p.frame));assert(q&&p.expandedDigest===q[3]);
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.filter(z=>z.node!==undefined).map(z=>[z.node+':'+z.label,z]));
 const slot=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
 const raw=(n,k)=>{const a=slot(n,k);assert(a&&a.start>=n.start&&a.end<=n.end);
     return [a.start,a.end,xt.subarray(a.start,a.end).toString('hex')];};
 const ptr=(n,k)=>{const a=slot(n,k);assert(a?.kind==='p'&&a.value===n.values[k]);const w=xt.readInt16BE(a.start);
     const v=w>0?w-1:xt.readInt16BE(a.start+2)*32767-w-1;assert(w!==0&&v===a.value);return N.get(v);};
 const rows=[];
 for(const [i,j,ids,order] of q[4]){
    const c=N.get(i),e=N.get(j);assert(c?.name==='INTERSECTION'&&e?.name==='EDGE');
    const cv=ptr(e,'curve');assert(cv===c||cv?.name==='TRIMMED_CURVE'&&ptr(cv,'basis_curve')===c);
    assert.deepEqual(c.values.surface,ids);
    const surfaces=ids.map(id=>N.get(id));assert.deepEqual(surfaces.map(x=>x.name),order);
    const b=ptr(e,'owner'),f=ptr(e,'fin'),x=ptr(f,'other');
    assert(b?.name==='BODY'&&f?.name==='FIN'&&x?.name==='FIN'&&f!==x&&ptr(f,'edge')===e&&ptr(x,'edge')===e&&ptr(x,'other')===f);
    const pts=[f,x].map(n=>{
      const V=ptr(n,'vertex'),P=V?ptr(V,'point'):null,l=ptr(n,'loop'),F=ptr(l,'face'),s=ptr(F,'surface');
      assert(l?.name==='LOOP'&&F?.name==='FACE'&&surfaces.includes(s));
      const shell=ptr(F,'shell'),R=ptr(shell,'region');assert(R?.name==='REGION'&&ptr(R,'body')===b);
      if(!V||!P)return {fin:n.index,face:F.index,surface:s.index,point:null};
      assert(V.name==='VERTEX'&&P.name==='POINT'&&ptr(V,'owner')===b&&ptr(P,'owner')===V);
      return {fin:n.index,face:F.index,surface:s.index,point:P.index,xyz:raw(P,'pvec')};
    });
    const K=surfaces.find(s=>s.name==='CONE'),Y=surfaces.find(s=>s.name==='CYLINDER');
    const fields=(n,ks)=>Object.fromEntries(ks.map(k=>[k,raw(n,k)]));
    rows.push({curve:i,edge:j,body:b.index,cone:fields(K,['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle']),
     cyl:fields(Y,['pvec','axis','x_axis','radius']),pts,carrier:cv.name});
 }
 return {rows};
}
