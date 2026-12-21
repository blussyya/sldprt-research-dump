const scope=new Map(JSON.parse(fs.readFileSync(process.env.PICK)).map(q=>[key(q.h,q.stream,q.frame),q]));
function inspect(xt,g,t,proof){
 const q=scope.get(key(proof.h,proof.stream,proof.frame));assert(q);
 assert.equal(q.expandedDigest,proof.expandedDigest);assert.equal(q.streamDigest,proof.streamDigest);
 assert.equal(q.config,proof.config);assert.equal(q.code,proof.code);
 /* HELPERS */
 const out=[];
 const exact=(n,k,w,kind)=>{
    assert(bind(n));
    const s=span(n,k);assert(s?.kind===kind&&s.start>=n.start&&s.end<=n.end&&(s.end-s.start)%8===0);
    if(w!==null)assert.equal(s.end-s.start,w);
    const p=Array.isArray(s.value)?s.value.flat():[s.value];
    assert.equal(p.length*8,s.end-s.start);
    for(const [i,x]of p.entries()){
       const at=s.start+i*8,bits=xt.readBigUInt64BE(at);
       assert(Object.is(x,bits===0xc2bc928f996e0000n?null:xt.readDoubleBE(at)));
    }
    return [s.start,s.end,xt.subarray(s.start,s.end).toString('hex')];
 };
 const finCurveSlot=n=>{
    const s=span(n,'curve');
    if(!s)return ['omitted',null];
    assert(s.kind==='p'&&s.start>=n.start&&s.end<=n.end);
    if(s.end-s.start===2&&xt.readUInt16BE(s.start)===1){
       assert(n.values.curve===0||n.values.curve===null);
       return ['literal null',null];
    }
    const p=ptr(n,'curve',1)?.[0], x=p?N.get(p[2]):null;
    return x&&bind(x)?['typed nonnull',x.name]:['unresolved',null];
 };
 for(const w of q.rows){
    const id=w.curve,curve=N.get(id),chart=N.get(w.chart),data=N.get(w.companion);
    assert(curve?.type===38&&chart?.type===40&&data?.name==='INTERSECTION_DATA');
    assert([curve,chart,data].every(bind));
    for(const [target,field]of [[chart,'chart'],[data,'intersection_data']]){
       const incoming=g.nodes.flatMap(n=>n.pointers.filter(p=>p.target===target.index).map(p=>[n.index,p.field]));
       assert.deepEqual(incoming,[[id,field]]);
       assert.equal(ptr(curve,field,1)[0][2],target.index);
    }
    assert.equal(checked(data,'uv_type',1,'u')[2],4);
    assert.equal(checked(chart,'chart_count',4,'d')[2],w.chartRows);
    assert.equal(chart.length,w.chartRows);assert(w.chartRows>=2);
    const support=ptr(curve,'surface',2).map(x=>N.get(x[2]));
    assert.deepEqual(support.map(x=>x.name),w.family);
    assert(support[0].index!==support[1].index&&support.every(bind));
    const sSlot=w.family.indexOf('B_SURFACE'),cSlot=1-sSlot;
    const spline=support[sSlot], cy=support[cSlot];
    const sf=N.get(ptr(spline,'owner',1)?.[0][2]);
    const splineFace=sf?.name==='FACE'&&bind(sf)&&ptr(sf,'surface',1)?.[0][2]===spline.index?sf.index:null;
    const cf=N.get(ptr(cy,'owner',1)?.[0][2]);
    const cylinderFace=cf?.name==='FACE'&&bind(cf)&&ptr(cf,'surface',1)?.[0][2]===cy.index?cf.index:null;
    const xyz=exact(chart,'hvec',24*w.chartRows,'h');
    const payload=span(data,'values');
    assert(payload?.kind==='f'&&(w.fieldStart===null||payload.start===w.fieldStart)&&payload.end<=data.end);
    assert(w.residual.every(([a,z])=>a>=payload.start&&z<=payload.end&&
         (a-payload.start)%8===0&&(z-a)%8===0));
    const extra=(payload.end-payload.start)/8-4*w.chartRows;
    const L=['start','end'].map(k=>{
       const a=ptr(curve,k,1)?.[0], l=a?N.get(a[2]):null;
       if(l?.name!=='LIMIT'||!bind(l))return null;
       const role=checked(l,'type',1,'c');if(!role)return null;
       const v=span(l,'hvec');return {id:l.index,type:role[2],xyz:v&&exact(l,'hvec',null,'h')};
    });
    assert.equal(extra,0);
    const ownerRef=ptr(curve,'owner',1)?.[0],e=ownerRef?N.get(ownerRef[2]):null;
    let edge=null;
    if(e?.name==='EDGE'&&bind(e)&&ptr(e,'curve',1)?.[0][2]===curve.index){
       const f=N.get(ptr(e,'fin',1)?.[0][2]),m=f?N.get(ptr(f,'other',1)?.[0][2]):null;
       const b=N.get(ptr(e,'owner',1)?.[0][2]);
       if(f?.name==='FIN'&&m?.name==='FIN'&&b?.name==='BODY'&&[f,m,b].every(bind)
          &&ptr(m,'other',1)?.[0][2]===f.index&&[f,m].every(x=>ptr(x,'edge',1)?.[0][2]===e.index)
          &&checked(f,'sense',1,'c')?.[2]==='+'&&checked(m,'sense',1,'c')?.[2]==='-'){
          const p=[f,m].map(x=>{
             const v=N.get(ptr(x,'vertex',1)?.[0][2]);
             if(v?.name!=='VERTEX'||!bind(v)||ptr(v,'owner',1)?.[0][2]!==b.index)return null;
             const p=N.get(ptr(v,'point',1)?.[0][2]);
             if(p?.name!=='POINT'||!bind(p)||ptr(p,'owner',1)?.[0][2]!==v.index)return null;
             return {id:p.index,fin:x.index,vertex:v.index,curveSlot:finCurveSlot(x),
                     xyz:exact(p,'pvec',24,'v')};
          });
          edge={id:e.index,body:b.index,fins:[f.index,m.index],points:p};
       }
    }
    const owner=ownerRef?N.get(ownerRef[2]):null;
    const ownerKind=owner&&bind(owner)?[owner.index,owner.name]:null;
    let alternate=null;
    if(owner?.name==='FIN'&&bind(owner)&&ptr(owner,'curve',1)?.[0][2]===id){
       const E=N.get(ptr(owner,'edge',1)?.[0][2]), peer=N.get(ptr(owner,'other',1)?.[0][2]);
       if(E?.name==='EDGE'&&peer?.name==='FIN'&&bind(E)&&bind(peer)&&ptr(peer,'other',1)?.[0][2]===owner.index
          &&ptr(peer,'edge',1)?.[0][2]===E.index){
          alternate=[owner.index,peer.index,E.index];
       }
    }
    const cylinder={id:cy.index,o:exact(cy,'pvec',24,'v'),a:exact(cy,'axis',24,'v'),
                    x:exact(cy,'x_axis',24,'v'),r:exact(cy,'radius',8,'f')};
    out.push({curve:id,chart:chart.index,data:data.index,count:w.chartRows,xyz,edge,limits:L,cylinder,
              splineFace,cylinderFace,ownerKind,alternate,support:support.map(x=>[x.index,x.name]),sSlot,cSlot,
              residual:w.residual,fieldStart:payload.start});

 }
 return {curves:out};
}
