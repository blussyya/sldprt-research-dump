const {membership:q,spanProof:e0,strictOuter:other}=JSON.parse(fs.readFileSync(process.argv[7]));
const h=q.h, raw=fs.readFileSync(path.join(NET,h+'.sldprt')), A=L.archive(raw);
assert(hash(raw)===h&&A.code===q.code&&q.code===9000&&other.count['literal mismatch excludes']===7);
const cb=n=>{const k=A.exact(n);return k?A.read(k).toString('base64'):null;};
const cfg=L.select(A,JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],
 {input:JSON.stringify({[h]:{code:A.code,cmgr:cb('CMgr'),header:cb('CMgrHdr2')}})}))[h]);
assert.deepEqual(cfg,q.sel);assert(cfg.selected===0);
const key=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));
assert(key.length===1&&A.names.every(n=>!/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n)));
const stream=A.read(key[0]),p=P.sections(stream,0);
assert(!p.error&&p.out[0].kind==='partition'&&hash(stream)===e0.streamDigest);
const x=Buffer.from(p.out[0].body),g=X.parse(x,true),N=new Map(g.nodes.map(n=>[n.index,n])),B0=L.bodies(g);
assert(g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian&&hash(x)===e0.expandedDigest);
assert(B0.length===1&&B0[0].ptr===2&&B0[0].member===1&&B0[0].type==='solid');
const sp=new Map(g.spans.map(u=>[u.node+':'+u.label,u])), ii=g.spans.filter(u=>u.label==='node_index');
assert(ii.length===g.nodes.length);
const ids=new Map(g.nodes.map((u,i)=>[u.index,ii[i]]));
function pword(a,z){
 const k=x.readInt16BE(a);if(k>0){assert(z-a===2);return k-1;}
 const b=x.readInt16BE(a+2);assert(k<0&&b>0&&z-a===4);return b*32767-k-1;
}
function field(n,k,s,w){
 const a=sp.get(n.index+':'+n.name+'.'+k),i=ids.get(n.index);
 assert(a?.kind===s&&a.start>=n.start&&a.end<=n.end&&(!w||a.end-a.start===w));
 assert(x.readInt16BE(n.start)===n.type&&pword(i.start,i.end)===n.index);
 return a;
}
function ptr(n,k){const a=field(n,k,'p');const u=pword(a.start,a.end);assert.equal(u,n.values[k]);return u;}
function ch(n,k){const q=String.fromCharCode(x[field(n,k,'c',1).start]);assert.equal(q,n.values[k]);return q;}
function get(n,k,t){const y=N.get(ptr(n,k));assert.equal(y?.name,t);return y;}
function val(n,k,l=3){
 const q=field(n,k,l===1?'f':'v',8*l);
 return [n.values[k]].flat().map((v,i)=>{
  const a=q.start+8*i;assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(a))&&x.readBigUInt64BE(a)!==0xc2bc928f996e0000n);
  return exact(v);
 });
}
function walk(r,type,next,prev){
 const out=[],set=new Set();
 for(let i=r,last=0;i;){
  const n=N.get(i);assert.equal(n?.name,type);assert(!set.has(i));set.add(i);
  if(prev)assert.equal(ptr(n,prev),last);
  out.push(n);last=i;i=ptr(n,next);
 }
 return out;
}
const body=N.get(2);
const reg=walk(ptr(body,'region'),'REGION','next','previous');
assert(reg.length===3&&reg.every(r=>ptr(r,'body')===body.index));
const rv=reg.find(r=>r.index===45),rs=reg.find(r=>ch(r,'type')==='S');
assert(ch(rv,'type')==='V');
const fv=get(rv,'shell','SHELL'), sh=walk(ptr(rs,'shell'),'SHELL','next').find(s=>s.index===38);
assert(fv.index===645&&ptr(fv,'region')===rv.index&&ptr(sh,'region')===rs.index);
const Fs=walk(ptr(sh,'face'),'FACE','next','previous'),fr=walk(ptr(fv,'front_face'),'FACE','next_front','previous_front');
assert.equal(Fs.length,3);assert.deepEqual(Fs.map(n=>n.index).sort((a,b)=>a-b),[635,643,652]);
assert.deepEqual(fr.map(n=>n.index).sort((a,b)=>a-b),[635,643,652]);
assert(Fs.every(f=>ptr(f,'shell')===38&&ptr(f,'front_shell')===645));
const W=Fs.find(n=>n.index===643),cyl=get(W,'surface','CYLINDER');
const O0=val(cyl,'pvec'),axis=val(cyl,'axis'),X0=val(cyl,'x_axis'),[R0]=val(cyl,'radius',1), U=exact(1),Q=U*U;
const norm=a=>dot(a,a);
assert(R0>0n&&norm(axis)===Q&&norm(X0)===Q&&dot(axis,X0)===0n&&ptr(cyl,'owner')===W.index);
const ws=sense(ch(W,'sense'))*sense(ch(cyl,'sense'));assert(ws===-1);
const caps=[];
for(const F0 of Fs.filter(f=>f.index!==643)){
 const plane=get(F0,'surface','PLANE'),L0=get(F0,'loop','LOOP'),a=get(L0,'fin','FIN'),b=get(a,'other','FIN'),
       e=get(a,'edge','EDGE'),r=get(e,'curve','CIRCLE'),Wloop=get(b,'loop','LOOP');
 assert(ptr(plane,'owner')===F0.index&&ptr(L0,'face')===F0.index&&!ptr(L0,'next'));
 assert(ptr(Wloop,'face')===W.index&&ptr(Wloop,'fin')===b.index&&ptr(b,'other')===a.index&&ptr(b,'edge')===e.index);
 assert(ptr(e,'owner')===body.index&&ptr(r,'owner')===e.index);
 for(const f of [a,b])assert(!ptr(f,'vertex')&&!ptr(f,'curve')&&ptr(f,'forward')===f.index&&ptr(f,'backward')===f.index);
 const as=sense(ch(a,'sense')), bs=sense(ch(b,'sense'));
 assert(as===-bs&&ptr(e,'fin')===(as===1?a.index:b.index));
 assert(ptr(sh,'front_face')===0&&ptr(fv,'face')===0&&ptr(fv,'edge')===0&&ptr(fv,'vertex')===0);
 const V=val(r,'centre'),N0=val(r,'normal'),rX=val(r,'x_axis'),[rad]=val(r,'radius',1),
       p0=val(plane,'pvec'),pn=val(plane,'normal'),px=val(plane,'x_axis');
 assert(norm(N0)===Q&&norm(rX)===Q&&dot(N0,rX)===0n&&norm(pn)===Q&&norm(px)===Q&&dot(pn,px)===0n);
 const coax=zero(cross(subtract(V,O0),axis)),orient=sign(dot(N0,axis)),sameAxis=zero(cross(N0,axis)),
       inPlane=zero(cross(N0,pn))&&dot(pn,subtract(V,p0))===0n,radial=rad===R0,level=dot(axis,subtract(V,O0)),
       wallUse=orient*sense(ch(r,'sense'))*sense(ch(b,'sense')),
       capUse=sign(dot(pn,axis))*sense(ch(plane,'sense'))*sense(ch(F0,'sense'));
 const capBoundaryWinding=sign(dot(N0,pn))*sense(ch(r,'sense'))*sense(ch(a,'sense'))*sense(ch(plane,'sense'))*sense(ch(F0,'sense'));
 caps.push({face:F0.index,plane:plane.index,edge:e.index,circle:r.index,fins:[a.index,b.index],loops:[L0.index,Wloop.index],coax,sameAxis,inPlane,radial,
            wallUse,capUse,capBoundaryWinding,level});
}
caps.sort((a,b)=>sign(a.level-b.level));
const loopList=walk(ptr(W,'loop'),'LOOP','next');
assert.deepEqual(loopList.map(l=>l.index).sort((a,b)=>a-b),caps.map(c=>c.loops[1]).sort((a,b)=>a-b));
const test={distinctLevels:caps[0].level<caps[1].level, wallWinding:caps[0].wallUse===ws&&caps[1].wallUse===-ws,
  capsTowardMidplane:caps[0].capUse===1&&caps[1].capUse===-1, capsWind:caps.every(c=>c.capBoundaryWinding===1),
  allRingSupports:caps.every(c=>c.coax&&c.sameAxis&&c.inPlane&&c.radial)};
assert(Object.values(test).every(Boolean));
assert(new Set(caps.flatMap(q=>q.fins)).size===4&&new Set(caps.map(q=>q.edge)).size===2);
assert(-caps[0].wallUse!==ws&&-caps[1].wallUse!==-ws);
const w=other.witness.nonzeroOrigin['literal mismatch excludes'];
const [edge,fin,face,vtx,point,plane]=w,k=N.get(fin),r=N.get(face);
assert(ptr(k,'edge')===edge&&ptr(k,'vertex')===vtx&&ptr(get(k,'loop','LOOP'),'face')===face);
assert(ptr(N.get(vtx),'point')===point&&ptr(r,'surface')===plane&&ptr(r,'front_shell')===46);
const nn=val(N.get(plane),'normal'), U0=val(N.get(plane),'pvec'), PP=val(N.get(point),'pvec');
const delta=dot(nn,subtract(PP,U0));assert(delta!==0n);
function bin(n,d){assert(n>0n&&d>0n);let k=n.toString(2).length-d.toString(2).length;if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;return [k,k+1];}
console.log(JSON.stringify({h,config:cfg,code:q.code,stream:hash(stream),expanded:hash(x),body:body.index,solidRegion:rs.index,
  candidate:{voidRegion:rv.index,backShell:sh.index,frontShell:fv.index,wall:W.index,cylinder:cyl.index,wallMaterialSense:ws,
             caps:caps.map(({level,...r})=>r),test},
  outerFaceExclusion:{native:[edge,fin,face,vtx,point,plane],frontShell:46,
                      strictDistanceSquaredMetres:bin(delta*delta,norm(nn)*Q),binary64CellExclusionInEXP1945:true}}));
