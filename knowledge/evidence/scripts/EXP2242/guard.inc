      result.withheld??=[];
      function withhold(reason){result.withheld.push({face:id,reason,candidates:scope.candidate[id]});}
      if(f?.name!=='FACE'||bodyOf(f)!==B||surface?.name!=='CYLINDER'){
        withhold('missingTypedFaceOrCylinder');continue;
      }
      const root=ref(f,'loop'),fr0=ref(f,'front_shell');
      if(root?.name!=='LOOP'||root.values.next||ref(root,'face')!==f||
         (ref(ref(fr0,'region'),'body')??ref(fr0,'body'))!==B){
        withhold('oneLocalLoopAndFrontBodyNotEstablished');continue;
      }
      const u0=ref(root,'fin'),uses=[];
      for(let u=u0;uses.length<4&&u?.name==='FIN'&&!uses.includes(u)&&ref(u,'loop')===root&&
           ref(ref(u,'forward'),'backward')===u&&ref(u,'edge')?.name==='EDGE'&&ref(ref(u,'edge'),'owner')===B;
           u=ref(u,'forward'))uses.push(u);
      if(uses.length!==4||ref(uses[3],'forward')!==u0){
        withhold('notFourReciprocalFinUses');continue;
      }
      const t0=uses.map(q=>ref(ref(q,'edge'),'curve')?.name??'');
      if(t0.reduce((n,t,i)=>n+(t===t0[(i+1)%4]),0)||
         t0.some(t=>!['CIRCLE','LINE'].includes(t))){
        withhold('notAlternatingTwoCircleTwoLineCarriers');continue;
      }
