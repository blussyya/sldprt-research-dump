function probe(bytes,g){
 assert(g&&g.terminated&&g.consumed===g.total&&!g.header.littleEndian);
 const N=new Map(g.nodes.map(x=>[x.index,x])),S=new Map(g.spans.map(x=>[x.node+':'+x.label,x]));
 function at(n,k){
    if(!n)return undefined;
    const a=S.get(n.index+':'+n.name+'.'+k);
    if(!a){assert(!Object.hasOwn(n.values,k));return undefined;}
    assert(a.kind==='p'&&a.start>=n.start&&a.end<=n.end);
    const x=bytes.readInt16BE(a.start),v=x>0?x-1:bytes.readInt16BE(a.start+2)*32767-x-1;
    assert(a.end-a.start===(x>0?2:4)&&v===n.values[k]);
    if(!v)return undefined;
    const y=N.get(v);assert(y);return y;
 }
 function raw(n,k,kind){
    const a=S.get(n.index+':'+n.name+'.'+k);
    assert(a?.kind===kind&&a.start>=n.start&&a.end<=n.end&&(a.end-a.start)%8===0);
    return [a.start,a.end,bytes.subarray(a.start,a.end).toString('hex')];
 }
 function sense(n){
    const s=S.get(n.index+':'+n.name+'.sense');assert(s.kind==='c'&&s.end-s.start===1);
    const c=String.fromCharCode(bytes[s.start]);assert(c===n.values.sense&&'+-'.includes(c));return c;
 }
 const [B,...rest]=g.nodes.filter(x=>x.name==='BODY'),R=at(B,'region'),H=at(R,'shell'),F=at(H,'face'),P=at(F,'surface');
 assert(!rest.length&&B.values.body_type===3&&R?.name==='REGION'&&R.values.type==='V'&&at(R,'body')===B&&!at(R,'next'));
 assert(H?.name==='SHELL'&&at(H,'region')===R&&at(H,'body')===B&&!at(H,'next')&&at(H,'front_face')===F);
 assert(F?.name==='FACE'&&at(F,'shell')===H&&at(F,'front_shell')===H&&!at(F,'next')&&!at(F,'next_front')&&P?.name==='PLANE');
 const loops=[],seenE=new Map(),seenV=new Set(),seenFin=new Set();
 const paired=g.nodes.filter(n=>n.name==='FIN');
 for(let l=at(F,'loop');l;l=at(l,'next')){
    assert(l.name==='LOOP'&&at(l,'face')===F&&!loops.some(x=>x.loop===l.index));
    const root=at(l,'fin'),fins=[];let a=root;
    do{
       assert(a?.name==='FIN'&&at(a,'loop')===l&&!seenFin.has(a));
       const o=at(a,'other'),e=at(a,'edge'),f=at(a,'forward');
       assert(o?.name==='FIN'&&e?.name==='EDGE'&&at(e,'owner')===B&&at(o,'other')===a&&at(o,'edge')===e&&
          sense(o)!==sense(a)&&[a,o].includes(at(e,'fin'))&&paired.filter(z=>at(z,'edge')===e).length===2);
       assert(f?.name==='FIN'&&at(f,'backward')===a&&at(at(f,'other'),'vertex')===at(a,'vertex'));
       seenFin.add(a);seenFin.add(o);seenE.set(e.index,e);
       function point(z){
          const v=at(z,'vertex'),q=at(v,'point');
          assert(v?.name==='VERTEX'&&at(v,'owner')===B&&q?.name==='POINT'&&at(q,'owner')===v);
          seenV.add(v.index);
          return {id:q.index,vertex:v.index,raw:raw(q,'pvec','v')};
       }
       const c=at(e,'curve'),t=at(a,'curve'),oC=at(o,'curve');
       const q={edge:e.index,fin:a.index,peer:o.index,points:[point(o),point(a)],finSense:sense(a),
           oppositeUnlooped:['loop','forward','backward'].every(k=>!at(o,k)),oppositeCurve:oC?.name??null,
           primary:c?.name??null,ownTrim:t?.name??null};
       fins.push(q);
       if(c?.name==='LINE')q.line=['pvec','direction'].map(k=>raw(c,k,'v'));
       if(c?.name==='TRIMMED_CURVE'){
          const b=at(c,'basis_curve');q.wrapper={owner:at(c,'owner')===e,basis:b?.name??null,
             sense:sense(c),params:['parm_1','parm_2'].map(k=>raw(c,k,'f')),xyz:['point_1','point_2'].map(k=>raw(c,k,'v'))};
          if(b?.name==='LINE')q.wrapper.line=['pvec','direction'].map(k=>raw(b,k,'v'));
       }
       if(c?.name==='CIRCLE')q.circle=[...['centre','normal','x_axis'].map(k=>raw(c,k,'v')),raw(c,'radius','f')];
       if(t?.name==='TRIMMED_CURVE'){
          assert(at(t,'owner')===a);
          const b=at(t,'basis_curve'),bc=at(b,'b_curve'),nc=at(bc,'nurbs');
          assert(b?.name==='SP_CURVE'&&at(b,'surface')===P&&bc?.name==='B_CURVE'&&nc?.name==='NURBS_CURVE');
          const k=at(nc,'knots'),m=at(nc,'knot_mult'),cv=at(nc,'bspline_vertices');
          assert(k.name==='KNOT_SET'&&m.name==='KNOT_MULT'&&cv.name==='BSPLINE_VERTICES');
          q.spline={d:nc.values.degree,n:nc.values.n_vertices,dim:nc.values.vertex_dim,periodic:nc.values.periodic,
             rational:nc.values.rational,nKnots:nc.values.n_knots,knots:raw(k,'knots','f'),mult:m.values.mult,c:raw(cv,'vertices','f'),
             trimSense:sense(t),spSense:sense(b),basisSense:sense(bc),
             params:['parm_1','parm_2'].map(k=>raw(t,k,'f')),xyz:['point_1','point_2'].map(k=>raw(t,k,'v'))};
       }
       a=f;
    }while(a!==root);
    loops.push({loop:l.index,fins});
 }
 assert(loops.length===1);
 assert(g.nodes.filter(x=>x.name==='EDGE'&&at(x,'owner')===B).every(x=>seenE.has(x.index)));
 assert(g.nodes.filter(x=>x.name==='VERTEX'&&at(x,'owner')===B).every(x=>seenV.has(x.index)));
 assert(g.nodes.filter(x=>x.name==='LOOP'&&at(x,'face')===F).length===loops.length&&seenFin.size===paired.length);
 function roster(start,name,seen){
    const found=new Set();let n=start,prev;
    while(n&&!found.has(n.index)){
       if(n.name!==name||at(n,'owner')!==B||at(n,'previous')!==prev)return false;
       found.add(n.index);prev=n;n=at(n,'next');
    }
    return !n&&found.size===seen.size&&[...found].every(i=>seen.has(i));
 }
 const fullEdgeRoster=roster(at(B,'edge'),'EDGE',seenE),fullVertexRoster=roster(at(B,'vertex'),'VERTEX',seenV);
 const completeFaceAndLoopRoster=g.nodes.filter(n=>n.name==='FACE').length===1&&g.nodes.filter(n=>n.name==='LOOP').length===1;
 return {fullEdgeRoster,fullVertexRoster,completeFaceAndLoopRoster,body:B.index,face:F.index,faceId:F.values.node_id,plane:P.index,faceSense:sense(F),planeSense:sense(P),
       frame:['pvec','normal','x_axis'].map(k=>raw(P,k,'v')),loops};
}
