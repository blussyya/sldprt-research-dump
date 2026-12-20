function certifyPeriodic(M,P,N,F){
 const bad=status=>({status});
 const q=M.faces[0],f=F.get(q.id),s=N.get(f?.values.surface);
 if(f?.name!=='FACE'||s?.name.toLowerCase()!==q.surface.type||s.values.node_id!==q.surface.node)
   return bad('raw FACE support mismatch');
 const hidden=new Set(P.hidden??[]);
 const bodies=P.nodes.filter(x=>x.name==='BODY'&&!hidden.has(x.index));
 if(bodies.length!==1||M.bodies.length!==1||bodies[0].values.body_type!==1||M.bodies[0].type!=='solid'||
    bodies[0].values.highest_node_id!==M.bodies[0].id)return bad('not one selected raw solid BODY');
 const B=bodies[0],k=B.index;
 const rs=chain(N,B.values.region,'REGION','next','previous',a=>a.values.body===k);
 if(rs?.length!==2||!sameSet(rs,P.nodes.filter(x=>x.name==='REGION'&&x.values.body===k).map(x=>x.index)))
   return bad('not exactly two complete BODY regions');
 const [solid,empty]=['S','V'].map(c=>rs.map(x=>N.get(x)).find(n=>n.values.type===c));
 if(!solid||!empty)return bad('not a solid with one void region');
 const sh=N.get(solid.values.shell),vo=N.get(empty.values.shell);
 if(sh?.name!=='SHELL'||vo?.name!=='SHELL'||sh.values.next||vo.values.next||
    sh.values.region!==solid.index||vo.values.region!==empty.index||
    sh.values.body!==k||![0,k].includes(vo.values.body)||B.values.shell!==sh.index||
    sh.values.front_face||vo.values.face||sh.values.edge||vo.values.edge||sh.values.vertex||vo.values.vertex)
   return bad('raw solid and void shell mismatch');
 const sb=chain(N,sh.values.face,'FACE','next','previous',x=>x.values.shell===sh.index&&x.values.front_shell===vo.index);
 const sv=chain(N,vo.values.front_face,'FACE','next_front','previous_front',x=>x.values.shell===sh.index&&x.values.front_shell===vo.index);
 if(!sb||!sv||!sameSet(sb,[f.index])||!sameSet(sv,[f.index])||q.body!==k)
   return bad('not the same complete raw face in both shell senses');
 if(f.values.loop||q.loops.length||P.nodes.some(x=>x.name==='LOOP'&&x.values.face===f.index))
   return bad('not an untrimmed whole face');
 if(B.values.edge||B.values.vertex||M.edges.size||M.vertices.size||
    P.nodes.some(x=>['EDGE','VERTEX'].includes(x.name)&&x.values.owner===k))
   return bad('native seam or other geometry needs a join');
 const v=s.values,expected=sense(v.sense)*sense(f.values.sense);
 if(expected!==1||!q.sameSense)return bad('not outward face sense');
 assert(-expected!==1);
 if(v.centre.length!==3||!v.centre.every(Number.isFinite)||!v.axis.every(Number.isFinite)||!v.x_axis.every(Number.isFinite))
   return bad('invalid raw analytic frame values');
 const A=vec(v.axis),X0=vec(v.x_axis);
 if(zero(A)||zero(X0)||dot(A,X0)!==0n)return bad('nonorthogonal or invalid source axes');
 const dim=q.surface.type==='sphere'?[v.radius]:[v.major_radius,v.minor_radius];
 if(!dim.every(r=>Number.isFinite(r)&&r>0))return bad('nonpositive radius word');
 if(dim.length===2&&!(exact(dim[0])>exact(dim[1])))return bad('not a regular positive ring torus');
 if(dim.length===2)assert(!(exact(dim[1])>exact(dim[0])));
 const diameter=hash(Buffer.from(JSON.stringify(dim.map(x=>positiveD(exact(x))))));
 return {status:q.surface.type==='sphere'?'exact whole sphere solid':'exact whole ring-torus solid',
         face:q.id,surface:s.values.node_id,rawFace:f.index,rawSolidBody:k,
         shellDigest:hash(Buffer.from(JSON.stringify([solid.index,empty.index,sh.index,vo.index,f.index,s.index]))),
         dimensionDigest:diameter,genus:dim.length-1,reverseFaceSenseRefused:true};
}

const whole=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
    if(q.native.faces!==1)continue;
    const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n])),[F]=maps(P,N);
    const s=M.faces[0].surface.type;
    if(!['sphere','torus'].includes(s))continue;
    whole.push({h,group,config:q.sel.selected,code:q.code,kind:s,evidence:q.sel.why,...certifyPeriodic(M,P,N,F)});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(whole.sort((a,b)=>a.h.localeCompare(b.h))));
