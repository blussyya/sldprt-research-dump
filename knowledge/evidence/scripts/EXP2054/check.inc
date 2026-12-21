 function trace(f){
  const l=get(f,'loop'),face=get(l,'face'),support=get(face,'surface');
  assert(l.type===15&&face.type===14&&[get(face,'shell'),get(face,'front_shell')].every(s=>s.type===13&&
    (ptr(s,'body')===body.ptr||ptr(get(s,'region'),'body')===body.ptr)));
  const seen=new Set();let cur=get(l,'fin');
  while(cur?.type===17&&!seen.has(cur.index)){
   seen.add(cur.index);const z=get(cur,'forward');assert(z.type===17&&ptr(cur,'loop')===l.index&&ptr(z,'backward')===cur.index);cur=z;
  }
  assert(cur.index===ptr(l,'fin')&&seen.has(f.index));
  return {face,support,loop:l.index,fin:f.index};
 }
 function point(f){
  const v=get(f,'vertex'),p=get(v,'point');assert(v.type===18&&p.type===29&&ptr(v,'owner')===body.ptr&&ptr(p,'owner')===v.index);
  return {v:v.index,p:p.index,P:words(p,'pvec')};
 }
 function Ptest(a,b){
  const j=a.findIndex(x=>x!==0n);
  return b.every((x,k)=>a[j]*x===a[k]*b[j]);
 }
 const rows=[];
 for(const e of g.nodes.filter(x=>x.name==='EDGE')){
  const c=get(e,'curve');if(c?.name!=='LINE')continue;
  const f=get(e,'fin'),o=get(f,'other'),sides=[f,o].map(trace);
  if(!sides.every(x=>x.support.name==='SWEPT_SURF'))continue;
  assert(ptr(e,'owner')===body.ptr&&f.type===17&&o.type===17&&ptr(o,'other')===f.index&&ptr(f,'edge')===e.index&&ptr(o,'edge')===e.index);
  assert(senseWord(f)===1&&senseWord(o)===-1);
  const O=words(c,'pvec'),D=words(c,'direction'),V=[o,f].map(point);
  assert(!zero(D)&&V[0].v!==V[1].v);
  const ends=V.map(t=>zero(cross(subtract(t.P,O),D)));
  const side=sides.map(({face,support,loop,fin})=>{
   const A=words(support,'sweep'),[s]=words(support,'scale'),b=profile(get(support,'section'));
   assert(!zero(A)&&s!==0n&&b!==null);
   const clamped=b.ext.slice(0,b.p+1).every(t=>t===b.ext[b.p])&&b.ext.slice(-b.p-1).every(t=>t===b.ext[b.H.length]);
   assert(Ptest(A,D)===zero(cross(A,D)));
   const cp=b.H.map(v=>v.slice(0,3).map((j,k)=>j*U-O[k]*v[3]));
   const controls=cp.map((v,i)=>({v,weight:b.H[i][3]}));
   assert(cp.every(v=>zero(cross(v,A))===Ptest(A,v)));
   const candidateEnds=clamped&&!b.periodic?[0,cp.length-1].filter(j=>zero(cross(cp[j],A))):[];
   const separation=[];
   for(let k=0;k<3;k++){
     const vv=controls.map(t=>cross(t.v,A)[k]);
     const i=(k+1)%3,j=(k+2)%3;
     const vv2=b.H.map(v=> (v[i]*U-O[i]*v[3])*A[j]-(v[j]*U-O[j]*v[3])*A[i]);
     assert(vv2.every((t,j)=>t===vv[j]));
     if(vv.every(t=>t>0n)||vv.every(t=>t<0n))separation.push(k);
   }
   return {face:face.index,surface:support.index,loop,fin,nurbs:b.nurbs,section:b.curve,
      sweepUnit:sq(A)===U*U,sweepParallel:zero(cross(A,D)),scaleOne:s===U,degree:b.p,periodic:b.periodic,rational:b.rational,
      clamped,matchingSectionEnds:candidateEnds.map(j=>j===0?'start':'end'),projectedControlSeparationAxes:separation};
  });
  rows.push({edge:e.index,storedEdge:e.values.node_id,line:c.index,vertices:V.map(({v,p})=>[v,p]),ends,
   rawForwardVertexOrder:senseWord(c)*sign(dot(subtract(V[1].P,V[0].P),D)),auxFin:[f,o].map(a=>ptr(a,'curve')),side});
 }
 return rows;
}
const h='273a8d53e3c70b274bc65e507ad24ceea6e8ce22f0eefae5e99eb5dcaf737abc';
const q=JSON.parse(fs.readFileSync(MAN)).rows.find(x=>x.h===h);
const f=fs.readdirSync(FIX,{recursive:true}).find(x=>/^273a8d53.*\.sldprt$/i.test(path.basename(x))&&hash(fs.readFileSync(path.join(FIX,x)))===h);
const source=fs.readFileSync(path.join(FIX,f)), A=L.archive(source);
const cb=k=>{const n=A.exact(k);return n?A.read(n).toString('base64'):null;};
const config=L.select(A,JSON.parse(require('node:child_process').execFileSync('python3',['-B',S+'/EXP1284/check_cmgr_rows.py',S],{
 input:JSON.stringify({[h]:{code:A.code,cmgr:cb('CMgr'),header:cb('CMgrHdr2')}})}))[h]);
assert.deepEqual(config,q.sel);
assert(config.selected===0&&A.code===15000&&A.names.every(n=>!/^(?:Contents\/)?Config-0-FeatureBodies\/LocalBodies$/i.test(n)));
const names=A.names.filter(n=>/^(?:Contents\/)?Config-0-Partition$/i.test(n));assert(names.length===1);
const stream=A.read(names[0]),p=P.sections(stream,0,codec);assert(!p.error&&p.out[0].kind==='partition');
const x=Buffer.from(p.out[0].body),g=X.parse(x,true),N=new Map(g.nodes.map(n=>[n.index,n])),mem=L.bodies(g);
assert(g.terminated&&!g.error&&g.total===g.consumed&&!g.header.littleEndian&&mem.length===1&&mem[0].member===1&&mem[0].type==='solid');
const M=B.build(g),top=topology(g,mem[0],N);
assert(M.faces.length===76&&M.faces.length===q.native.faces&&!Object.keys(top.failures).length);
const rows=checkProfiles(x,g,N,mem[0],q,M.edges);
assert(rows.length===20);
console.log(JSON.stringify({h,config:0,code:A.code,body:mem[0].ptr,primary:hash(stream),expanded:hash(x),top,rows}));
