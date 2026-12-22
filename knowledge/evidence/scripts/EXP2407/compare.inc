      function candidate(scope,atom,key){return scope.flatMap(b=>
         b.atom===atom&&b.marker==='1'?b.fs.filter(f=>f[1]===key).map(f=>[b,f]):[]);}
      const own=index.get(q.cfg)??[];
      const found=candidate(own,q.atom,q.face);
      const siblings=[...index.entries()].filter(([cfg])=>cfg!==q.cfg)
          .flatMap(([cfg,items])=>candidate(items,q.atom,q.face));
      const result={h,i:q.i,cfg:q.cfg,c:q.c,a:q.a,z:q.z,own:found.length,
                    sibling:siblings.length,complete:0,primary:0,offsetPairComparisons:0,onlyFirstMatch:0,onlySecondMatch:0,tests:[],shiftedTests:0};
      if(found.length===1){
        const [b,f]=found[0],W=new Map(q.gapWords);
        result.primary=Number(b.kind==='primary');
        if(f[3]){
          result.complete=1;
          for(const [kind,seq]of Object.entries(f[3])){
            if(!seq||seq[0]===seq[1])continue;
            for(const k of [0,1]){
              const x=seq[k],y=seq[1-k];
              for(const [o,v]of W){
                if(!W.has(o+4))continue;
                result.offsetPairComparisons++;
                const first=v===x,second=W.get(o+4)===y;
                result.onlyFirstMatch+=Number(first&&!second);
                result.onlySecondMatch+=Number(!first&&second);
                if(!first||!second)continue;
                result.tests.push({o,kind,order:k,ownOthers:b.fs.filter(r=>
                  r!==f&&r[3]?.[kind]?.[k]===x&&r[3]?.[kind]?.[1-k]===y).length,
                  siblingOthers:siblings.filter(([,r])=>r[3]?.[kind]?.[k]===x&&r[3]?.[kind]?.[1-k]===y).length});
                result.shiftedTests+=[-4,-2,2,4].filter(d=>W.get(o+d)===x&&W.get(o+d+4)===y).length;
              }
            }
          }
        }
      }
      out.push(result);
