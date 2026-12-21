const prior=JSON.parse(fs.readFileSync(MAN)),h=prior.h;
const U=exact(1),Q=U*U,zero=v=>v.every(x=>!x),sq=v=>dot(v,v);
let out=null;
function bin(n,d){if(!n)return null;n=n<0n?-n:n;let k=n.toString(2).length-d.toString(2).length;
 if(k<0?(n<<BigInt(-k))<d:n<(d<<BigInt(k)))k--;return [k,k+1];}
for(const name of fs.readdirSync(FIX,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(FIX,name));if(hash(raw)!==h)continue;assert(!out);
 const A=L.archive(raw),pick=re=>{const n=A.names.filter(k=>re.test(k));assert(n.length===1);return n[0];};
 assert(A.code===prior.save);
 const loc=pick(/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i),prt=pick(/^(?:Contents\/)?Config-0-Partition$/i);
 const local=A.read(loc),primary=A.read(prt);assert(hash(local)===prior.localStreamDigest);
 const P0=P.sections(primary,0,codec),first=Buffer.from(P0.out[0].body),head=X.parse(first,true);
 assert(!P0.error&&head.terminated&&!head.error&&!head.nodes.some(n=>['BODY','FACE'].includes(n.name))&&hash(first)===prior.frames.find(x=>x[0]==='primary')[3]);
 const cb=P.sections(local,36,codec);assert(!cb.error&&cb.out.length===1&&cb.out[0].start===36&&cb.out[0].kind==='plain');
 const x=Buffer.from(cb.out[0].body),g=X.parse(x,true),N=new Map(g.nodes.map(n=>[n.index,n]));
 assert(hash(x)===prior.groups[0].digest&&g.terminated&&!g.error&&!g.header.littleEndian&&g.total===g.consumed);
 const m=L.bodies(g);assert(m.length===1&&m[0].ptr===1&&m[0].member===1&&m[0].type==='solid');
 const b=m[0],top=topology(g,b,N),M=B.build(g),[F,E,V]=maps(g,N);
 for(const k of Object.keys(top))assert.deepEqual(top[k],prior.groups[0].top[k]);
 const D=new Map(g.spans.map(r=>[r.node+':'+r.label,r])),ind=g.spans.filter(r=>r.label==='node_index');
 assert(ind.length===g.nodes.length);
 const id=new Map(g.nodes.map((n,i)=>[n.index,ind[i]]));
 function dec(s){const a=x.readInt16BE(s.start);if(a>0){assert(s.end-s.start===2);return a-1;}
   const b=x.readInt16BE(s.start+2);assert(a<0&&b>0&&s.end-s.start===4);return b*32767-a-1;}
 function field(n,k,t,len){const s=D.get(n.index+':'+n.name+'.'+k);
   assert(s?.kind===t&&s.start>=n.start&&s.end<=n.end&&(!len||s.end-s.start===len)&&dec(id.get(n.index))===n.index&&x.readInt16BE(n.start)===n.type);
   return s;}
 function ptr(n,k){const j=dec(field(n,k,'p'));assert(j===n.values[k]);return j;}
 function get(n,k){return N.get(ptr(n,k));}
 function ch(n,k){const c=String.fromCharCode(x[field(n,k,'c',1).start]);assert(c===n.values[k]);return c;}
 function val(n,k,len=3){const a=field(n,k,len===1?'f':'v',len*8);return [n.values[k]].flat().map((v,j)=>{
   const p=a.start+j*8;assert(Number.isFinite(v)&&Object.is(v,x.readDoubleBE(p))&&x.readBigUInt64BE(p)!==0xc2bc928f996e0000n);
   return exact(v);});}
 function faceUse(f){
   const l=get(f,'loop'),F0=get(l,'face'),s=get(F0,'surface');
   assert(F0?.name==='FACE'&&ptr(s,'owner')===F0.index&&ptr(l,'fin')===f.index&&ptr(f,'forward')===f.index&&ptr(f,'backward')===f.index);
   assert([get(F0,'shell'),get(F0,'front_shell')].every(a=>a?.name==='SHELL'&&(ptr(a,'body')===b.ptr||ptr(get(a,'region'),'body')===b.ptr)));
   return {face:F0,loop:l,support:s,fin:f,sense:sense(ch(F0,'sense'))*sense(ch(s,'sense'))};}
 const rows=[];
 for(const e of g.nodes.filter(n=>n.name==='EDGE')){
   const c=get(e,'curve'),f=get(e,'fin'),o=get(f,'other');
   assert(c.name==='CIRCLE'&&ptr(c,'owner')===e.index&&ptr(e,'owner')===b.ptr&&ptr(o,'other')===f.index&&
      ptr(f,'edge')===e.index&&ptr(o,'edge')===e.index&&[f,o].every(q=>ptr(q,'vertex')===0&&ptr(q,'curve')===0)&&ch(f,'sense')==='+'&&ch(o,'sense')==='-');
   const pair=[f,o].map(faceUse),i=pair.findIndex(r=>r.support.name==='SPHERE'),S0=pair[i],P1=pair[1-i];
   assert(i>=0&&P1.support.name==='PLANE');
   const C=val(c,'centre'),n=val(c,'normal'),v=val(c,'x_axis'),[r]=val(c,'radius',1),
         O=val(S0.support,'centre'),[R]=val(S0.support,'radius',1),A0=val(P1.support,'normal'),Q0=val(P1.support,'pvec');
   assert(!zero(n)&&!zero(A0)&&R>0n&&r>0n);
   const V0=subtract(C,O),norm=sq(V0),d=dot(subtract(C,Q0),A0),
         aligned=zero(cross(V0,n)),planeParallel=zero(cross(n,A0)),exactFrame=sq(n)===Q&&sq(v)===Q&&dot(n,v)===0n;
   const residual=norm+r*r-R*R, nn=sq(n);
   const transverse=sq(cross(V0,n));
   assert(transverse===norm*nn-dot(V0,n)**2n);
   const shiftPower=transverse?Math.floor(bin(16n*r*r*transverse,nn*Q*Q)[0]/2):null;
   const rawV=cross(n,v);
   const rawModes=[v.map(z=>z*U),rawV];
   const rawAntipodal=rawModes.map(a=>{
      const w=V0.map((z,k)=>z*Q+r*a[k]),q=V0.map((z,k)=>z*Q-r*a[k]);
      const delta=sq(w)-sq(q);
      assert(delta===4n*r*Q*dot(V0,a));
      return {sign:sign(delta),powersMetres2:bin(delta,U**6n)};
   });
   assert(!zero(n)&&!zero(v)&&!zero(rawV));
   assert(transverse);
   const outN=A0.map(z=>BigInt(P1.sense)*z);
   const outward=dot(V0,outN)>0n;
   let uniform=null,cardinal=null;
   if(exactFrame){
    const w=cross(n,v);
    cardinal=[v.map(z=>z*U),w].flatMap(u=>[1n,-1n].map(s=>{
      const P=V0.map((z,k)=>z*Q+s*r*u[k]);
      return sq(P)-R*R*Q*Q;
    }));
    if(aligned){assert(cardinal.every(z=>z===residual*Q*Q));uniform=residual;}
   }
   rows.push({edge:e.index,circle:c.index,cap:P1.face.index,plane:P1.support.index,sphereFace:S0.face.index,sphere:S0.support.index,
      fins:[f.index,o.index],sphereOutwardSense:S0.sense,exactFrame,aligned,planeParallel,planeGapMetresPower:d&&bin(d*d,sq(A0)*Q).map((x,i,a)=>i?Math.floor(a[0]/2)+1:Math.floor(x/2))||null,
      geometricCircleAntipodalSquaredRadiusSpreadMetres2Power:shiftPower===null?null:[shiftPower,shiftPower+1],
      rawAffineAntipodal:rawAntipodal,rawReferencePerpendicular:dot(n,v)===0n,rawAffineNoOpenPlaneArc:!!d,
      capOutward:outward,sphereSquaredRadialUniform:uniform!==null,
      sphereSquaredRadialResidual:uniform===null?null:{sign:sign(uniform),binMetres2:bin(uniform,Q)},
      sphereCardinalWitnesses:cardinal?.map(z=>({sign:sign(z),binMetres2:bin(z,U**6n)}))??null});

 }
 assert(top.regions===2&&top.shells===2&&top.edges===3&&top.vertices===0&&top.roles.twoAttachedFINs===3&&
        !Object.keys(top.failures).length&&top.regionShells.every(r=>r[1]===1&&r[2][0]===1&&r[2][1]===null));
 assert(rows.filter(r=>!!r.planeGapMetresPower).length===1&&rows.every(r=>!r.exactFrame&&!r.aligned&&r.planeParallel));
 assert(rows.length===3&&new Set(rows.map(r=>r.sphere)).size===1&&new Set(rows.map(r=>r.cap)).size===3);
 out={h,code:A.code,configDirectory:prior.cfg,activeSelector:'not claimed',primaryEmpty:true,localFrame:0,stream:hash(local),expanded:hash(x),body:b.ptr,top,rows};
}
assert(out);console.log(JSON.stringify(out));
