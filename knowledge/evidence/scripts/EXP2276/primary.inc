function trimPrimary(h,e,f,g,N){
 const at=(n,k)=>{rawPointer(n,k);return N.get(n.values[k]);};
 const rr=(n,k,kind)=>{
   const a=rawNode.get(n),s=a.words.get(a.node.index+':'+n.name+'.'+k);
   assert(!a.le&&s?.kind===kind&&s.start>=a.node.start&&s.end<=a.node.end&&(s.end-s.start)%8===0);
   return [s.start,s.end,a.bytes.subarray(s.start,s.end).toString('hex')];
 };
 assert(at(f,'other')===g&&at(g,'other')===f&&at(f,'edge')===e&&at(g,'edge')===e);
 assert(rawPointer(f,'curve')===0&&rawPointer(g,'curve')===0&&f.values.sense!==g.values.sense);
 assert([f,g].includes(at(e,'fin')));
 if(f.values.sense==='-')[f,g]=[g,f];
 assert(f.values.sense==='+'&&g.values.sense==='-');
 const B=at(e,'owner'),t=at(e,'curve'),c=at(t,'basis_curve');
 assert(B?.name==='BODY'&&t.name==='TRIMMED_CURVE'&&at(t,'owner')===e&&c);
 const sides=[g,f].map(x=>{
   const l=at(x,'loop'),q=at(l,'face'),S=at(q,'surface'),v=at(x,'vertex'),P=at(v,'point');
   assert(l?.name==='LOOP'&&q?.name==='FACE'&&v?.name==='VERTEX'&&P?.name==='POINT');
   assert(at(v,'owner')===B&&at(P,'owner')===v);
   const sh=at(q,'shell'),rg=at(sh,'region');
   assert((at(rg,'body')??at(sh,'body'))===B);
   const n=at(x,'forward'),m=at(x,'backward');
   assert(at(n,'backward')===x&&at(m,'forward')===x&&at(at(n,'other'),'vertex')===v);
   return {fin:x.index,face:q.index,support:S.name,surface:S.index,vertex:v.index,point:P.index,finPoint:rr(P,'pvec','v'),
      tolerance:precision(v),cylinder:S.name==='CYLINDER'?['pvec','axis','x_axis','radius'].map(k=>rr(S,k,k==='radius'?'f':'v')):null,plane:S.name==='PLANE'?['pvec','normal'].map(k=>rr(S,k,'v')):null};
 });
 const out={h,edge:e.index,frame:rawNode.get(e).frame,body:B.index,edgeWord:precision(e),trim:t.index,basis:c.index,
      basisKind:c.name,trimSense:t.values.sense,basisSense:c.values.sense,sides,
      par:['parm_1','parm_2'].map(k=>rr(t,k,'f')),xyz:['point_1','point_2'].map(k=>rr(t,k,'v'))};
 if(c.name==='LINE')out.line=['pvec','direction'].map(k=>rr(c,k,'v'));
 if(c.name==='CIRCLE')out.circle=['centre','normal','x_axis','radius'].map(k=>rr(c,k,k==='radius'?'f':'v'));
 if(c.name==='INTERSECTION'){
    const a=rawNode.get(c),s=a.words.get(a.node.index+':INTERSECTION.surface');
    assert(s?.kind==='p'&&!a.le&&s.end<=a.node.end&&s.start>=a.node.start);
    let cursor=s.start;const actual=[];
    for(const expected of a.node.values.surface){
       const x=a.bytes.readInt16BE(cursor);cursor+=2;
       let raw=x-1;if(x<0){raw=a.bytes.readInt16BE(cursor)*32767-x-1;cursor+=2;}
       assert(raw===expected&&raw>0);
       actual.push(N.get(raw+c.index-a.node.index));
    }
    assert(cursor===s.end&&actual.length===2);
    out.peerBasisSupportFields=actual.map(n=>[n?.index??null,n?.name??null]);
    out.basisPlane=actual.filter(n=>n?.name==='PLANE').map(n=>[n.index,['pvec','normal'].map(k=>rr(n,k,'v'))]);
    out.chartLinks=['chart','start','end'].map(k=>{
       const ptr=rawPointer(c,k),n=N.get(c.values[k]);assert(ptr===0||n);
       if(!n)return {role:k,status:'literalNull'};
       assert(n.name===(k==='chart'?'CHART':'LIMIT'));
       const w=rr(n,'hvec','h'),count=(w[1]-w[0])/24;
       assert(Number.isInteger(count)&&count===n.values.hvec.length);
       if(k==='chart'){
           const a=rawNode.get(n),d=a.words.get(a.node.index+':CHART.chart_count');
           assert(d?.kind==='d'&&d.end-d.start===4&&a.bytes.readInt32BE(d.start)===count&&count===n.values.chart_count);
           return {role:k,id:n.index,count,hvec:w,baseParameter:rr(n,'base_parameter','f'),
               baseScale:rr(n,'base_scale','f'),chordal:rr(n,'chordal_error','f'),angular:rr(n,'angular_error','f')};
       }
       const a=rawNode.get(n),x=a.words.get(a.node.index+':LIMIT.type'),tag=n.values.type;
       assert(x?.kind==='c'&&x.end-x.start===1&&String.fromCharCode(a.bytes[x.start])===tag);
       assert(count===({T:2,H:1,L:1})[tag]);
       return {role:k,id:n.index,tag,count,hvec:w};
    });
    out.basisBodyOwner=at(c,'owner')?.index??null;
    out.companion=at(c,'intersection_data')?.index??null;

 }
 if(c.name==='B_CURVE'){
    const a=at(c,'nurbs'),cv=at(a,'bspline_vertices'),k=at(a,'knots'),m=at(a,'knot_mult');
    assert(a.name==='NURBS_CURVE'&&cv.name==='BSPLINE_VERTICES'&&k.name==='KNOT_SET'&&m.name==='KNOT_MULT');
    const M=rawNode.get(m),s=M.words.get(M.node.index+':KNOT_MULT.mult'),Mult=m.values.mult;
    const width=(s.end-s.start)/Mult.length;
    assert(!M.le&&[1,2,4].includes(width)&&Mult.every((v,i)=>v===M.bytes.readIntBE(s.start+i*width,width)));
    out.spline={d:a.values.degree,n:a.values.n_vertices,dim:a.values.vertex_dim,declaredKnots:a.values.n_knots,
        rational:a.values.rational,periodic:a.values.periodic,closed:a.values.closed,controls:rr(cv,'vertices','f'),knots:rr(k,'knots','f'),mult:Mult};
 }
 return out;
}
