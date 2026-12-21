const {membership:q,previous,screen,ellipseSourceCount}=JSON.parse(fs.readFileSync(MAN)), h=q.h;
const source=fs.readFileSync(path.join(FIX,h+'.sldprt')), A=L.archive(source), U=exact(1), Q=U*U, sq=a=>dot(a,a), zero=a=>!a.some(Boolean);
assert(hash(source)===h&&q.code===A.code&&q.code===5000);
const cb=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
const config=L.select(A,JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
 input:JSON.stringify({[h]:{code:A.code,cmgr:cb('CMgr'),header:cb('CMgrHdr2')}})}))[h]);
assert.deepEqual(config,q.sel);assert(config.selected===0&&config.selected===screen.config);
const names=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));
assert(names.length===1&&A.names.every(n=>!/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n)));
const stream=A.read(names[0]),p=P.sections(stream,0,codec);
assert(!p.error&&p.out[0].kind==='partition');
const x=Buffer.from(p.out[0].body),g=X.parse(x,true),N=new Map(g.nodes.map(n=>[n.index,n])),mem=L.bodies(g);
assert(g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian&&mem.length===1&&mem[0].member===1&&mem[0].type==='solid');
const M=B.build(g),top=topology(g,mem[0],N), b=mem[0].ptr;
assert(b===2&&M.faces.length===9&&M.faces.length===q.native.faces&&M.edges.size===q.native.edges&&M.vertices.size===q.native.vertices);
assert(top.regions===2&&top.shells===2&&!Object.keys(top.failures).length);
assert(top.regionShells.length===2&&top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null));
assert(top.faceRosters.map(([,r])=>r.map(([,n,c])=>{assert(n===c[0]&&c[1]===null);return n;}).join(',')).sort().join(';')==='0,9;9,0');
const sp=new Map(g.spans.map(r=>[r.node+':'+r.label,r])), ii=g.spans.filter(r=>r.label==='node_index');
assert(ii.length===g.nodes.length);const idx=new Map(g.nodes.map((r,i)=>[r.index,ii[i]]));
function unw(a,z){
 const r=x.readInt16BE(a);if(r>0){assert(z-a===2);return r-1;}
 const s=x.readInt16BE(a+2);assert(r<0&&s>0&&z-a===4);return s*32767-r-1;
}
function field(n,k,t,w){
 const r=sp.get(n.index+':'+n.name+'.'+k),i=idx.get(n.index);
 assert(r?.kind===t&&r.start>=n.start&&r.end<=n.end&&(!w||r.end-r.start===w));
 assert(x.readInt16BE(n.start)===n.type&&unw(i.start,i.end)===n.index);return r;
}
function ptr(n,k){const s=field(n,k,'p'),v=unw(s.start,s.end);assert.equal(v,n.values[k]);return v;}
function get(n,k,t){const v=N.get(ptr(n,k));assert.equal(v?.name,t);return v;}
function chr(n,k){const s=field(n,k,'c',1),c=String.fromCharCode(x[s.start]);assert.equal(c,n.values[k]);return c;}
function val(n,k,l=3){
 const s=field(n,k,l===1?'f':'v',8*l);
 return [n.values[k]].flat().map((v,i)=>{
  const p=s.start+8*i;assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(p))&&x.readBigUInt64BE(p)!==0xc2bc928f996e0000n);
  return exact(v);
 });
}
function bin(n,d){
 if(!n)return null;n=n<0n?-n:n;let k=n.toString(2).length-d.toString(2).length;
 if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;return [k,k+1];
}
function sqBin(n,d){const z=bin(n,d);if(!z)return null;const k=Math.floor(z[0]/2);return [k,k+1];}
function no(n,...k){assert(k.every(f=>ptr(n,f)===0));}
const rows=[], owners=new Set(), outCfg={};
for(const r of g.nodes.filter(n=>n.type===16&&N.get(n.values.curve)?.type===32)){
 const E=get(r,'curve','ELLIPSE'),f=get(r,'fin','FIN'),j=get(f,'other','FIN');
 assert(ptr(r,'owner')===b&&ptr(E,'owner')===r.index&&ptr(j,'other')===f.index&&ptr(f,'edge')===r.index&&ptr(j,'edge')===r.index);
 no(f,'curve');no(j,'curve');assert(chr(f,'sense')==='+'&&chr(j,'sense')==='-');
 const bind=[f,j].map(t=>{
   const l=get(t,'loop','LOOP'), F=get(l,'face','FACE'), S=get(F,'surface','CYLINDER');
   assert(ptr(S,'owner')===F.index&&ptr(get(t,'forward','FIN'),'backward')===t.index&&ptr(get(t,'backward','FIN'),'forward')===t.index);
   const v=get(t,'vertex','VERTEX'), pt=get(v,'point','POINT');
   assert(ptr(v,'owner')===b&&ptr(pt,'owner')===v.index);
   const [radius]=val(S,'radius',1);
   assert(radius>0n);
   return {face:F.index,savedFace:F.values.node_id,support:S.index,fin:t.index,loop:l.index,v:v.index,pt:pt.index,P:val(pt,'pvec'),
     axis:val(S,'axis'),origin:val(S,'pvec'),radius};
 });
 assert(bind[0].face!==bind[1].face&&bind[0].v!==bind[1].v);
 const old=previous.find(t=>t.edge===r.values.node_id);
 assert(old&&old.ellipse===E.values.node_id&&old.vertexMode==='two distinct vertices');
 assert.deepEqual(bind.map(t=>[t.savedFace,t.fin,t.loop]),old.finRoles.map(t=>[t.face,t.node,t.loop]));
 const [a,c]=bind, v=cross(a.axis,c.axis), v2=sq(v),delta=subtract(c.origin,a.origin), z=dot(delta,v);
 assert(sq(a.axis)>0n&&sq(c.axis)>0n&&dot(a.axis,c.axis)===0n&&v2>0n&&z!==0n&&a.radius!==c.radius);
 owners.add([a.support,c.support].join(':'));
 assert(dot(v,a.axis)===0n&&dot(v,c.axis)===0n&&z===-dot(subtract(a.origin,c.origin),v));
 const data={axisDotExactlyZero:true,firstAxisExactlyUnit:sq(a.axis)===Q,secondAxisExactlyUnit:sq(c.axis)===Q,
    perpendicularAxesSkew:true,strictAxisSeparationMetres:sqBin(z*z,v2*Q),radiusDifferenceMetres:bin(c.radius-a.radius,U),
    radiusDifferenceSign:sign(c.radius-a.radius),noPlanarOpenCommonArc:true};
 if(Object.keys(outCfg).length)assert.deepEqual(data,outCfg);else Object.assign(outCfg,data);
 const C=val(E,'centre'),n=val(E,'normal'),X0=val(E,'x_axis'),[R]=val(E,'major_radius',1),[r0]=val(E,'minor_radius',1);
 assert(R>r0&&r0>0n&&!zero(n)&&!zero(X0)&&dot(n,X0)!==0n);
 const off=bind.map(t=>{
   const planar=dot(subtract(t.P,C),n);
   assert(planar!==0n);
   return {v:t.v,point:t.pt,offLiteralEllipsePlane:{sign:sign(planar),distanceMetres:sqBin(planar*planar,sq(n)*Q)},
     cylinderChecks:bind.map(u=>{
       const a2=sq(u.axis),d=subtract(t.P,u.origin),dv=dot(d,u.axis);
       const residual=sq(d)*a2-dv*dv-u.radius*u.radius*a2;
       assert(residual===sq(cross(d,u.axis))-u.radius*u.radius*a2);
       return {support:u.support,sign:sign(residual),radialSquaredResidualMetres2:bin(residual,a2*Q)};
     })};
 });
 assert(off.every(t=>t.cylinderChecks.some(j=>j.sign)));
 rows.push({edge:r.index,savedEdge:r.values.node_id,ellipse:E.index,rawEllipseFrameGuardFails:true,
   owners:bind.map(({face,support,fin,loop})=>({face,support,fin,loop})),off});
}
assert(rows.length===2&&owners.size===1);
function remainder(a,b,c,s,rA2,rB2){
 return [c*c+s*s-rB2+a*a*rA2,2n*a*c,2n*(b*c-s),2n*a*b,b*b+1n-a*a];
}
const algebraControls={
 intersectingEqualRadiiOppositePlaneSigns:[1n,-1n].map(t=>remainder(t,0n,0n,0n,4n,4n).every(x=>x===0n)),
 skewOnly:remainder(1n,0n,0n,1n,4n,4n).some(x=>x!==0n),
 unequalRadiusOnly:remainder(1n,0n,0n,0n,4n,9n).some(x=>x!==0n),
 nonzeroAxialPlaneCoefficient:remainder(1n,1n,0n,0n,4n,4n).some(x=>x!==0n)
};
assert(algebraControls.intersectingEqualRadiiOppositePlaneSigns.every(Boolean)&&
       algebraControls.skewOnly&&algebraControls.unequalRadiusOnly&&algebraControls.nonzeroAxialPlaneCoefficient);
console.log(JSON.stringify({h,code:A.code,config,body:b,primary:hash(stream),expanded:hash(x),ellipseSourceCount,top,
  exactPerpendicularCylinderPair:outCfg,algebraControls,edges:rows.sort((a,b)=>a.edge-b.edge)}));
