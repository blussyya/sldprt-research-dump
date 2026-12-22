 const pin=pinned.get(h);
 assert(pin&&pin.group===group&&pin.cfg===cfg&&pin.code===q.code&&sha(bytes)===pin.expandedDigest&&d.indexOf(e)===pin.stream);
 const get=(r,k)=>N.get(ptr(r,k));
 function field(n,k){
   const s=suffix(n,k);
   const value=ptr(n,k);
   if(!s)assert(value===null);
   if(s)assert(value!==null);
   return {value,raw:s?bytes.subarray(s.start,s.end).toString('hex'):null};
 }
 const all=new Map(),allBody=new Map(),dangling=[];
 for(const edge of g.nodes.filter(x=>x.name==='EDGE')){
   const c=ptr(edge,'curve'),b=ptr(edge,'owner');
   if(b!==null&&b!==0){
     if(!allBody.has(b))allBody.set(b,[]);
     allBody.get(b).push(edge.index);
   }
   if(c===null||c===0)continue;
   if(!N.has(c)){dangling.push(edge.index);continue;}
   if(!all.has(c))all.set(c,[]);
   all.get(c).push(edge);
 }
 function walk(head,roster,next,last){
   const set=new Map(roster.map(x=>[x.index,x]));
   const seen=new Set();
   let n=head,previous=null,status='unresolved next';
   while(n&&set.has(n.index)&&!seen.has(n.index)){
      if(previous&&ptr(n,last)!==previous.index){status='nonreciprocal previous';break;}
      seen.add(n.index);
      previous=n;
      const v=ptr(n,next);
      if(v===0){status='null tail';break;}
      if(v===null){status='absent next';break;}
      n=N.get(v);
      if(n===head){
        status=ptr(head,last)!==previous.index?'nonreciprocal head previous':
               seen.size!==set.size?'partial head-return ring':'complete head-return ring';
        break;
      }
      if(n&&!set.has(n.index)){status='next outside co-target roster';break;}
      if(n&&seen.has(n.index)){status='returns to other member';break;}
   }
   if(!head||!set.has(head.index))status='head outside roster';
   return {status,seen:[...seen]};
 }
 const results=[];
 for(const [cid,roster] of all){
   if(roster.length<2)continue;
   const c=N.get(cid),head=get(c,'owner'),bodies=[...new Set(roster.map(x=>ptr(x,'owner')))];
   const B0=bodies.length===1?N.get(bodies[0]):null;
   const ea=walk(head,roster,'next_on_curve','previous_on_curve');
   const en=walk(head,roster,'next','previous');
   let bodyRoster=null;
   if(B0?.name==='BODY'){
     const root=get(B0,'edge'),list=allBody.get(B0.index).map(k=>N.get(k));
     bodyRoster=walk(root,list,'next','previous');
     bodyRoster={status:bodyRoster.status,reached:bodyRoster.seen.length,total:list.length,
                 rootPreviousLiteralNull:root?ptr(root,'previous')===0:null,containsAllCurveUsers:roster.every(x=>bodyRoster.seen.includes(x.index))};
   }
   results.push({curve:cid,kind:c.name,storedCurveOwner:field(c,'owner'),sameTypedBody:B0?.name==='BODY'?B0.index:null,
     carrierRing:ea,ordinaryEdgeLinksNegative:en,bodyRoster,users:roster.map(x=>({
       edge:x.index,curve:field(x,'curve'),body:field(x,'owner'),previousCarrier:field(x,'previous_on_curve'),
       nextCarrier:field(x,'next_on_curve'),previousBody:field(x,'previous'),nextBody:field(x,'next')
     }))});
 }
 out.push({h,group,cfg,code:q.code,expandedDigest:pin.expandedDigest,stream:pin.stream,danglingCurveEdges:dangling,shared:results});
