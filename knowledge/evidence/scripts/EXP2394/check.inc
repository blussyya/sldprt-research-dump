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
function audit(bytes,g,N){
 const sp=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 function span(n,k){const s=sp.get(n.index+':'+n.name+'.'+k);assert(s&&s.start>=n.start&&s.end<=n.end);return s;}
 function ptr(n,k){
  const s=span(n,k);assert(s.kind==='p');
  const a=bytes.readInt16BE(s.start),v=a>0?a-1:bytes.readInt16BE(s.start+2)*32767-a-1;
  assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k]);return v;
 }
 const get=(n,k)=>N.get(ptr(n,k));
 function words(n,k){
  const s=span(n,k),v=[n.values[k]].flat();assert(s.end-s.start===v.length*8);
  return v.map((x,i)=>{assert(Number.isFinite(x)&&Object.is(x,bytes.readDoubleBE(s.start+i*8)));return exact(x);});
 }
 const sq=x=>dot(x,x);
 function senseWord(n){
  const a=span(n,'sense'),ch=String.fromCharCode(bytes[a.start]);
  assert(a.kind==='c'&&a.end===a.start+1&&ch===n.values.sense&&(ch==='+'||ch==='-'));
  return ch==='+'?1:-1;
 }
 const unit=exact(1), unit2=unit*unit;
 const frame=(n,a,x)=>{const A=words(n,a),U=words(n,x);return sq(A)===unit2&&sq(U)===unit2&&dot(A,U)===0n;};
 const owns=f=>{
   if(f?.name!=='FACE')return 0;
   const ss=[get(f,'shell'),get(f,'front_shell')];
   if(ss.some(s=>s?.name!=='SHELL'))return 0;
   const rr=ss.map(s=>get(s,'region'));
   if(rr.some(r=>r?.name!=='REGION'))return 0;
   const b=ptr(rr[0],'body');return b&&b===ptr(rr[1],'body')&&N.get(b)?.name==='BODY'?b:0;
 };
 const shellContains=(f,k,head,link,prev)=>{
   const shell=get(f,k),seen=new Set();let q=get(shell,head),last=0;
   while(q?.name==='FACE'&&!seen.has(q)&&ptr(q,k)===shell.index&&ptr(q,prev)===last){
     seen.add(q);last=q.index;q=get(q,link);
   }
   return !q&&seen.has(f);
 };
 const shellPair=f=>shellContains(f,'shell','face','next','previous')&&shellContains(f,'front_shell','front_face','next_front','previous_front');
 const res=[];
 for(const f of g.nodes.filter(x=>x.name==='FACE')){
   const s=get(f,'surface');if(s?.name!=='TORUS')continue;
   const owner=owns(f),row={face:f.index,torus:s.index,owner};
   const out=(state,extra={})=>res.push({...row,state,...extra});
   if(!owner) {out('body scope not independently bound');continue;}
   const ls=[];let l=get(f,'loop');
   while(l?.name==='LOOP'&&!ls.includes(l)&&ptr(l,'face')===f.index){ls.push(l);l=get(l,'next');}
   if(l||ls.length!==2){out('not two complete owned loops');continue;}
   const O=words(s,'centre'),A=words(s,'axis'),[R]=words(s,'major_radius'),[r]=words(s,'minor_radius');
   if(!frame(s,'axis','x_axis')||!(R>r&&r>0n)){out('torus frame or radii withheld');continue;}
   const pairs=[]; let fail=null;
   for(const l of ls){
     const z=get(l,'fin');
     if(z?.name!=='FIN'||ptr(z,'loop')!==l.index||ptr(z,'forward')!==z.index||ptr(z,'backward')!==z.index){fail='not singleton FIN loops';break;}
     const o=get(z,'other'),e=get(z,'edge'),c=e?.name==='EDGE'?get(e,'curve'):null;
     if(c?.name!=='CIRCLE'||o?.name!=='FIN'||ptr(o,'other')!==z.index||ptr(o,'edge')!==e.index||ptr(e,'owner')!==owner||
        [z,o].some(w=>ptr(w,'vertex')||ptr(w,'curve'))||senseWord(z)!==-senseWord(o)||
        ptr(e,'fin')!==(senseWord(z)===1?z.index:o.index)){fail='not reciprocal direct vertexless ring';break;}
     const pl=get(o,'loop'), pf=pl?.name==='LOOP'?get(pl,'face'):null;
     if(owns(pf)!==owner||pf===f){fail='peer face not separately bound in BODY';break;}
     let h=get(pl,'fin'),found=false;const seen=new Set();
     while(h?.name==='FIN'&&!seen.has(h.index)&&ptr(h,'loop')===pl.index){
       if(h===o)found=true;seen.add(h.index);const n=get(h,'forward');
       if(n?.name!=='FIN'||ptr(n,'backward')!==h.index)break;
       h=n;
     }
     if(!found||h!==get(pl,'fin')){fail='peer FIN off its complete loop';break;}
     let q=get(pf,'loop');const rt=new Set();
     while(q?.name==='LOOP'&&!rt.has(q)&&ptr(q,'face')===pf.index){rt.add(q);q=get(q,'next');}
     if(q||!rt.has(pl)){fail='peer loop off actual face list';break;}
     const P0=words(c,'centre'),D=words(c,'normal'),[rr]=words(c,'radius');
     if(rr<=0n||!frame(c,'normal','x_axis')||!zero(cross(D,A))||!zero(cross(subtract(P0,O),A))){fail='literal ring not exact unit coaxial';break;}
     const H=dot(subtract(P0,O),A),Q=(rr-R)*unit;
     const F=H*H+Q*Q-r*r*unit2;
     const p=get(pf,'surface');let peer=null;
     if(p?.name==='PLANE'){
       const n=words(p,'normal'),b=words(p,'pvec');
       peer=!zero(n)&&zero(cross(n,D))&&dot(n,subtract(P0,b))===0n;
     }
     if(p?.name==='CYLINDER'){
       const n=words(p,'axis'),b=words(p,'pvec'),[pr]=words(p,'radius');
       peer=frame(p,'axis','x_axis')&&zero(cross(n,D))&&zero(cross(subtract(P0,b),D))&&rr===pr;
     }
     const w=sign(dot(D,A))*senseWord(c)*senseWord(z);
     pairs.push({edge:e.index,curve:c.index,fin:z.index,peerFin:o.index,loop:l.index,peerFace:pf.index,peerType:p?.name??null,peerSupport:p?.index??null,torusResidualSign:sign(F),peerRingExact:peer,circleSense:senseWord(c),finSense:senseWord(z),peerFinSense:senseWord(o),ringAxisSign:sign(dot(D,A)),w,H,Q});
   }
   if(fail){out(fail);continue;}
   if(pairs[0].edge===pairs[1].edge){out('same ring EDGE twice');continue;}
   pairs.sort((a,b)=>b.w-a.w);
   const [a,b]=pairs;
   const rings=pairs.map(({H,Q,...z})=>({...z,axialSign:sign(H),radialOffsetSign:sign(Q)}));
   const detail={rings};
   if(pairs.some(z=>z.torusResidualSign)){out('literal circle off torus',detail);continue;}
   if(pairs.some(z=>z.peerRingExact!==true)){out('exact torus rings without two checked reciprocal peer supports',detail);continue;}
   if(a.w!==1||b.w!==-1){out('not opposing loop windings',detail);continue;}
   const det=a.H*b.Q-a.Q*b.H, direction=senseWord(s)*senseWord(f);
   const tangents=pairs.every(k=>k.H===0n&&k.Q!==0n&&k.peerType==='CYLINDER'||k.Q===0n&&k.H!==0n&&k.peerType==='PLANE');
   const quarter=tangents&&det!==0n&&sign(det)===-direction;
   if(quarter&&(!shellPair(f)||rings.some(v=>!shellPair(N.get(v.peerFace)))||
      rings.some(v=>g.nodes.filter(n=>n.name==='FIN'&&ptr(n,'edge')===v.edge).length!==2))){
     out('complete shell roster or two-FIN count refused',detail);continue;
   }
   if(quarter)assert(pairs.every(x=>x.H*x.H+x.Q*x.Q===r*r*unit2)&&a.H*b.H+a.Q*b.Q===0n&&sign(-det)!==-direction);
   const half=tangents&&a.Q===0n&&b.Q===0n&&a.H===-b.H;
   if(!quarter&&!half){out('exact oriented ring placement without checked quarter or half branch',detail);continue;}
   out('exact bounded oriented torus band',{...detail,meridian:quarter?'quarter':'half',nativeDirection:direction,faceSense:senseWord(f),torusSense:senseWord(s),halfRadialSide:half?-sign(a.H)*direction:null,reversedBranchRejected:quarter});
 }
 return res;
}
const getJSON=k=>JSON.parse(fs.readFileSync(process.env[k]));
const pins=new Map([...getJSON('NETPIN'),...getJSON('ORIPIN')].map(x=>[x.h,x]));
const prior=getJSON('TORUS');
const inv=JSON.parse(fs.readFileSync(S+'/EXP2082/inventory.json'));
const candidates=prior.filter(r=>!inv.solids.some(a=>a.fileSHA256===r.h)&&!inv.sheets.some(a=>a.fileSHA256===r.h));
const keep=new Map(candidates.map(r=>[r.h,r])),data=[];
const z=require('node:zlib');const codec={inflate:input=>{const q=z.inflateSync(input,{info:true,maxOutputLength:128*1024*1024});assert.equal(q.engine.bytesWritten,input.length);return q.buffer;},inflateRaw:z.inflateRawSync};
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),old=keep.get(h);
 if(!old||old.group!==group)continue;
 keep.delete(h);
 const pp=pins.get(h),q=proof.get(h);
 const entry={h,group,code:old.code,config:old.config,priorRefusal:old.status};
 if(pp?.status!=='complete'||pp.config!==old.config||q.sel.selected!==old.config){data.push({...entry,route:'not pinned complete ordinary'});continue;}
 const A=L.archive(raw),pattern=new RegExp('^(?:Contents/)?(?:'+(pp.config===0?'(?:Config-0-)?':'Config-'+pp.config+'-')+'Partition)$','i');
 const names=A.names.filter(n=>pattern.test(n));
 assert(names.length===1);
 const x=A.read(names[0]),p=P.sections(x,0,codec);
 assert(!p.error&&p.out[0].kind==='partition');
 const bytes=Buffer.from(p.out[0].body),g=X.parse(bytes,true),N=new Map(g.nodes.map(n=>[n.index,n]));
 assert(hash(x)===pp.streamDigest&&hash(bytes)===pp.digest&&!g.error&&g.terminated&&g.total===g.consumed&&!g.header.littleEndian);
 data.push({...entry,stream:pp.streamDigest,expanded:pp.digest,faces:audit(bytes,g,N)});
}
assert(!keep.size);
console.log(JSON.stringify(data.sort((a,b)=>a.h.localeCompare(b.h))));
