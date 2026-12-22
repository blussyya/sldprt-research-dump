          if(r.line){
            const pl=ref(o,'loop'),pf=ref(pl,'face'),os=ref(pf,'surface'),ps=ref(pf,'front_shell');
            if(pf?.name==='FACE'&&pf!==f&&pl?.name==='LOOP'&&bodyOf(pf)===B&&os&&
               (ref(ref(ps,'region'),'body')??ref(ps,'body'))===B&&
               ref(ref(ref(o,'forward'),'other'),'vertex')===u){
              const loops=new Set();let lq=ref(pf,'loop'),last=null;
              for(;lq&&!loops.has(lq.index)&&lq.name==='LOOP'&&ref(lq,'face')===pf;lq=ref(lq,'next')){loops.add(lq.index);last=lq;}
              const start=ref(pl,'fin'),ring=new Set();let k=start;
              for(;k&&!ring.has(k.index)&&k.name==='FIN'&&ref(k,'loop')===pl&&ref(ref(k,'forward'),'backward')===k;k=ref(k,'forward'))ring.add(k.index);
              const span=last&&spans.get(last.index+':LOOP.next');
              const fl=G.nodes.filter(i=>i.name==='LOOP'&&i.values.face===pf.index).map(i=>i.index);
              if(!lq&&span&&last.values.next===0&&span.end-span.start===2&&bytes.readUInt16BE(span.start)===1&&
                 fl.length===loops.size&&fl.every(i=>loops.has(i))&&loops.has(pl.index)&&k===start&&ring.has(o.index)){
                const back=G.nodes.filter(i=>i.name==='FIN'&&i.values.loop===pl.index).map(i=>i.index);
                if(back.length===ring.size&&back.every(i=>ring.has(i))){
                  r.peer={id:o.index,face:pf.index,loop:pl.index,surface:describe(os),sameLiveBody:true,
                    currentIsCurveOwner:ref(c,'owner')===e,faceSense:physicalSense(pf),finSense:physicalSense(o)};
                }
              }
            }
          }
