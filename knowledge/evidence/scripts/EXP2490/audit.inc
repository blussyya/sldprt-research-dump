 const pin=pinned.get(h);
 assert(pin&&pin.group===group&&pin.cfg===cfg&&pin.code===q.code&&sha(bytes)===pin.expandedDigest&&d.indexOf(e)===pin.stream);
 const get=(r,k)=>N.get(ptr(r,k));
 function words(n,k,size){
    if(!n)return null;
    const s=suffix(n,k);if(!s)return null;
    const V=[n.values[k]].flat();
    assert(V.length===size&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===size*8);
    return V.map((val,i)=>{
        const raw=Buffer.from(bytes.subarray(s.start+8*i,s.start+8*i+8));if(g.header.littleEndian)raw.reverse();
        const bits=raw.toString('hex'),r=raw.readDoubleBE();
        assert(bits==='c2bc928f996e0000'?val===null:Object.is(val,r));
        return {bits,offset:s.start+8*i,state:bits==='c2bc928f996e0000'?'literal null':Number.isFinite(r)?'finite':'nonfinite'};
    });
 }
 function vertex(f,body){
    const a=ptr(f,'vertex'),V=get(f,'vertex'),P0=get(V,'point');
    if(a===0)return {vertex:null,state:'literal null vertex'};
    if(V?.name!=='VERTEX'||get(V,'owner')!==body||P0?.name!=='POINT'||get(P0,'owner')!==V)
       return {vertex:a,state:'missing direct owned point'};
    return {vertex:a,point:P0.index,state:'bound',xyz:words(P0,'pvec',3),word:words(V,'tolerance',1)?.[0]??null};
 }
 function sense(n){
    const z=suffix(n,'sense');
    if(!z)return null;
    assert(z.kind==='c'&&z.end===z.start+1&&z.start>=n.start&&z.end<=n.end);
    const ch=String.fromCharCode(bytes[z.start]);assert(ch===n.values.sense&&(ch==='+'||ch==='-'));
    return {ch,offset:z.start};
 }
 function i16(n,k){
    const s=suffix(n,k);if(!s)return null;
    assert(s.end-s.start===2&&s.start>=n.start&&s.end<=n.end);
    const v=g.header.littleEndian?bytes.readInt16LE(s.start):bytes.readInt16BE(s.start);
    assert(v===n.values[k]);return v;
 }
 const es=[];
 for(const E0 of g.nodes.filter(n=>n.name==='EDGE'&&ptr(n,'curve')===0)){
    const f=get(E0,'fin'),o=get(f,'other'),body=get(E0,'owner');
    assert(f?.name==='FIN'&&o?.name==='FIN'&&f!==o&&get(o,'other')===f&&get(f,'edge')===E0&&get(o,'edge')===E0&&body?.name==='BODY');
    es.push({edge:E0.index,body:body.index,terms:[f,o].map(v=>{
       const L=get(v,'loop'),F=get(L,'face'),T=get(v,'curve'),S=get(T,'basis_curve'),H=get(F,'surface');
       assert(L?.name==='LOOP'&&F?.name==='FACE'&&T?.name==='TRIMMED_CURVE'&&get(T,'owner')===v&&S?.name==='SP_CURVE'&&H);
       const B=get(S,'b_curve'),U=get(B,'nurbs');
       assert(B?.name==='B_CURVE'&&U?.name==='NURBS_CURVE');
       return {fin:v.index,face:F.index,host:H.index,hostType:H.name,savedHost:ptr(S,'surface'),trim:T.index,sp:S.index,bCurve:B.index,
               sense:[sense(v),sense(T),sense(S),sense(B)],degree:i16(U,'degree'),vertex:vertex(v,body),
               trimXYZ:['point_1','point_2'].map(k=>words(T,k,3)),parameter:['parm_1','parm_2'].map(k=>words(T,k,1)?.[0]??null)};

    })});
 }
 out.push({h,group,cfg,code:q.code,expandedDigest:pin.expandedDigest,stream:pin.stream,edges:es});
