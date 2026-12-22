 const rows=[],seen={};
 function rawField(n,k,kind,width){
    const s=suffix(n,k);
    assert(s&&s.kind===kind&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===width);
    const b=Buffer.from(bytes.subarray(s.start,s.end));
    if(g.header.littleEndian)for(let a=0;a<b.length;a+=8)b.subarray(a,a+8).reverse();
    const vals=Array.isArray(n.values[k])?n.values[k]:[n.values[k]];
    assert(vals.length*8===width&&vals.every((v,i)=>Object.is(b.readDoubleBE(8*i),v)));
    return b.toString('hex');
 }
 for(const e of g.nodes){
   if(e.type!==16||ptr(e,'curve')!==0)continue;
   const f=N.get(ptr(e,'fin')),o=N.get(ptr(f,'other'));
   assert(f?.type===17&&o?.type===17&&ptr(o,'other')===f.index&&ptr(f,'edge')===e.index&&ptr(o,'edge')===e.index);
   const v=[f,o].map(x=>N.get(ptr(x,'vertex')));
   assert(v.every(y=>!y)||v.every(y=>y?.type===18));
   if(v[0])assert(v[0].index!==v[1].index);
   for(const x of [f,o]){
      const F=N.get(ptr(N.get(ptr(x,'loop')),'face')),P=N.get(ptr(F,'surface'));
      if(P?.name!=='CYLINDER')continue;
      const T=N.get(ptr(x,'curve')),U=N.get(ptr(T,'basis_curve'));
      assert(T?.type===133&&U?.type===137&&ptr(T,'owner')===x.index);
      const U0=N.get(ptr(U,'surface'));
      if(U0?.index!==P.index){
         assert(U0?.name==='CYLINDER');
         for(const [k,cl,sz] of [['pvec','v',24],['axis','v',24],['x_axis','v',24],['radius','f',8]]){
            assert.equal(rawField(P,k,cl,sz),rawField(U0,k,cl,sz));
         }
         assert.equal(P.values.sense,U0.values.sense);
         add(seen,'distinct exact chart cylinder aliases');
      }
      add(seen,'actual cylinder FIN');
      const p=[rawField(P,'pvec','v',24),rawField(P,'axis','v',24),rawField(P,'x_axis','v',24),rawField(P,'radius','f',8)];
      const t=['point_1','point_2'].map(k=>rawField(T,k,'v',24));
      if(!v[0]){ rows.push([e.index,x.index,F.index,P.index,p,t,[]]);continue; }
      const refs=[x,x===f?o:f].map(n=>{
          const y=N.get(ptr(n,'vertex')),b=N.get(ptr(y,'point'));
          assert(y?.type===18&&b?.type===29&&ptr(y,'owner')===ptr(e,'owner'));
          assert(ptr(b,'owner')===y.index);
          return [y.index,b.index,rawField(b,'pvec','v',24),rawField(y,'tolerance','f',8)];
      });
      rows.push([e.index,x.index,F.index,P.index,p,t,refs]);
   }
 }
 out.push({h,group,code:q.code,cfg,stream:d.indexOf(e),expandedDigest:sha(bytes),seen,rows});
