function sector(x,g,N,body,M,F,E,V,faces,top){
 const sp=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function ptr(n,k){
    const s=sp.get(n.index+':'+n.name+'.'+k);assert(s?.kind==='p');
    const a=x.readInt16BE(s.start), v=a>0?a-1:x.readInt16BE(s.start+2)*32767-a-1;
    assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k]);return v;
 }
 function raw(n,k,width=3){
    const s=sp.get(n.index+':'+n.name+'.'+k),vs=[n.values[k]].flat();
    assert(vs.length===width&&s.end-s.start===8*width);
    return vs.map((v,i)=>{assert(Number.isFinite(v)&&Object.is(x.readDoubleBE(s.start+8*i),v));return exact(v);});
 }
 const sq=a=>dot(a,a),zero=a=>!a.some(Boolean),plus=(a,b)=>a.map((x,i)=>x+b[i]),scale=(a,s)=>a.map(x=>x*BigInt(s));
 const sameSet=(a,b)=>a.length===b.length&&new Set(a).size===a.length&&new Set(b).size===b.length&&a.every(q=>b.includes(q));
 const flip=a=>a.map(x=>-x);
 const cylinder=faces.find(f=>f.surface==='cylinder'), meridian=faces.find(f=>f.surface==='plane'&&f.loops[0].length===4),
       caps=faces.filter(f=>f.surface==='plane'&&f.loops[0].length===2);
 assert(cylinder&&meridian&&caps.length===2&&faces.length===4&&faces.every(f=>f.loops.length===1)&&!Object.keys(top.failures).length);
 function verifyFace(config){
    const F0=N.get(config.face),S=N.get(ptr(F0,'surface')),loop=N.get(ptr(F0,'loop'));
    assert(F0.type===14&&loop.type===15&&ptr(loop,'face')===F0.index&&ptr(loop,'next')===0);
    assert(g.nodes.filter(n=>n.type===15&&n.values.face===F0.index).length===1);
    const L=config.loops[0];
    assert(g.nodes.filter(n=>n.type===17&&n.values.loop===loop.index).length===L.length&&ptr(loop,'fin')===L[0].fin);
    return {face:F0,S,loop};
 }
 function vertex(id){
    const v=N.get(id),p=N.get(ptr(v,'point'));
    assert(v.type===18&&ptr(v,'owner')===body.ptr&&p.type===29&&ptr(p,'owner')===v.index);
    return raw(p,'pvec');
 }
 function endpoints(r){
    const f=N.get(r.fin),e=N.get(ptr(f,'edge')),other=N.get(ptr(f,'other')),c=N.get(ptr(e,'curve'));
    assert(c.index===r.curve&&ptr(c,'owner')===e.index&&ptr(e,'owner')===body.ptr);
    assert(ptr(other,'edge')===e.index&&ptr(other,'other')===f.index&&ptr(f,'curve')===0&&ptr(other,'curve')===0);
    assert([f.index,other.index].includes(ptr(e,'fin'))&&sense(f.values.sense)===-sense(other.values.sense));
    const a=ptr(other,'vertex'),b=ptr(f,'vertex');
    assert(a&&b&&a!==b&&sameSet([a,b],r.vertices));
    const A=vertex(a),B=vertex(b);
    return {a,b,A,B,f,c,other,e};
 }
 const cy=verifyFace(cylinder),m=verifyFace(meridian);
 assert(cy.S.type===51&&m.S.type===50);
 const axis=raw(cy.S,'axis'),base=raw(cy.S,'pvec'),[R]=raw(cy.S,'radius',1),cx=raw(cy.S,'x_axis');
 const mx=raw(m.S,'x_axis'),MN=scale(raw(m.S,'normal'),sense(m.face.values.sense)*sense(m.S.values.sense)),MO=raw(m.S,'pvec');
 const unit=exact(1)**2n;
 assert([axis,cx,MN,mx].every(v=>sq(v)===unit)&&dot(axis,cx)===0n&&R>0n&&dot(MN,mx)===0n);
 assert(dot(MN,axis)===0n&&dot(MN,subtract(base,MO))===0n);
 assert(sense(cy.face.values.sense)*sense(cy.S.values.sense)===1);
 const leaf=check(M.faces.find(f=>F.get(f.id).index===m.face.index),M,N,F,E,V);
 assert(leaf.contain.status==='strict geometric containment'&&leaf.loops[0].finCount===4&&leaf.loops[0].winding===1);
 const capData=caps.map(c=>{
    const b=verifyFace(c);assert(b.S.type===50);
    const [arc,chord]=['CIRCLE','LINE'].map(kind=>c.loops[0].find(r=>r.curveType===kind)).map(endpoints);
    assert(arc.a===chord.b&&arc.b===chord.a);
    const N0=scale(raw(b.S,'normal'),sense(b.face.values.sense)*sense(b.S.values.sense));
    const C=raw(arc.c,'centre'),n=raw(arc.c,'normal'),v=raw(arc.c,'x_axis'),[r]=raw(arc.c,'radius',1);
    const P0=raw(b.S,'pvec'),p=raw(b.S,'x_axis');
    assert([N0,p,n,v].every(w=>sq(w)===unit)&&dot(N0,p)===0n&&dot(n,v)===0n&&r===R);
    assert(zero(cross(N0,axis))&&zero(cross(n,axis))&&zero(cross(subtract(C,base),axis)));
    assert(dot(N0,subtract(C,P0))===0n&&dot(MN,subtract(C,MO))===0n);
    const u=subtract(arc.A,C), w=subtract(arc.B,C);
    assert(zero(plus(u,w))&&sq(u)===R*R&&dot(axis,u)===0n&&dot(MN,u)===0n);
    const cs=sense(arc.c.values.sense)*sense(arc.f.values.sense), tangent=scale(cross(n,u),cs);
    const side=sign(dot(MN,tangent)),orientation=sign(dot(n,N0))*cs;
    assert(sign(dot(MN,flip(tangent)))===-side);
    if(side!==-1||orientation!==1)return {failure:'native semicircle direction',face:c.face,side,orientation};
    return {c,b,C,N0,arc,chord,side,orientation};
 });
 if(capData.some(q=>q.failure))return {status:'refused',capDirection:capData.map(q=>q.failure?q:{face:q.c.face,side:q.side,orientation:q.orientation})};
 const [a,b]=capData, T=subtract(b.C,a.C);
 assert(!zero(T)&&zero(cross(T,axis))&&dot(a.N0,T)<0n&&dot(b.N0,T)>0n);
 const generators=cylinder.loops[0].filter(r=>r.curveType==='LINE').map(endpoints);
 assert(generators.length===2&&sameSet(cylinder.loops[0].map(r=>r.edge),[a.arc.e.index,b.arc.e.index,...generators.map(r=>r.e.index)]));
 const cn=(r)=>[r.a,r.b];
 const joins=[];
 for(const gen of generators){
    const below=cn(gen).find(id=>cn(a.arc).includes(id)),above=cn(gen).find(id=>cn(b.arc).includes(id));
    assert(below&&above&&zero(subtract(subtract(vertex(above),vertex(below)),T)));
    joins.push([gen.e.index,below,above]);
 }
 assert(new Set(joins.map(j=>j[1])).size===2&&new Set(joins.map(j=>j[2])).size===2);
 assert(sameSet(meridian.loops[0].map(r=>r.edge),[a.chord.e.index,b.chord.e.index,...joins.map(j=>j[0])]));
 const lineEdges=[a.chord,b.chord,...generators];
 for(const e of lineEdges){
   const t=sense(e.f.values.sense)*sense(e.c.values.sense),o=raw(e.c,'pvec'),d=raw(e.c,'direction');
   assert(!zero(d)&&zero(cross(subtract(e.A,o),d))&&zero(cross(subtract(e.B,o),d))&&sign(dot(subtract(e.B,e.A),d))===t);
 }
 assert(top.vertexLinks.interiorCycle===4&&top.regionShells.length===2);
 assert(M.bodies.length===1&&M.bodies[0].regions.length===2);
 assert(top.regions===2&&top.shells===2&&g.nodes.filter(n=>n.type===16&&ptr(n,'owner')===body.ptr).length===6);
 const [solid,voidRegion]=['solid','void'].map(k=>M.bodies[0].regions.find(q=>q.type===k));
 assert(solid?.shells.length===1&&voidRegion?.shells.length===1);
 const ss=solid.shells[0],vs=voidRegion.shells[0];
 assert(!ss.reversed.length&&!vs.faces.length&&sameSet(ss.faces,vs.reversed)&&sameSet(ss.faces,faces.map(f=>f.stored)));
 return {status:'exact native half-cylinder',body:body.ptr,cylinder:cylinder.face,meridian:meridian.face,
         solidShell:ss.index,exteriorShell:vs.index,faceCount:4,edgeCount:6,vertexCount:4,
         caps:capData.map(q=>[q.c.face,q.arc.e.index,q.arc.f.index,q.arc.other.index,q.chord.e.index,q.side,q.orientation]),
         joins,oppositeSemicircleRefused:true,worldOrOtherPlacementApplied:false};
}
