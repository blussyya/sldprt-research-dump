const TARGETS=['093c8411','6c0a13ca','e241ae11'];
const chosen=new Map([...proof].filter(([h])=>TARGETS.includes(h.slice(0,8))));
const inventory=JSON.parse(fs.readFileSync(S+'/EXP2006/inventory.json'));
const fileSet=new Set([...inventory.solids,...inventory.sheets,...inventory.additionalSourceCases].map(x=>x.fileSHA256));
assert(chosen.size===3&&[...chosen.keys()].every(h=>!fileSet.has(h)));
const {execFileSync}=require('node:child_process');
const U=exact(1), uu=U*U, sq=a=>dot(a,a);
const results=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,name)), h=hash(raw),q=chosen.get(h);
 if(!q)continue;
 chosen.delete(h);
 assert(q.group==='original'&&q.native.faces===2&&q.native.bodies===1&&q.native.vertices===1&&q.native.edges===1);
 const A=L.archive(raw);
 const cut=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
 const meta=JSON.parse(execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
   input:JSON.stringify({[h]:{code:A.code,cmgr:cut('CMgr'),header:cut('CMgrHdr2')}})
 }))[h];
 const config=L.select(A,meta);
 assert.deepEqual(config,q.sel);
 assert(A.code===q.code&&config.selected===0&&config.stampCompared&&config.managerRosterAgrees);
 assert.deepEqual(config.ids,[0]);assert.deepEqual(config.active,[0]);
 const names=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));
 assert.equal(names.length,1);
 assert(A.names.every(n=>!/^(?:Contents\/)?(?:Partition|Config-0-FeatureBodies\/LocalBodies)$/i.test(n)));
 const container=A.read(names[0]), core=P.sections(container,0);
 assert(!core.error&&core.out[0].kind==='partition'&&core.out.slice(1).every(s=>s.kind!=='partition'));
 const bytes=Buffer.from(core.out[0].body), g=X.parse(bytes,true), N=new Map(g.nodes.map(n=>[n.index,n]));
 assert(!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian&&!(g.hidden??[]).length);
 const m=B.build(g), members=L.bodies(g);
 assert(m.bodies.length===1&&m.faces.length===2&&m.edges.size===1&&m.vertices.size===1);
 assert(members.length===1&&members[0].type==='solid'&&members[0].member===1&&!members[0].ambiguousMember);
 const sp=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 let links=0,words=0,chars=0;
 function span(n,k,kind,w){
  const s=sp.get(n.index+':'+n.name+'.'+k);
  assert(s?.kind===kind&&s.start>=n.start&&s.end<=n.end&&(!w||s.end-s.start===w), n.name+'.'+k+' typed span');
  return s;
 }
 function ptr(n,k){
  const s=span(n,k,'p'),a=bytes.readInt16BE(s.start);
  const v=a>0?a-1:bytes.readInt16BE(s.start+2)*32767-a-1;
  assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k]);links++;
  return v;
 }
 function get(n,k,name){const z=N.get(ptr(n,k));assert(z?.name===name);return z;}
 function rgb(n,k,len=3){
  const s=span(n,k,len===1?'f':'v',len*8), v=[n.values[k]].flat();
  assert(v.length===len);
  return v.map((x,j)=>{const a=s.start+8*j;words++;
    assert(Number.isFinite(x)&&Object.is(bytes.readDoubleBE(a),x)&&bytes.readBigUInt64BE(a)!==0xc2bc928f996e0000n);
    return exact(x);
  });
 }
 function char(n,k){
  const s=span(n,k,'c',1), a=String.fromCharCode(bytes[s.start]);chars++;
  assert(a===n.values[k]);return a;
 }
 function own(n,k,i){assert.equal(ptr(n,k),i);}
 function none(n,...keys){for(const k of keys)own(n,k,0);}
 function same(name,...nodes){assert.deepEqual(g.nodes.filter(n=>n.name===name).map(n=>n.index).sort((a,b)=>a-b),nodes.map(n=>n.index).sort((a,b)=>a-b));}
 const b=N.get(members[0].ptr), rv=get(b,'region','REGION'), rs=get(rv,'next','REGION');
 assert.equal(b.name,'BODY');
 assert.equal(bytes[span(b,'body_type','u',1).start],1);
 assert.equal(b.values.body_type,1);
 none(b,'next','previous');
 assert.equal(char(rv,'type'),'V');assert.equal(char(rs,'type'),'S');
 own(rv,'body',b.index);own(rs,'body',b.index);own(rs,'previous',rv.index);none(rv,'previous');none(rs,'next');
 const vs=get(rv,'shell','SHELL'), ss=get(rs,'shell','SHELL');
 own(b,'shell',ss.index);own(vs,'region',rv.index);own(ss,'region',rs.index);
 none(vs,'body','face','next','edge','vertex');own(ss,'body',b.index);none(ss,'front_face','next','edge','vertex');
 const wall=get(ss,'face','FACE'), cap=get(wall,'next','FACE');
 own(vs,'front_face',wall.index);own(wall,'next_front',cap.index);
 for(const f of [wall,cap]){own(f,'shell',ss.index);own(f,'front_shell',vs.index);none(f,'next_on_surface','previous_on_surface');}
 none(wall,'previous','previous_front');none(cap,'next','next_front');
 own(cap,'previous',wall.index);own(cap,'previous_front',wall.index);
 const co=get(wall,'surface','CONE'), pl=get(cap,'surface','PLANE');
 own(co,'owner',wall.index);own(pl,'owner',cap.index);
 const la=get(wall,'loop','LOOP'), lw=get(la,'next','LOOP'), lc=get(cap,'loop','LOOP');
 own(la,'face',wall.index);own(lw,'face',wall.index);own(lc,'face',cap.index);
 none(lw,'next');none(lc,'next');
 const a=get(la,'fin','FIN'), w=get(lw,'fin','FIN'), c=get(lc,'fin','FIN');
 for(const [f,l] of [[a,la],[w,lw],[c,lc]]){
  own(f,'loop',l.index);own(f,'forward',f.index);own(f,'backward',f.index);none(f,'curve','next_at_vx');
 }
 const v=get(a,'vertex','VERTEX'), pt=get(v,'point','POINT');
 own(b,'vertex',v.index);own(v,'owner',b.index);own(v,'fin',a.index);none(v,'next','previous');own(pt,'owner',v.index);
 none(a,'edge','other');assert.equal(char(a,'sense'),'?');
 const e=get(b,'edge','EDGE'), ci=get(e,'curve','CIRCLE');
 own(e,'owner',b.index);own(e,'fin',c.index);none(e,'next','previous','next_on_curve','previous_on_curve');
 own(ci,'owner',e.index);
 for(const [f,p] of [[w,c],[c,w]]){own(f,'edge',e.index);own(f,'other',p.index);none(f,'vertex');}
 own(b,'boundary_surface',co.index);own(b,'boundary_curve',ci.index);own(b,'boundary_point',pt.index);
 same('BODY',b);same('REGION',rv,rs);same('SHELL',vs,ss);same('FACE',wall,cap);same('LOOP',la,lw,lc);
 same('FIN',a,w,c);same('EDGE',e);same('VERTEX',v);same('POINT',pt);same('CONE',co);same('CIRCLE',ci);same('PLANE',pl);
 const axis=rgb(co,'axis'), coneX=rgb(co,'x_axis'), O=rgb(co,'pvec');
 const Q=rgb(pt,'pvec'), C=rgb(ci,'centre'), Ocap=rgb(pl,'pvec'), F=rgb(pl,'normal'), capX=rgb(pl,'x_axis'),
       D=rgb(ci,'normal'), circleX=rgb(ci,'x_axis');
 for(const [x,y] of [[axis,coneX],[F,capX],[D,circleX]])assert(sq(x)===uu&&sq(y)===uu&&dot(x,y)===0n);
 assert(zero(cross(subtract(Q,O),axis))&&zero(cross(subtract(C,O),axis))&&eq(F,axis)&&eq(D,axis));
 assert(dot(subtract(C,Ocap),F)===0n);
 const [r]=rgb(ci,'radius',1),[R0]=rgb(co,'radius',1),
       [s]=rgb(co,'sin_half_angle',1),[k]=rgb(co,'cos_half_angle',1);
 const z0=dot(subtract(Q,O),axis),z1=dot(subtract(C,O),axis);
 const h0=z1-z0;
 assert(z0<0n&&z1===0n&&h0>0n&&r===R0&&r>0n&&s>0n&&k>0n);
 const coneResidual=(radius,z,sg=1n)=>(radius-R0)*k*U-sg*z*s;
 assert(coneResidual(0n,z0)===0n&&coneResidual(r,z1)===0n);
 assert(coneResidual(0n,z0,-1n)!==0n&&coneResidual(0n,z0+U)!==0n&&coneResidual(r+1n,z1)!==0n);
 // Check the slope from the stored apex-to-ring vector, without the reference radius.
 assert(h0*s===r*k*U);
 assert(char(wall,'sense')==='+'&&char(co,'sense')==='+'&&char(cap,'sense')==='+'&&char(pl,'sense')==='+'&&char(ci,'sense')==='+');
 const capUse=sense(char(c,'sense'))*sense(ci.values.sense)*sign(dot(D,F));
 const coneUse=sense(char(w,'sense'))*sense(ci.values.sense)*sign(dot(D,axis));
 assert(capUse===1&&coneUse===-1&&-coneUse!==-1&&-capUse!==1);
 // Full ring plus zero-radius apex bounds the affine positive-radius meridian.
 const P0=m.faces.find(f=>f.body===b.index&&f.surface.type==='cone'),P1=m.faces.find(f=>f.body===b.index&&f.surface.type==='plane');
 assert(P0?.loops.length===2&&P1?.loops.length===1&&P0.loops[0].coedges.length===0&&P0.loops[0].vertex===v.values.node_id);
 assert(P0.loops[1].coedges.length===1&&P1.loops[0].coedges.length===1);
 assert(P0.loops[1].coedges[0].edge===e.values.node_id&&P1.loops[0].coedges[0].edge===e.values.node_id);
 const sig=hash(JSON.stringify([r.toString(),h0.toString()]));
 results.push({h,code:q.code,config,stream:hash(container),expanded:hash(bytes),body:b.index,member:members[0].member,
  raw:{regions:[rv.index,rs.index],shells:[vs.index,ss.index],faces:[wall.index,cap.index],supports:[co.index,pl.index],loops:[la.index,lw.index,lc.index],
       fins:[a.index,w.index,c.index],vertex:v.index,point:pt.index,edge:e.index,curve:ci.index},
  literal:{read:{links,words,chars},capUse,coneUse,capRadiusExact:true,pointApexExact:true,pairNormSquaredExactlyOne:s*s+k*k===uu,
   nonzeroAxialInterval:true,baseAtReference:true,reverseSlopeRejectsApex:true,reversedWindingsRejected:!(-capUse===1&&-coneUse===-1),geometrySignature:sig}});
}
assert(chosen.size===0&&results.length===3);
console.log(JSON.stringify(results.sort((a,b)=>a.h.localeCompare(b.h))));
