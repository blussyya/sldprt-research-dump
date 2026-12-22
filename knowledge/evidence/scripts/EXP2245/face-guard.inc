      assert(f?.name==='FACE'&&bodyOf(f)===B&&surface?.name==='PLANE');
      const root=ref(f,'loop'),fr0=ref(f,'front_shell'),a0=ref(root,'fin'),fs=[];
      const withhold=reason=>result.withheld.push({face:id,reason,via:neighbors.get(id)});
      if(root?.name!=='LOOP'||root.values.next||ref(root,'face')!==f||
         (ref(ref(fr0,'region'),'body')??ref(fr0,'body'))!==B){
        withhold('oneLocalLoopAndFrontBodyNotEstablished');continue;
      }
      for(let u=a0;fs.length<17&&u?.name==='FIN'&&!fs.includes(u)&&ref(u,'loop')===root&&
           ref(ref(u,'forward'),'backward')===u&&ref(u,'edge')?.name==='EDGE'&&ref(ref(u,'edge'),'owner')===B;
           u=ref(u,'forward'))fs.push(u);
      if(fs.length<3||fs.length>16||ref(fs.at(-1),'forward')!==a0||
         fs.some(q=>ref(ref(q,'edge'),'curve')?.name!=='LINE')){
        withhold('notOneThreeToSixteenLineLoop');continue;
      }
