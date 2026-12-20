const previous=JSON.parse(fs.readFileSync(process.env.P1745));
const frameMap=new Map(JSON.parse(fs.readFileSync(process.env.FRAMES)).frames.map(f=>[[f.h,f.stream,f.frame].join(':'),f]));
const files=new Map();
for(const x of previous.rows){
 const [h,i,j,c,chart,data,surface,slot,row,a,z,kind,alternate,valid,sd,ed]=x;
 assert(kind==='rounded'&&!alternate.length&&valid>0&&slot===1);
 const f=frameMap.get([h,i,j].join(':'));
 assert(f&&f.streamDigest===sd&&f.expandedDigest===ed&&z-a===16);
 const rows=files.get(h)??[];
 rows.push({i,j,c,chart,data,surface,slot,row,a,z,sd,ed,config:f.config});files.set(h,rows);
}
const captured=new WeakMap(),parse=X.parse;
X.parse=function(bytes,...args){const g=parse(bytes,...args);captured.set(g,Buffer.from(bytes));return g;};
const safe=/^(?:Contents\/)?(?:Partition|Config-\d+-(?:Partition|FeatureBodies\/LocalBodies))$/i;
const records=[],jobs=[],work=[];
function intBits(bits){
 const exp=bits>>52n&2047n;assert(exp!==2047n);
 const significand=(bits&((1n<<52n)-1n))+(exp===0n?0n:1n<<52n);
 return (bits>>63n?-significand:significand)<<(exp===0n?0n:exp-1n);
}
const dot=(p,q)=>p.reduce((z,x,i)=>z+x*q[i],0n);
const sub=(p,q)=>p.map((x,i)=>x-q[i]);
const cross=(p,q)=>[p[1]*q[2]-p[2]*q[1],p[2]*q[0]-p[0]*q[2],p[0]*q[1]-p[1]*q[0]];
const scale=1n<<1074n;
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw),targets=files.get(h);
 if(!targets)continue;
 files.delete(h);
 const q=proof.get(h);
 assert(q?.sel.selected!=null);
 const orig=L.archive(raw),streamSHA={};
 const a={...orig,names:orig.names.filter(n=>safe.test(n)),read(n){
  assert(safe.test(n));const b=orig.read(n);
  streamSHA[/LocalBodies$/i.test(n)?'local':'primary']=hash(b);return b;
 }};
 const r=L.sourceRows(a,{ids:[q.sel.selected]},false).get(q.sel.selected);
 const merged=L.graphSections(r,'native');
 assert(merged&&merged.M.faces.length===q.native.faces);
 const included=[...r.primary.slice(0,1).map(x=>['primary',x]),...r.local.map(x=>['local',x])].filter(([,x])=>x.parsed);
 const md=new Map(merged.parsed.nodes.map(n=>[n.index,n])),hidden=new Set(merged.parsed.hidden??[]);
 let offset=0;
 const source=included.map(([kind,src])=>{
  const g=src.parsed,bytes=captured.get(g);
  assert(bytes&&g.terminated&&!g.error&&g.consumed===g.total);
  const r={kind,src,g,bytes,digest:hash(bytes),offset};offset+=g.nodes.reduce((m,n)=>Math.max(m,n.index),0);
  return r;
 });
 const C={};const count=(k,n=1)=>{C[k]=(C[k]??0)+n;};
 const rows=[],distinctSelected=new Set();
 for(const t of targets){
  const result={archive:t,selectedConfig:q.sel.selected,source:null,status:null};
  rows.push(result);count('archiveRows');
  if(t.config!==q.sel.selected){result.status='otherNumberedConfiguration';count(result.status);continue;}
  const matches=source.filter(s=>s.digest===t.ed);
  if(matches.length!==1){result.status=matches.length?'ambiguousExpandedIdentity':'noSelectedExpandedIdentity';count(result.status);continue;}
  const it=matches[0];
  if(streamSHA[it.kind]!==t.sd){result.status='sameExpandedButOtherStreamIdentity';count(result.status);continue;}
  const {g,bytes,offset}=it,ns=new Map(g.nodes.map(n=>[n.index,n]));
  const spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
  const S=(n,f)=>n&&spans.get(n.index+':'+n.name+'.'+f);
  function ptr(p){
   const a=bytes.readInt16BE(p);
   if(a>0)return [a-1,2];assert(a<0);const z=bytes.readInt16BE(p+2);assert(z>0);return [z*32767-a-1,4];
  }
  function ptrs(n,f){
   const s=S(n,f);if(!s)return [];
   assert(s.kind==='p');const x=Array.isArray(s.value)?s.value:[s.value];
   let p=s.start;for(const v of x){const [j,w]=ptr(p);assert(v===j);p+=w;}
   assert(p===s.end&&JSON.stringify(s.value)===JSON.stringify(n.values[f]));return x;
  }
  const get=(n,f)=>ptrs(n,f)[0],ref=(n,f)=>ns.get(get(n,f));
  function chr(n,f){
   const s=S(n,f);assert(s&&s.kind==='c'&&s.end-s.start===1&&s.value===String.fromCharCode(bytes[s.start]));return s.value;
  }
  function xyz(n,f,subslot=0){
   const s=S(n,f);assert(s&&s.end-s.start>=24*(subslot+1));
   const a=s.start+24*subslot;
   const source=s.kind==='h'?s.value[subslot]:s.value;
   const raw=source.map((v,i)=>{const q=bytes.readDoubleBE(a+8*i);assert(Number.isFinite(q)&&Object.is(v,q));return intBits(bytes.readBigUInt64BE(a+8*i));});
   return {raw,span:[a,a+24],bytes:bytes.subarray(a,a+24)};
  }
  const words=(a,z)=>Array.from({length:(z-a)/8},(_,i)=>bytes.subarray(a+i*8,a+i*8+8).toString('hex'));
  function floats(n,f,k){
   const s=S(n,f),v=s.value.flat();
   assert(s&&s.kind===k&&s.end-s.start===8*v.length);
   for(const [i,x] of v.entries()){
    const a=s.start+i*8,raw=bytes.readDoubleBE(a);
    assert(Object.is(bytes.readBigUInt64BE(a)===0xc2bc928f996e0000n?null:raw,x));
   }
   return [s.start,s.end,bytes.subarray(s.start,s.end).toString('hex')];
  }
  function number(n,f,k){
   const s=S(n,f),w={u:1,l:1,n:2,d:4}[k],values=Array.isArray(s.value)?s.value:[s.value];
   assert(s&&s.kind===k&&s.end-s.start===w*values.length);
   for(const [i,v] of values.entries()){
    const a=s.start+i*w,x=w===1?bytes[a]:w===2?bytes.readInt16BE(a):bytes.readInt32BE(a);
    assert(k==='l'?(x===0||x===1)&&Boolean(x)===v:x===v);
   }
   return s.value;
  }
  function splineShape(b){
   const n=ref(b,'nurbs'),s=ref(b,'data');
   assert(n?.type===126&&s?.type===125);
   const c=ref(n,'bspline_vertices'),rational=number(n,'rational','l'),dim=number(n,'vertex_dim','n');
   assert(c?.type===45&&dim===(rational?4:3));
   return {controls:floats(c,'vertices','f'),dim,rational,axis:['u','v'].map(a=>{
    const k=ref(n,a+'_knots'),m=ref(n,a+'_knot_mult');
    assert(k?.type===128&&m?.type===127);
    return {periodic:number(n,a+'_periodic','l'),degree:number(n,a+'_degree','n'),nVerts:number(n,'n_'+a+'_vertices','d'),
            nKnots:number(n,'n_'+a+'_knots','d'),knots:floats(k,'knots','f'),mults:number(m,'mult','n'),
            original:floats(s,'original_'+a+'int','i'),extended:floats(s,'extended_'+a+'int','i')};
   })};
  }
  function scalar(n,f){
   const s=S(n,f);assert(s&&s.kind==='f'&&s.end-s.start===8&&Number.isFinite(s.value)&&Object.is(s.value,bytes.readDoubleBE(s.start)));
   return intBits(bytes.readBigUInt64BE(s.start));
  }
  const n=ns.get(t.c), ch=ref(n,'chart'),data=ref(n,'intersection_data'),supported=ptrs(n,'surface').map(k=>ns.get(k));
  assert(n?.type===38&&ch?.type===40&&ch.index===t.chart&&data?.name==='INTERSECTION_DATA'&&data.index===t.data&&
      supported[t.slot]?.type===124&&supported[t.slot].index===t.surface);
  const cspan=S(data,'values');assert(cspan.start+t.row*32+t.slot*16===t.a&&t.z<=cspan.end);
  const chart=xyz(ch,'hvec',t.row);
  result.source={kind:it.kind,expandedDigest:it.digest,selectedCurve:n.index+offset,chartPosition:chart.span};
  const m=md.get(n.index+offset),edge=ref(n,'owner');
  assert(m?.type===38&&m.values.owner===(edge?edge.index+offset:0));
  if(edge?.type!==16||get(edge,'curve')!==n.index){result.status='sameFrameWithoutDirectPrimaryOwner';count(result.status);continue;}
  const body=ref(edge,'owner'),bIndex=body?.index+offset, member=it.src.rows.find(o=>o.ptr===body?.index);
  if(body?.type!==12||member?.member!==1||hidden.has(bIndex)){result.status='bodyNotExplicitVisibleMemberOne';count(result.status);continue;}
  let cur=get(body,'edge'),prev=0,failed=false;const seen=new Set();
  while(cur){
   const e=ns.get(cur);
   if(e?.type!==16||seen.has(cur)||get(e,'owner')!==body.index||get(e,'previous')!==prev){failed=true;break;}
   seen.add(cur);prev=cur;cur=get(e,'next');
   if(cur===undefined){failed=true;break;}
  }
  if(failed||!seen.has(edge.index)){result.status='edgeOutsideCheckedBodyRoster';count(result.status);continue;}
  const f=ref(edge,'fin'),p=ref(f,'other');
  if(f?.type!==17||p?.type!==17||f.index===p.index||get(p,'other')!==f.index||get(f,'edge')!==edge.index||
      get(p,'edge')!==edge.index||get(f,'curve')!==0||get(p,'curve')!==0||chr(f,'sense')!=='+'||chr(p,'sense')!=='-'){
   result.status='nonreciprocalOrSubstituteFIN';count(result.status);continue;
  }
  function bodyOf(face){
   const from=new Set();
   for(const f of ['shell','front_shell']){
    const s=ref(face,f);
    if(!s)continue;
    if(s.type!==13)return undefined;
    const direct=ref(s,'body'),region=ref(s,'region'),rbody=ref(region,'body');
    if(direct){if(direct.type!==12)return undefined;from.add(direct.index);}
    if(region){if(region.type!==19||rbody?.type!==12)return undefined;from.add(rbody.index);}
   }
   return from.size===1?[...from][0]:undefined;
  }
  const faces=[p,f].map(y=>ref(ref(y,'loop'),'face'));
  if(faces.some(j=>j?.type!==14||bodyOf(j)!==body.index)||faces[0]===faces[1]||
     faces.map(f=>get(f,'surface')).sort((a,b)=>a-b).join()!==supported.map(f=>f.index).sort((a,b)=>a-b).join()){
   result.status='unprovedOwnedSupportPair';count(result.status);continue;
  }
  const spline=supported[t.slot],splineFace=faces.find(f=>get(f,'surface')===spline.index);
  if(get(spline,'owner')!==splineFace?.index){result.status='splineDirectOwnerBacklinkNotChecked';count(result.status);continue;}
  result.status='sameSelectedPrimarySource';count(result.status);distinctSelected.add(it.digest+':'+edge.index);
  result.ownership={edge:edge.index,body:body.index,visibleMember:member.member,faces:faces.map(f=>f.index),peer:[supported[0].index,supported[0].name]};
  const endpoints=[p,f].map(y=>{
   const v=ref(y,'vertex'),o=ref(v,'point');
   return v?.type===18&&o?.type===29&&get(v,'owner')===body.index&&get(o,'owner')===v.index?
       {v:v.index,p:o.index,pvec:xyz(o,'pvec')}:null;
  });
  let use=[];
  if(endpoints.every(Boolean)&&endpoints[0].v!==endpoints[1].v&&endpoints[0].p!==endpoints[1].p&&!endpoints[0].pvec.bytes.equals(endpoints[1].pvec.bytes))
   use=endpoints.flatMap((e,j)=>e.pvec.bytes.equals(chart.bytes)?[j]:[]);
  if(use.length)count('savedChartRowIsActualFINPoint');
  else count('noExactFINPointMatch');
  const limitUses=['start','end'].map((role,i)=>{
   const l=ref(n,role);
   if(l?.type!==41)return null;
   return {node:l.index,type:chr(l,'type'),hits:l.values.hvec.flatMap((_,j)=>xyz(l,'hvec',j).bytes.equals(chart.bytes)?[j]:[])};
  });
  const peer=supported[0],x=chart.raw,peerCheck={};
  const oSpan=(n,f)=>{const s=S(n,f);return [s.start,s.end];};
  if(peer.type===50){
   const o=xyz(peer,'pvec').raw,N=xyz(peer,'normal').raw;
   if(dot(N,N)>0n){
     const sign=p=>{const v=dot(sub(p,o),N);return v>0n?1:v<0n?-1:0;};
     peerCheck.kind='literalPlane';peerCheck.sign=sign(x);
     peerCheck.FINSigns=endpoints.map(e=>e?sign(e.pvec.raw):null);
     jobs.push({edge:edge.index,shape:splineShape(spline),uv:words(t.a,t.z),xyz:words(...chart.span),origin:words(...oSpan(peer,'pvec')),normal:words(...oSpan(peer,'normal')),
        fin:endpoints.map(x=>x?words(...x.pvec.span):null),
        limit:['start','end'].map(role=>{
         const l=ref(n,role);
         return l?.type===41?l.values.hvec.map((_,j)=>words(...xyz(l,'hvec',j).span)):[];
        })});
     work.push({result,counts:C});
   }
  }else if(peer.type===51){
   const o=xyz(peer,'pvec').raw,A=xyz(peer,'axis').raw,R=scalar(peer,'radius'),D=sub(x,o),AA=dot(A,A);
   if(AA>0n&&R>0n){
    const ca=cross(D,A),q=dot(ca,ca)-R*R*AA;peerCheck.kind='literalCylinder';peerCheck.sign=q>0n?1:q<0n?-1:0;
   }
  }else if(peer.type===52){
   const o=xyz(peer,'pvec').raw,A=xyz(peer,'axis').raw,R=scalar(peer,'radius'),D=sub(x,o),AA=dot(A,A);
   const si=scalar(peer,'sin_half_angle'),co=scalar(peer,'cos_half_angle');
   if(AA===scale*scale&&R>0n&&co>0n){
    const axial=dot(D,A),radial=dot(D,D)*scale*scale-axial*axial;
    const values=[1n,-1n].map(v=>{const r=R*scale*co+v*axial*si;const q=radial*co*co-r*r;return r<=0n?'nonpositiveRadius':q>0n?1:q<0n?-1:0;});
    peerCheck.kind='literalCone';peerCheck.signEachSlope=values;
   }
  }
  if(peerCheck.kind)count(peerCheck.kind+':'+JSON.stringify(peerCheck.sign??peerCheck.signEachSlope));
  else count('peerPredicateNotAttempted');
  result.point={exactFIN:use,limitUses,peer:peerCheck};
  if(limitUses.some(l=>l?.hits.length))count('savedChartRowIsLiteralLIMIT');
  if(peerCheck.FINSigns)for(const sign of peerCheck.FINSigns)count('literalPlaneFIN:'+sign);
 }
 records.push({h,selectedConfig:q.sel.selected,distinctSelectedEdges:distinctSelected.size,source:source.map(({kind,digest,offset})=>({kind,digest,offset})),counts:C,rows});
 if(files.size===0)break;
}
assert(!files.size);
const exact=JSON.parse(require('node:child_process').execFileSync('python3',['-B',process.env.PEER,process.env.BSPLINE],
 {input:JSON.stringify(jobs),maxBuffer:2**20}).toString('utf8'));
assert(exact.length===work.length);
for(const [i,q] of exact.entries()){
 const w=work[i],label='unroundedSplinePlaneDot:'+q.sign;
 w.result.point.unroundedSplinePlane=q;
 w.counts[label]=(w.counts[label]??0)+1;
}
console.log(JSON.stringify(records.sort((a,b)=>a.h.localeCompare(b.h))));
