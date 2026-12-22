   function incident(id){
      const V=N.get(id);
      assert(V?.name==='VERTEX'&&get(V,'owner')===B);
      const possible=g.nodes.filter(f=>f.name==='FIN'&&pointer(f,'vertex')?.value===id);
      const r=get(V,'fin','FIN');
      const seen=new Set(),hold=[],edge=[],edgeKinds=[],circle=[],loops=new Map(),faceLoops=new Map(),surface=new Map();
      let f=r;
      while(f&&!seen.has(f.index)){
         const o=get(f,'other','FIN'),E0=get(f,'edge','EDGE');
         if(get(f,'vertex')!==V||get(E0,'owner')!==B||!o||get(o,'other')!==f||get(o,'edge')!==E0)
            return {refusal:'broken edge or vertex chain',seen:[...seen]};
         seen.add(f.index);
         const cv=get(E0,'curve');
         edgeKinds.push([E0.index,cv?.index??null,cv?.name??null,[f.index,o.index],[f.values.curve,o.values.curve],[f.values.loop,o.values.loop],cv?.values.surface??null]);
         if(cv?.name==='CIRCLE'&&get(cv,'owner')===E0&&f.values.curve===0&&o.values.curve===0){
            const pos=raw(cv,'centre',24),n0=raw(cv,'normal',24),x=raw(cv,'x_axis',24),rr=raw(cv,'radius',8);
            if(!pos||!n0||!x||!rr)return {refusal:'circle extent',seen:[...seen]};
            circle.push([E0.index,cv.index,[f.index,o.index],pos.toString('hex'),n0.toString('hex'),x.toString('hex'),rr.toString('hex')]);
         }

         if(cv?.name==='LINE'&&get(cv,'owner')===E0&&f.values.curve===0&&o.values.curve===0){
           const p=raw(cv,'pvec',24),d=raw(cv,'direction',24);
           if(!p||!d)return {refusal:'line extent',seen:[...seen]};
           edge.push([E0.index,cv.index,p.toString('hex'),d.toString('hex')]);
         }
         for(const x of [f,o]){
           const a=get(x,'loop','LOOP'),H0=get(a,'face','FACE');
           if(!a){
             if(pointer(x,'loop')?.value===0){hold.push([x.index,'unlooped FIN']);continue;}
             return {refusal:'unresolved loop',seen:[...seen]};
           }
           const sh=get(H0,'shell','SHELL'),reg=get(sh,'region','REGION'),T0=get(H0,'surface');
           if(!a||!H0||!sh||!reg||get(reg,'body')!==B||!T0)
             return {refusal:'actual face or BODY scope',seen:[...seen]};
           let q0=get(a,'fin','FIN');
           const checked=new Set();const linkedUses=[];
           while(q0&&!checked.has(q0.index)){
             if(get(q0,'loop')!==a)break;
             checked.add(q0.index);
             const n0=get(q0,'edge','EDGE'),curve0=get(n0,'curve');
             if(!n0||!curve0)break;
             linkedUses.push([q0.index,n0.index,curve0.index,...[q0,curve0,H0,T0].map(t=>{
               const k=raw(t,'sense',1)?.toString();return k??null;
             })]);
             const q1=get(q0,'forward','FIN');
             if(get(q1,'backward')!==q0)break;
             q0=q1;
           }
           if(!checked.has(x.index)||q0!==get(a,'fin','FIN'))
              return {refusal:'actual FIN not on complete loop',seen:[...seen]};
           loops.set(a.index,[a.index,H0.index,T0.index,linkedUses]);
           const roster=g.nodes.filter(l=>l.name==='LOOP'&&get(l,'face')===H0);
           const todo=new Set();
           let z0=get(H0,'loop','LOOP');
           while(z0&&!todo.has(z0.index)&&get(z0,'face')===H0){todo.add(z0.index);z0=get(z0,'next','LOOP');}
           if(z0||todo.size!==roster.length||roster.some(k=>!todo.has(k.index)))
              return {refusal:'incomplete FACE loop roster',seen:[...seen]};
           faceLoops.set(H0.index,[H0.index,[...todo].sort((a,b)=>a-b)]);
           let v0=[];
           if(T0.name==='PLANE'){
              if(get(T0,'owner')!==H0){hold.push([T0.index,'shared plane ownership']);continue;}
              const ps=raw(T0,'pvec',24),ns=raw(T0,'normal',24);
              if(!ps||!ns)return {refusal:'plane extent',seen:[...seen]};
              v0=[ps.toString('hex'),ns.toString('hex')];
           }
           if(T0.name==="CYLINDER"){
              const own=get(T0,'owner','FACE');
              let kind='direct';
              if(own!==H0){
                 kind='verified shared ring';
                 const all=g.nodes.filter(k=>k.name==='FACE'&&get(k,'surface')===T0);
                 const guarded=new Set();
                 let current=own;
                 while(current&&!guarded.has(current.index)){
                    const sn=get(current,'next_on_surface','FACE'), shell=get(current,'shell','SHELL');
                    const region=get(shell,'region','REGION');
                    if(get(current,'surface')!==T0||get(region,'body')!==B||!sn||
                         get(sn,'previous_on_surface','FACE')!==current)break;
                    guarded.add(current.index);current=sn;
                 }
                 if(current!==own||all.length<2||guarded.size!==all.length||
                      !guarded.has(H0.index)||all.some(v=>!guarded.has(v.index))){
                    hold.push([T0.index,'shared cylinder ring not verified']);
                    continue;
                 }
              }
              const os=raw(T0,"pvec",24),as=raw(T0,"axis",24),rs=raw(T0,"radius",8);
              if(!os||!as||!rs)return {refusal:"cylinder extent",seen:[...seen]};
              v0=[os.toString("hex"),as.toString("hex"),rs.toString("hex"),kind];
           }
           surface.set(H0.index,[H0.index,T0.index,T0.name,...v0]);
         }
         f=get(f,'next_at_vx','FIN');
      }
      if((f&&f!==r)||seen.size!==possible.length||possible.some(x=>!seen.has(x.index)))
        return {refusal:'incomplete counted vertex chain',seen:[...seen]};
      return {refusal:null,seen:[...seen],hold,edge,edgeKinds,circle,loops:[...loops.values()],faceLoops:[...faceLoops.values()],surface:[...surface.values()].sort((a,b)=>a[0]-b[0])};
   }
