const target=new Map(JSON.parse(fs.readFileSync(process.env.POLY)).filter(x=>x.status==='exact planar line-loop refused').map(x=>[x.h,x]));
const dsub=(a,b)=>a.map((x,i)=>x-b[i]);
const zero3=x=>x.every(a=>a===0n);
function role(f,M,N,F,E,V){
 const r=check(f,M,N,F,E,V), rf=F.get(f.id),s=N.get(rf?.values.surface);
 const rows=[], flags=new Set();
 const pointsOf=(fin,other)=>[other,fin].map(x=>N.get(N.get(x.values.vertex)?.values.point));
 if(s?.name!=='PLANE'||!s.values.normal.every(Number.isFinite)||!s.values.pvec.every(Number.isFinite))
     return {status:r.status,flags:['missing literal face plane'],loops:f.loops.length,rows};
 if(f.loops.length>1)flags.add('multiple loops');
 const A=vec(s.values.normal),O=vec(s.values.pvec);
 for(const dl of f.loops)for(const ce of dl.coedges){
     const e=M.edges.get(ce.edge),raw=E.get(e.id), c=N.get(raw?.values.curve);
     if(c?.name!=='LINE'){flags.add(c?.name==='TRIMMED_CURVE'?'typed wrapper':'not a primary LINE');continue;}
     if(e.tolerant||e.pcurves.length){flags.add('auxiliary FIN carrier');continue;}
     const pfin=N.get(raw.values.fin),nfin=N.get(pfin?.values.other);
     const [a,b]=ce.sense?[pfin,nfin]:[nfin,pfin];
     if(a?.name!=='FIN'||b?.name!=='FIN'||a.values.other!==b.index||a.values.edge!==raw.index||
        b.values.edge!==raw.index||b.values.other!==a.index||pfin.values.sense!=='+'||nfin.values.sense!=='-'||
        N.get(a.values.loop)?.values.face!==rf.index||a.values.curve||b.values.curve){
         flags.add('raw incidence or auxiliary FIN guard');continue;
     }
     const [P0,Q0]=pointsOf(a,b);
     if(P0?.name!=='POINT'||Q0?.name!=='POINT'||!e.v||!c.values.direction.every(Number.isFinite)||!c.values.pvec.every(Number.isFinite)){
         flags.add('raw endpoint guard');continue;
     }
     const ids=[b.values.vertex,a.values.vertex],order=ce.sense?e.v:e.v.slice().reverse();
     if(order.some((id,i)=>V.get(id)?.index!==ids[i])){flags.add('raw endpoint order guard');continue;}
     const P=vec(P0.values.pvec),Q=vec(Q0.values.pvec),d=vec(c.values.direction),p=vec(c.values.pvec);
     const points=[P,Q],delta=dsub(Q,P);
     if(zero3(d)||zero3(delta)){flags.add('degenerate direct line or chord');continue;}
     const onLine=points.map(x=>zero3(cross(d,dsub(x,p)))),onPlane=points.map(x=>dot(A,dsub(x,O))===0n);
     if(onLine.includes(false))flags.add('literal LINE endpoint disagreement');
     if(onPlane.includes(false))flags.add('literal FACE plane endpoint disagreement');
     const peer=N.get(N.get(b.values.loop)?.values.face),s2=N.get(peer?.values.surface);
     const row={edge:e.id,line:c.values.node_id,peer:peer?.values.node_id??null,onLine,onPlane};
     if(peer?.name!=='FACE'||s2?.name!=='PLANE'||!M.faces.some(x=>F.get(x.id)?.index===peer.index&&x.body===f.body)||
        !s2.values.normal.every(Number.isFinite)||!s2.values.pvec.every(Number.isFinite)){
          rows.push({...row,pair:'ambiguous peer plane'});continue;
     }
     const B=vec(s2.values.normal),U=vec(s2.values.pvec),K=cross(A,B);
     if(zero3(K)){
         rows.push({...row,pair:dot(A,dsub(U,O))===0n?'coincident planes':'parallel distinct planes'});
         continue;
     }
     // With integer-scaled coordinates x, K=A×B and D=K·K, x0=(b K×A + a B×K)/D.
     // a=A·O, b=B·U; this solves both affine equations over Q.
     const D=dot(K,K),k1=cross(B,K),k2=cross(K,A);
     const aa=dot(A,O),bb=dot(B,U),x0=k1.map((x,i)=>aa*x+bb*k2[i]);
     assert(dot(A,x0)===aa*D&&dot(B,x0)===bb*D);
     const a0=x=>zero3(cross(K,x.map((v,i)=>D*v-x0[i])));
     const onPair=points.map(a0);
     const lit=a0(p)&&zero3(cross(d,K));
     const peerPlane=points.map(x=>dot(B,dsub(x,U))===0n);
     assert(onPair.every((x,i)=>x===(onPlane[i]&&peerPlane[i])));
     const direction=sense(c.values.sense)*sense(a.values.sense);
     const parameterOrder=sign(dot(K,delta)),nativeDirection=sign(dot(K,d))*direction;
     const exactFinitePair=onPair.every(Boolean)&&parameterOrder!==0;
     if((e.id===163&&f.id===1&&lit===false&&exactFinitePair)||(e.id===303&&f.id===391&&lit&&!exactFinitePair)){
        const dd=dot(d,d),HH=dot(A,A),maxShift=(a,b)=>{const z=a.toString(2).length-b.toString(2).length;return 108-z;};
        const measure=(top,denom)=>{
           if(!top)return {positive:false,approxMetres:0};
           const zz=maxShift(top,denom),q=zz>=0?(top<<BigInt(zz))/denom:top/(denom<<BigInt(-zz));
           return {positive:true,approxMetres:Math.sqrt(Number(q))*2**((-2148-zz)/4)*2**((-2148-zz)/4),
             squaredDyadicProofDigest:hash(Buffer.from(top.toString()+':'+denom.toString()+':-2148'))};
        };
        row.detail={literalParallelToPlanePair:zero3(cross(d,K)),literalOriginOnPlanePair:a0(p),
          fullChordMetres:measure(dot(delta,delta),1n),
          lineGap:points.map(x=>{const z=cross(d,dsub(x,p));return measure(dot(z,z),dd);}),
          faceGap:points.map(x=>{const z=dot(A,dsub(x,O));return measure(z*z,HH);})};
     }
     rows.push({...row,pair:'unique rational support',peerPlane,onPair,literalLineIsPair:lit,
       exactFinitePair,curveOrderMatchesPair:parameterOrder!==0&&parameterOrder===nativeDirection});
 }
 if(!flags.size)flags.add('native loop winding, simplicity or parser guard');
 return {status:r.status,extended:r.extended?.status??null,flags:[...flags].sort(),loops:f.loops.length,rows};
}
const result=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h),t=target.get(h);
 if(!q||!t||q.group!==group)continue;target.delete(h);
 assert(t.config===q.sel.selected&&t.group===group);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F,E,V]=maps(P,N);
 const f=M.faces.find(x=>x.id===t.face);assert(f?.surface.type==='plane');
 result.push({h,group,config:t.config,code:t.code,face:t.face,...role(f,M,N,F,E,V)});
}
assert(!target.size&&result.length===57);
console.log(JSON.stringify(result.sort((a,b)=>a.h.localeCompare(b.h))));
