   const actual=[tuple(b,q.poseAt),tuple(b,q.poseAt+24)],pt=tuple(b,q.pointAt);
   const same=(a,b)=>a.every((v,j)=>Object.is(v,b[j]));
   const right=q.rightLink,left=[q.feature,q.stamp];
   const cmpKey=(w,key)=>key&&w[1]===key[0]&&(w[2]>>>0)===key[1];
   const M=[],stats={rightName:0,rightFullName:0,leftDifferentName:0,wrongOwnerExactCornerPlane:0,rightWrongLeafExact:0,shiftedCornerPlane:0};
   const bump=k=>stats[k]++;
   for(const [section,state,planes] of all)for(const t of planes){
       const [face,w,o,n,raw,fs,ps,body]=t;
       const hasRight=cmpKey(w,right),hasLeft=cmpKey(w,left);
       if(hasLeft&&!hasRight)bump('leftDifferentName');
       if(hasRight)bump('rightName');
       const full=hasRight&&w.length===5&&w[4]===right[2];
       if(full)bump('rightFullName');
       const positive=same(actual[1],raw),negative=actual[1].every((x,i)=>Object.is(x,-raw[i]));
       const nativeDirection=positive||negative;
       const incidence=on(pt,o,raw);
       if(nativeDirection&&incidence&&!hasRight)bump('wrongOwnerExactCornerPlane');
       if(nativeDirection&&incidence&&hasRight&&!full)bump('rightWrongLeafExact');
       if(!full||!nativeDirection)continue;
       const atOrigin=on(actual[0],o,raw),exactOrigin=same(actual[0],o);
       const shifted=[-8,-4,-2,2,4,8].filter(d=>on(tuple(b,q.pointAt+d),o,raw)&&same(tuple(b,q.pointAt+d),pt));
       assert(!shifted.length);
       const faceDirected=fs==='+'&&positive||fs==='-'&&negative;
       M.push({section,state,face,body,incidence,atOrigin,exactOrigin,positive,negative,faceDirected,faceSense:fs,planeSense:ps});
   }
   rows.push({file:q.file,stream:q.stream,code:q.code,gap:q.gap,cornerAt:q.pointAt,config:cfg,states:all.length,refused,
              rfSHA256:q.rfSHA256,stats,matches:M});
  }
