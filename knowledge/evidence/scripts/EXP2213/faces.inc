    result.planar=[];
    for(const id of scope.wanted){
      const f=N.get(id),surface=ref(f,'surface');
      assert(f?.name==='FACE'&&bodyOf(f)===B&&surface?.name==='PLANE');
      const fr=ref(f,'front_shell');
      assert((ref(ref(fr,'region'),'body')??ref(fr,'body'))===B);
      const sh=ref(f,'shell');
      const bodyRoutes=[sh,fr].flatMap(k=>[ref(k,'body'),ref(ref(k,'region'),'body')]).filter(Boolean);
      const hasUnresolvedBodyRoute=[sh,fr].some(k=>k.values.body&&!ref(k,'body')||
        k.values.region&&!ref(k,'region')||ref(k,'region')?.values.body&&!ref(ref(k,'region'),'body'));
      const outFace={id,plane:describe(surface),faceSense:physicalSense(f),loops:[],
                     shellBodyRoutesAgree:!hasUnresolvedBodyRoute&&bodyRoutes.every(k=>k===B)};
      result.planar.push(outFace);
      const done=new Set();let prev=null;let previousFieldsAgree=true;
      for(let l=ref(f,'loop');l;l=ref(l,'next')){
        assert(l.name==='LOOP'&&ref(l,'face')===f&&!done.has(l.index));
        if(l.values.previous!==undefined&&l.values.previous!==(prev?.index??0))previousFieldsAgree=false;
        done.add(l.index);prev=l;
        const fins=[],root=ref(l,'fin'),seen=new Set();
        assert(root?.name==='FIN');
        for(let q=root;;q=ref(q,'forward')){
          if(seen.has(q.index)){assert(q===root);break;}
          seen.add(q.index);
          assert(q.name==='FIN'&&ref(q,'loop')===l&&ref(ref(q,'forward'),'backward')===q);
          const e=ref(q,'edge'),o=ref(q,'other'),v=ref(q,'vertex'),u=ref(o,'vertex');
          assert(e?.name==='EDGE'&&ref(e,'owner')===B);
          const c=ref(e,'curve');
          const r={id:q.index,edge:e.index,typedCurve:c?.name??null,
                   opposite:o?.index??null,end:v?.index??null,start:u?.index??null};
          if(c?.name==='LINE'&&ref(c,'owner')===e&&o?.name==='FIN'&&ref(o,'other')===q&&ref(o,'edge')===e&&
             [q,o].includes(ref(e,'fin'))&&o.values.sense!==q.values.sense&&!q.values.curve&&!o.values.curve&&
             u!==v&&[u,v].every(i=>i?.name==='VERTEX'&&ref(i,'owner')===B&&ref(i,'point')?.name==='POINT'&&ref(ref(i,'point'),'owner')===i)){
            r.line={org:saved(c,'pvec',3),dir:saved(c,'direction',3),curveSense:physicalSense(c),finSense:physicalSense(q),
                    points:[u,v].map(i=>saved(ref(i,'point'),'pvec',3))};
          }
          if(c?.name==='CIRCLE'&&ref(c,'owner')===e&&o?.name==='FIN'&&ref(o,'other')===q&&ref(o,'edge')===e&&
             [q,o].includes(ref(e,'fin'))&&o.values.sense!==q.values.sense&&!q.values.curve&&!o.values.curve&&
             !q.values.vertex&&!o.values.vertex&&ref(q,'forward')===q&&ref(q,'backward')===q){
            r.closedCircle={curve:describe(c),curveSense:physicalSense(c),finSense:physicalSense(q)};
          }
          fins.push(r);
        }
        const back=G.nodes.filter(x=>x.name==='FIN'&&x.values.loop===l.index).map(x=>x.index);
        outFace.loops.push({id:l.index,fins,allFinBacklinks:seen.size===back.length&&back.every(i=>seen.has(i))});
      }
      const end=prev&&spans.get(prev.index+':LOOP.next');
      const back=G.nodes.filter(x=>x.name==='LOOP'&&x.values.face===f.index).map(x=>x.index);
      outFace.allLoopBacklinks=done.size===back.length&&back.every(i=>done.has(i));
      outFace.optionalPreviousLinksAgree=previousFieldsAgree;
      outFace.literalLoopEnd=!!(end&&prev.values.next===0&&end.end-end.start===2&&bytes.readUInt16BE(end.start)===1);
    }
