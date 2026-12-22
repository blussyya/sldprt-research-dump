 const covered={BODY:['region','shell','next','previous','surface','curve','point','edge','vertex'],
 REGION:['body','shell','next','previous'],
 SHELL:['body','region','face','front_face','next','previous','edge','vertex'],
 FACE:['surface','loop','shell','front_shell','next','next_front'],
 LOOP:['face','fin','next','previous'],
 EDGE:['owner','curve','fin','next','previous'],
 FIN:['edge','other','loop','vertex','curve','next','previous','forward'],
 VERTEX:['owner','point','fin','edge','next','previous'],
 TRIMMED_CURVE:['owner','basis_curve'],
 SP_CURVE:['owner','surface','b_curve'],
 B_CURVE:['owner','nurbs'],
 B_SURFACE:['owner','nurbs']};
 const count={},sample={},roleKinds={},firstTypes={};
 const unresolved=new Map(g.unresolved.map(v=>[v.from+':'+v.field+':'+v.target,v]));
 const ts=new Set(g.nodes.map(n=>n.name));
 function mark(role,state){add(count,role+'='+state);}
 for(const n of g.nodes){
   add(firstTypes,n.name);
   for(const f0 of covered[n.name]??[]){
      const role=n.name+'.'+f0;
      const value=ptr(n,f0);
      if(value===null){mark(role,'notScalarPointer');continue;}
      if(value===0){mark(role,'null');continue;}
      const peer=N.get(value);if(peer){mark(role,'resolved');add(roleKinds,role+'→'+peer.name);continue;}
      assert(unresolved.has(n.index+':'+f0+':'+value));
      mark(role,'unresolved');
      const f=suffix(n,f0);
      (sample[role]??=[]).push([n.index,value,f.start,f.end]);
   }
 }
 const missed={};
 const missTargets=new Set();
 for(const a of g.unresolved){
   const n=N.get(a.from);
   assert(n&&!N.has(a.target));
   add(missed,n.name+'.'+a.field);
   missTargets.add(a.target);
 }
 const rawPointers={};
 for(const f of g.spans){
   if(f.kind!=='p'||!f.node)continue;
   const n=N.get(f.node);
   assert(n&&f.start>=n.start&&f.end<=n.end);
   if(f.start===f.end){assert(f.value===null||(Array.isArray(f.value)&&f.value.length===0));add(rawPointers,'nonTransmitted');continue;}
   let p=f.start;
   for(const v of Array.isArray(f.value)?f.value:[f.value]){
     const a=read16(p);p+=2;assert(a!==0);
     let n0=a-1;
     if(a<0){const c=read16(p);assert(c>0);p+=2;n0=c*32767-a-1;add(rawPointers,'fourByte');}
     else add(rawPointers,'twoByte');
     assert(n0===v);
     if(!v){add(rawPointers,'literalNull');continue;}
     add(rawPointers,N.has(v)?'resolved':'unresolved');
   }
   assert(p===f.end);
 }
 const nullEdges={},finAlternatives={};
 const edgeExamples=[];
 for(const n of g.nodes){
   if(n.type!==16||ptr(n,'curve')!==0)continue;
   const f=N.get(ptr(n,'fin')),r=N.get(ptr(f,'other'));
   const ref=(t,key)=>ptr(t,key);
   let status='no complete reciprocal pair';
   if(f?.type===17&&r?.type===17&&r.index!==f.index&&ref(r,'other')===f.index&&ref(f,'edge')===n.index&&ref(r,'edge')===n.index){
     const override=[f,r].map(u=>ref(u,'curve'));
     status='reciprocal:'+override.filter(x=>x!==null&&x!==0).length+' nonzero FIN curves';
     if(override.includes(null))status+=' with omitted slot';
     for(const fin of [f,r]){
       const trim=N.get(ref(fin,'curve')),root=N.get(ref(trim,'basis_curve'));
       const loop=N.get(ref(fin,'loop')),face=N.get(ref(loop,'face')),surface=N.get(ref(face,'surface'));
       const result=[trim?.name??'no curve',root?.name??'no basis',ref(trim,'owner')===fin.index?'own trim':'other owner',
         loop?.type===15&&face?.type===14&&surface?'literal face route':'no face route'];
       if(root?.name==='SP_CURVE'&&surface)result.push(ref(root,'surface')===surface.index?'same SP_CURVE surface':'different SP_CURVE surface');
       add(finAlternatives,result.join('|'));
     }
   }
   add(nullEdges,status);
   edgeExamples.push([n.index,status]);
 }
 out.push({h,group,code:q.code,cfg,stream:d.indexOf(e),expandedDigest:sha(bytes),primaryFaceCount:q.primaryFaces,
   rawFaceCount:firstTypes.FACE??0,counts:count,unresolved:missed,unresolvedTargets:missTargets.size,roleKinds,sample,rawPointers,nullEdges,finAlternatives,edgeExamples,types:[...ts].sort()});
