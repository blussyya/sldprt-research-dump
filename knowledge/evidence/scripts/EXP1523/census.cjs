const baseline=JSON.parse(fs.readFileSync(process.env.BASE));
const targets=new Map(baseline.map(x=>[x.h,new Set(x.rows.filter(y=>y.status==='radius word differs').map(y=>y.face))]));
assert.equal([...targets.values()].reduce((a,x)=>a+x.size,0),2225);
function maps(parsed,N){
 const H=new Set(parsed.hidden??[]);
 let next=parsed.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 const M=[];
 for(const t of [14,16,18]){
  const owner=n=>t===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
  const seen=new Set(),F=new Map();
  for(const n of parsed.nodes.filter(n=>n.type===t).sort((a,b)=>H.has(owner(a))-H.has(owner(b))||a.index-b.index)){
   const id=seen.has(n.values.node_id)?next++:n.values.node_id;seen.add(n.values.node_id);
   if(!H.has(owner(n))) F.set(id,n);
  }
  M.push(F);
 }
 return M;
}
const BITS=Buffer.alloc(8), mask=(1n<<52n)-1n;
function exact(x){
 assert(Number.isFinite(x)); BITS.writeDoubleLE(x);
 const bits=BITS.readBigUInt64LE(),e=Number((bits>>52n)&2047n);
 const n=e?((bits&mask)|(1n<<52n))<<BigInt(e-1):(bits&mask);
 return (bits>>63n)?-n:n;
}
const vec=x=>x.map(exact);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
const sign=x=>x>0?1:x<0?-1:0, sense=x=>{assert(x==='+'||x==='-');return x==='+'?1:-1;};
const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const subtract=(a,b)=>a.map((x,i)=>x-b[i]);
const zero=a=>a.every(x=>x===0n);
function check(f,M,N,F,E,V){
    const bad=(status,where)=>({face:f.id,status,where});
    const a=F.get(f.id),v=a?.values,s=N.get(v?.surface);
    if(a?.name!=='FACE'||s?.name!=='CYLINDER'||s.values.node_id!==f.surface.node)return bad('raw face or cylinder binding');
    const direction=sense(v.sense)*sense(s.values.sense);
    if((direction===1)!==f.sameSense)return bad('raw face orientation mismatch');
    const shell=N.get(v.shell||v.front_shell),body=N.get(shell?.values.body);
    if(shell?.name!=='SHELL'||body?.name!=='BODY'||body.index!==f.body)
        return bad('unverified native body owner');
    if(f.loops.length!==2)return bad('not exactly two loops');
    const raw=s.values,A=vec(raw.axis),w=vec(raw.x_axis),centre=vec(raw.pvec),R=exact(raw.radius);
    if(zero(A)||zero(w)||dot(A,w)!==0n||R<=0n)return bad('invalid exact cylinder frame');
    const visited=new Set(),visitedVertices=new Set(),rings=[];
    const measures=[],vertexFailures=[];
    let at=v.loop;
    for(let i=0;i<2;i++){
        const loop=N.get(at),g=f.loops[i];
        if(loop?.name!=='LOOP'||loop.values.face!==a.index)return bad('raw loop ownership',i);
        if(g.coedges.length!==1)return bad('not a single full-ring FIN',i);
        const fin=N.get(loop.values.fin),edge=E.get(g.coedges[0].edge),other=N.get(fin?.values.other),plus=N.get(edge?.values.fin);
        if(fin?.name!=='FIN'||fin.values.loop!==at||fin.values.forward!==fin.index||fin.values.backward!==fin.index||
           other?.name!=='FIN'||other.values.other!==fin.index||!edge||edge.index!==fin.values.edge||
           edge.index!==other.values.edge||edge.values.owner!==body.index||
           plus?.name!=='FIN'||plus.values.sense!=='+'||
           (fin.values.sense==='+'?plus.index!==fin.index:plus.index!==other.index)||
           sense(fin.values.sense)!==-sense(other.values.sense)||(fin.values.sense==='+')!==g.coedges[0].sense)
            return bad('unverified raw ring FIN or body ownership',i);
        if(visited.has(edge.index))return bad('same EDGE in both rings',i);
        visited.add(edge.index);
        const peerLoop=N.get(other.values.loop),peerFace=N.get(peerLoop?.values.face);
        if(peerLoop?.name!=='LOOP'||peerFace?.name!=='FACE'||peerFace.index===a.index||
           ![peerFace.values.shell,peerFace.values.front_shell].some(x=>N.get(x)?.values.body===body.index))
            return bad('opposite FIN owner not another face of body',i);
        const ring=M.edges.get(g.coedges[0].edge),c=N.get(edge.values.curve);
        if(ring?.tolerant||c?.name!=='CIRCLE'||ring?.curve.type!=='circle'||c.values.node_id!==ring.curve.node)
            return bad('not a direct native circle',i);
        if((sense(c.values.sense)===1)!==ring.sameSense)return bad('raw CIRCLE EDGE sense mismatch',i);
        const vertex=fin.values.vertex;
        if(vertex!==other.values.vertex)return bad('ring with distinct native endpoints',i);
        const cw=vec(c.values.x_axis),n=vec(c.values.normal),p=vec(c.values.centre),r=exact(c.values.radius);
        if(zero(n)||zero(cw)||dot(n,cw)!==0n)return bad('invalid exact circle frame',i);
        if(!zero(cross(n,A)))return bad('circle normal not exactly parallel',i);
        if(!zero(cross(subtract(p,centre),A)))return bad('circle centre not exactly coaxial',i);
        if(r<=0n)return bad('nonpositive native circle radius',i);
        if(vertex){
            if(visitedVertices.has(vertex))return bad('reused circle seam vertex',i);
            visitedVertices.add(vertex);
            if(!ring.v?.every(id=>V.get(id)?.index===vertex))return bad('unverified ring vertex binding',i);
            const rawVertex=N.get(vertex),point=N.get(rawVertex?.values.point);
            if(rawVertex?.name!=='VERTEX'||point?.name!=='POINT')return bad('unverified ring POINT binding',i);
            const d=subtract(vec(point.values.pvec),p);
            if(dot(d,n)!==0n||dot(d,d)!==r*r)vertexFailures.push(i);
        }else if(ring.v!==null)return bad('decoded vertex missing from raw ring',i);
        const distance=r>=R?r-R:R-r;
        const tol=x=>Number.isFinite(x)&&x>0 ? (distance<exact(x)?'below':distance===exact(x)?'equal':'above') : 'absent or nonpositive';
        const peer=N.get(peerFace.values.surface);
        const rawTol=x=>x===undefined||x===null?'missing':!Number.isFinite(x)?'nonfinite':x===0?'zero':x<0?'negative':'positive';
        const bodyBits=Buffer.alloc(8);bodyBits.writeDoubleLE(body.values.res_linear);
        const qv=peer?.values;
        const literalRole=!distance?null:
          peer?.name==='CONE'&&exact(qv.radius)===r ? (eq(vec(qv.pvec),p)&&!zero(vec(qv.axis))&&zero(cross(vec(qv.axis),A))?'coaxial cone reference radius at same centre':'cone reference word only'):
          peer?.name==='TORUS'&&exact(qv.major_radius)===r?'torus major word only':
          peer?.name==='TORUS'&&exact(qv.minor_radius)===r?'torus minor word only':null;
        const alternate=z=>z?.name==='CYLINDER'&&z.index!==s.index&&exact(z.values.radius)===r&&
            !zero(vec(z.values.axis))&&zero(cross(vec(z.values.axis),A))&&
            zero(cross(subtract(vec(z.values.pvec),centre),A));
        const matches=distance===0n?[]:[...F.values()].filter(t=>{
          const p=t.values;
          return [p.shell,p.front_shell].some(k=>N.get(k)?.values.body===body.index)&&alternate(N.get(p.surface));
        }).map(t=>t.values.node_id);
        let mantissa=distance,power=-1074;
        while(mantissa!==0n && mantissa%2n===0n){mantissa/=2n;power++;}
        measures.push({ordinal:i,edge:edge.values.node_id,signed:sign(r-R),gapDyadic:[mantissa.toString(),power],
          bodyResolution:tol(body.values.res_linear),faceTolerance:tol(v.tolerance),edgeTolerance:tol(edge.values.tolerance),
          vertexTolerance:tol(N.get(vertex)?.values.tolerance),peerFaceTolerance:tol(peerFace.values.tolerance),
          peerType:peer?.name??null, literalRole, bodyResolutionBits:bodyBits.toString('hex'),
          archivedStatus:[v.tolerance,edge.values.tolerance,N.get(vertex)?.values.tolerance,peerFace.values.tolerance].map(rawTol),hasRawVertex:!!vertex,opposedPeerAlternative:distance!==0n&&alternate(peer),sameBodyAlternatives:matches.sort((a,b)=>a-b)});
        const winding=sign(dot(n,A))*sense(c.values.sense)*sense(fin.values.sense)*direction;
        assert(winding);
        rings.push({ordinal:i,ring:edge.values.node_id,hasNativeSeamVertex:!!vertex,winding,
                    peerFace:peerFace.values.node_id,level:dot(subtract(p,centre),A),
                    chainDigest:hash(Buffer.from(JSON.stringify([edge.index,fin.index,other.index,at,vertex,c.index])))});
        at=loop.values.next;
    }
    if(at)return bad('raw loop chain has further loops');
    if(rings[0].level===rings[1].level)return bad('rings at same exact axial level');
    const [lower,upper]=[...rings].sort((x,y)=>sign(x.level-y.level));
    const windingGate=(a,b,d)=>(a*d===1&&b*d===-1);
    if(!windingGate(lower.winding,upper.winding,1))return bad('wrong axial boundary winding');
    const swappedAxialRolesPass=windingGate(upper.winding,lower.winding,1);
    const reversedFaceSensePass=windingGate(lower.winding,upper.winding,-1);
    assert(!swappedAxialRolesPass&&!reversedFaceSensePass);
    return {face:f.id,rawFace:a.values.node_id,body:body.index,surface:s.values.node_id,status:'strict exact annular band',
            lowerOrdinal:lower.ordinal,upperOrdinal:upper.ordinal,vertexFailures,measures,
            rings:rings.map(({level,...q})=>q),swappedAxialRolesPass,reversedFaceSensePass};
}
const out=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
    if(!targets.get(h)?.size)continue;
    const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(n=>[n.index,n])),[F,E,V]=maps(p,N);
    const rows=[];
    for(const f of M.faces)if(targets.get(h)?.has(f.id))rows.push(check(f,M,N,F,E,V));
    if(rows.length)out.push({h,group,code:q.code,config:q.sel.selected,rows});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));

