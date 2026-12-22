 const body=g.nodes.filter(x=>x.type===12);assert.equal(body.length,1);
 const head=ptr(body[0],'vertex'),all=g.nodes.filter(x=>x.type===18);
 const seen=new Set(),points=[];
 let prev=0,i=head,status='owned roster';
 if(i===null) status='absent BODY vertex head';
 while(i){
   const v=N.get(i);
   if(v?.type!==18||seen.has(i)||ptr(v,'owner')!==body[0].index||ptr(v,'previous')!==prev){
     status='unverified native BODY vertex walk';break;
   }
   seen.add(i);prev=i;i=ptr(v,'next');
   const p=N.get(ptr(v,'point'));
   if(p?.type!==29||ptr(p,'owner')!==v.index){
     status='unverified literal POINT owner';break;
   }
   const s=suffix(p,'pvec');
   assert(s&&s.kind==='v'&&s.end-s.start===24&&s.start>=p.start&&s.end<=p.end);
   const xyz=[];
   for(let k=s.start;k<s.end;k+=8){
      const t=Buffer.from(bytes.subarray(k,k+8));if(g.header.littleEndian)t.reverse();
      assert(Number.isFinite(t.readDoubleBE()));
      assert(Object.is(t.readDoubleBE(),p.values.pvec[xyz.length]));
      xyz.push(t.toString('hex'));
   }
   points.push([v.index,p.index,xyz]);
 }
 if(status==='owned roster'&&(i!==0||seen.size!==all.length))status='unverified complete VERTEX coverage';
 if(status==='owned roster'&&points.length===0)status='no native vertex POINTs';
 out.push({h,group,code:q.code,cfg,stream:d.indexOf(e),expandedDigest:sha(bytes),length:bytes.length,
  count:all.length,status,points:status==='owned roster'?points:[]});
