    const neighbors=new Map();
    result.nonPlanarGeneratorUses=[];
    for(const [id,loop,frame,...p] of scope.cylinders){
      const f=N.get(id),L0=N.get(loop);
      assert(frame===result.expanded&&f.name==='FACE'&&ref(f,'loop')===L0&&
             ref(f,'surface').name==='CYLINDER'&&bodyOf(f)===B);
      for(const j of p){
        const e=N.get(j);
        assert(e.name==='EDGE'&&ref(e,'owner')===B&&ref(e,'curve')?.name==='LINE');
        const two=[ref(e,'fin'),ref(ref(e,'fin'),'other')];
        assert(two.every((u,k)=>u?.name==='FIN'&&ref(u,'other')===two[1-k]&&ref(u,'edge')===e));
        const k=two.findIndex(q=>ref(q,'loop')===L0);
        assert(k>=0&&ref(two[1-k],'loop')!==L0);
        const f1=ref(ref(two[1-k],'loop'),'face'),s=ref(f1,'surface');
        assert(f1?.name==='FACE'&&bodyOf(f1)===B);
        if(s?.name!=='PLANE'){
          result.nonPlanarGeneratorUses.push({edge:j,face:f1.index,surface:s?.name??null});continue;
        }
        if(!neighbors.has(f1.index))neighbors.set(f1.index,[]);
        neighbors.get(f1.index).push({edge:j,peer:id,fin:two[1-k].index});
      }
    }
    scope.wanted=[...neighbors.keys()].sort((a,b)=>a-b);
    result.withheld=[];
