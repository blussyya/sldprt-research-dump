 const counts={}, evidence=[];
 function phys(n,k='tolerance'){
    if(!n)return ['no record',null,null];
    const s=suffix(n,k);
    if(!s)return ['not transmitted',null,null];
    assert(s.kind==='f'&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===8);
    const b=Buffer.from(bytes.subarray(s.start,s.end));if(g.header.littleEndian)b.reverse();
    const x=b.readDoubleBE(),h=b.toString('hex');
    if(h===nullword){assert(n.values[k]===null);return ['literal null',null,[s.start,s.end,h]];}
    assert(Object.is(n.values[k],x));
    return [!Number.isFinite(x)?'nonfinite':x>0?'positive':x<0?'negative':'zero',x,[s.start,s.end,h]];
 }
 function bump(k,x){add(counts,k+'|'+x[0]);}
 for(const e of g.nodes){
   if(e.type!==16||ptr(e,'curve')!==0)continue;
   const f=N.get(ptr(e,'fin')),o=N.get(ptr(f,'other'));
   assert(f?.type===17&&o?.type===17&&ptr(o,'other')===f.index&&ptr(o,'edge')===e.index&&ptr(f,'edge')===e.index);
   const t=phys(e);
   bump('EDGE',t);
   const pair=[];
   for(const x of [f,o]){
      const L=N.get(ptr(x,'loop')),H=N.get(ptr(L,'face')),T=N.get(ptr(x,'curve')),U=N.get(ptr(T,'basis_curve'));
      assert(L?.type===15&&H?.type===14&&T?.type===133&&U?.type===137&&ptr(T,'owner')===x.index);
      const vv=ptr(x,'vertex'),V=N.get(vv),original=ptr(U,'original'),J=N.get(original);
      assert(vv===0||V?.type===18);
      let point=0;
      if(V){
        const P=N.get(ptr(V,'point'));
        assert(P?.type===29&&ptr(V,'owner')===ptr(e,'owner'));
        point=P.index;
        add(counts,ptr(P,'owner')===V.index?'typed POINT direct owner':'typed POINT other owner');
      }
      const v=phys(V),a=phys(H),u=phys(U,'tolerance_to_original');
      bump('VERTEX',v);bump('FACE',a);bump('SP original precision',u);
      const source=original===0?'null original':J?.name??'unresolved or omitted original';
      add(counts,'SP original pointer|'+source);
      add(counts,'SP original combination|'+source+'|'+u[0]);
      for(const [k,z] of [['VERTEX',v],['FACE',a],['SP original precision',u]]){
         if(z[0]!=='positive'||t[0]!=='positive')continue;
         add(counts,k+' to EDGE|'+(z[1]===t[1]?'equal':z[1]<t[1]?'smaller':'larger'));
      }
      pair.push([x.index,H.index,vv,original,source,v[2],a[2],u[2],point]);
   }
   evidence.push([e.index,t[2],pair]);
 }
 out.push({h,group,code:q.code,cfg,stream:d.indexOf(e),expandedDigest:sha(bytes),counts,evidence});
