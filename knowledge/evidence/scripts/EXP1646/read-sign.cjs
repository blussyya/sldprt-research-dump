const selected=new Map([["2300f35c01e201477d6a886dec2974381629cf93fa1f5fcd7cb7f34ac8c191a1", [9531, 9824]], ["2e6e140a08adf25382e0f987346be6181451e26e515fcdedc63e70ed934a98ad", [13891, 11190]], ["d0d61cde5ca6de6dea4b86c5d2ed56979a4b072034ef76e193af2d0bb7c0f43a", [18979, 19004, 18990, 18959, 20152, 18982, 19007, 19015, 20145]], ["e5fa525bb6988dd2e7f084575a900a76f603817303a2fba2883ec9523aa5ec3a", [1025, 900]]]);
const out=[];
const word=x=>{assert(Number.isFinite(x));const b=Buffer.alloc(8);b.writeDoubleBE(x);return b.toString('hex');};
const words=x=>x.map(word);
const getSupports=p=>p.map(({s})=>{const x=s.values;return [s.name,words(x.pvec),words(x.axis),word(x.radius),s.name==='CONE'?[word(x.sin_half_angle),word(x.cos_half_angle)]:null,x.sense];});
function inspect(e,N,M){
 const v=e.values,f=N.get(v.fin),g=N.get(f?.values.other);
 const pair=[f,g].map(n=>{const l=N.get(n?.values.loop),a=N.get(l?.values.face);return [n,l,a,N.get(a?.values.surface)];});
 if(pair.map(r=>r[3]?.name).sort().join(',')!=='CONE,CYLINDER')return null;
 const c=N.get(v.curve), base={edge:v.node_id,kind:c?.name??'absent',faces:pair.map(r=>r[2].values.node_id)};
 const p=pair.map(([n,l,a,s])=>({n,l,a,s,w:N.get(n?.values.vertex)}));
 if(f.name!=='FIN'||g.name!=='FIN'||g.values.other!==f.index||f.values.sense!=='+'||g.values.sense!=='-'||
    pair[0][2]===pair[1][2]||N.get(v.owner)?.name!=='BODY'||p.some(({n,l,a,s})=>n.values.edge!==e.index||
       l?.name!=='LOOP'||a?.name!=='FACE'||![a.values.shell,a.values.front_shell].some(i=>N.get(i)?.values.body===v.owner)||
       !M.faces.some(x=>x.body===v.owner&&x.surface.node===s.values.node_id&&x.loops.some(l=>l.coedges.some(k=>k.edge===v.node_id&&k.sense===(n.values.sense==='+'))))))
   return {...base,status:'unbound reciprocal FIN or face'};
 if(c?.name==='TRIMMED_CURVE'){
   const b=N.get(c.values.basis_curve),x=b?.values,y=c.values;
   if(b?.name!=='CIRCLE')return {...base,status:'wrapper basis '+(b?.name??'absent')};
   const refs={trimOwner:y.owner===e.index,basisOwner:x.owner===c.index,basisGeometricOwner:x.geometric_owner===c.index,
       trimHasGeometricOwner:Boolean(y.geometric_owner),finOverrides:p.map(({n})=>N.get(n.values.curve)?.name??null)};
   if(!['+','-'].includes(x.sense)||!['+','-'].includes(y.sense))return {...base,refs,status:'unverified saved sense'};
   const pts=p.map(({w})=>[w,N.get(w?.values.point)]);
   if(pts.some(([w,z])=>w?.name!=='VERTEX'||w.values.owner!==v.owner||z?.name!=='POINT')||pts[0][0]===pts[1][0])
       return {...base,refs,status:'not two direct vertices'};
   return {...base,refs,status:'read circle',circle:[words(x.centre),words(x.normal),words(x.x_axis),word(x.radius)],
     trim:[words(y.point_1),words(y.point_2),word(y.parm_1),word(y.parm_2),x.sense,y.sense],
     faceSenses:p.map(({a})=>a.values.sense),vertices:pts.map(([_,z])=>words(z.values.pvec)),surfaces:getSupports(p)};
 }
 if(c?.name!=='LINE')return {...base,status:'not direct LINE'};
 if(c.values.owner!==e.index||c.values.geometric_owner||p.some(({n})=>n.values.curve)||
    !['+','-'].includes(c.values.sense))return {...base,status:'alternate or unbound curve carrier'};
 const pts=p.map(({w})=>[w,N.get(w?.values.point)]);
 if(pts.some(([w,z])=>w?.name!=='VERTEX'||w.values.owner!==v.owner||z?.name!=='POINT')||pts[0][0]===pts[1][0])
   return {...base,status:'not two direct vertices'};
 const x=c.values;
 return {...base,status:'read',line:[words(x.pvec),words(x.direction),x.sense],faceSenses:p.map(({a})=>a.values.sense),vertices:pts.map(([_,z])=>words(z.values.pvec)),
   surfaces:getSupports(p)};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 if(!selected.has(h))continue;
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(n=>[n.index,n])),H=new Set(p.hidden??[]);
 const a=M.faces.some(f=>f.surface.type==='cone'),b=M.faces.some(f=>f.surface.type==='cylinder');
 if(!a||!b)continue;
 const rows=p.nodes.filter(n=>n.name==='EDGE'&&!H.has(n.values.owner)&&selected.get(h).includes(n.values.node_id)).map(n=>inspect(n,N,M)).filter(Boolean);
 if(rows.length)out.push({h,group,code:q.code,config:q.sel.selected,rows});
}
assert.equal(proof.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
