      function witnesses(items,atom,face){
        const ans=[];
        for(const b of items){
          if(b.atom!==atom)continue;
          for(const f of b.fs){
            if(f[1]!==face)continue;
            const keyed=t=>t[2].some(([fid,stamp])=>fid===q.fid&&stamp===q.stamp);
            ans.push([b.kind,b.digest,b.p,b.ptr,f[0],b.marker,keyed(f),b.fs.some(keyed),b.fs.length,b.roster]);
          }
        }
        return ans;
      }
      const own=index.get(q.cfg)??[];
      const hit=witnesses(own,q.atom,q.face);
      const sibling=[...index].filter(([cfg])=>cfg!==q.cfg).flatMap(([cfg,items])=>
        witnesses(items,q.atom,q.face).map(r=>[cfg,...r]));
      let shifts=q.controls.map(([mark,atom,face])=>witnesses(own,atom,face).length);
      out.push({h,c:q.c,i:q.i,cfg:q.cfg,a:q.a,z:q.z,width:q.width,marker:q.guard===0?'0':q.guard===1?'1':'other',hit,sibling,shifts});
