function inspect(xt,g,t,proof){
 const bytes=xt, N=new Map(g.nodes.map(n=>[n.index,n])),S0=new Map(g.spans.map(x=>[x.node+':'+x.label,x]));
 const counts={}, edges=[];
 const emit=k=>counts[k]=(counts[k]??0)+1;
 const suffix=(n,k)=>n?S0.get(n.index+':'+n.name+'.'+k):null;
 const read16=p=>xt.readInt16BE(p);
 const types=g.spans.filter(s=>s.label==='node_index');
 assert(types.length===g.nodes.length);
 const ids=new Map(g.nodes.map((n,i)=>[n.index,types[i]])),seen=new Set();
 function decodePtr(a,end){
   assert(a+2<=end);
   const first=read16(a);
   assert(first!==0);
   if(first>0)return [first-1,2];
   assert(a+4<=end);
   const second=read16(a+2);assert(second>0);
   return [second*32767-first-1,4];
 }
 function rawNode(n){
   if(seen.has(n.index))return;
   const s=ids.get(n.index),[i,w]=decodePtr(s.start,s.end);
   assert(i===n.index&&w===s.end-s.start&&read16(n.start)===n.type);
   if(n.length!==null)assert.equal(xt.readInt32BE(s.start-4),n.length);
   seen.add(n.index);
 }
 function ptr(n,k){
   if(!n)return null;
   const s=suffix(n,k);
   if(!s||s.start===s.end||s.kind!=='p'||Array.isArray(n.values[k]))return null;
   rawNode(n);
   assert(s.start>=n.start&&s.end<=n.end);
   const [i,w]=decodePtr(s.start,s.end);
   assert(i===n.values[k]&&i===s.value&&w===s.end-s.start);
   return i;
 }
 const get=(n,k)=>N.get(ptr(n,k));
 const roots=g.nodes.filter(n=>n.name==='BODY');
 assert(roots.length===1);
 const [body]=roots;rawNode(body);
 const memberships=[];
 for(const a of g.nodes){
   if(a.name!=='ATTRIBUTE'||get(a,'owner')!==body)continue;
   const d=get(a,'definition'),id=get(d,'identifier');
   assert(d?.name==='ATTRIB_DEF'&&id?.name==='ATT_DEF_ID');
   if(id.values.string!=='BODY_IN_LIGHTWEIGHT_PERM')continue;
   const s=suffix(a,'fields');assert(s.kind==='p'&&Array.isArray(s.value));
   const A=[];let at=s.start;
   for(const v of s.value){
      const [i,w]=decodePtr(at,s.end);assert(v===i);A.push(N.get(i));at+=w;
   }
   assert(at===s.end);
   const ints=A.filter(q=>q?.name==='INT_VALUES');assert(ints.length===1);
   const [v]=ints, f=suffix(v,'values');
   assert(f.kind==='d'&&f.end-f.start===4&&v.values.values.length===1);
   const value=xt.readInt32BE(f.start);assert(value===v.values.values[0]);
   memberships.push([value,f.start,f.end]);
 }
 assert(memberships.length<=1);
 // Source geometry words stay ephemeral; the report keeps offsets and verdicts.
 function words(n,k,num){
   if(!n)return null;
   const s=suffix(n,k);if(!s||s.start===s.end)return null;
   rawNode(n);
   const v=[n.values[k]].flat();
   assert(s.kind===(num===3?'v':'f')&&s.start>=n.start&&s.end<=n.end&&s.end-s.start===8*num&&v.length===num);
   return v.map((x,i)=>{
      const at=s.start+8*i,b=bytes.subarray(at,at+8),word=b.toString('hex'),y=b.readDoubleBE();
      assert(word==='c2bc928f996e0000'?x===null:Object.is(x,y));
      return [at,word];
   });
 }
 function savedSense(n){
   if(!n)return null;
   const s=suffix(n,'sense');if(!s||s.end===s.start)return null;
   rawNode(n);
   assert(s.kind==='c'&&s.end===s.start+1&&s.start>=n.start&&s.end<=n.end);
   const ch=String.fromCharCode(xt[s.start]);assert(ch===n.values.sense);
   return [s.start,ch];
 }
 function vertex(fin){
   const v=ptr(fin,'vertex');
   if(v===0)return {vertex:v,state:'literal null'};
   const V=N.get(v),p=get(V,'point');
   if(V?.name!=='VERTEX'||get(V,'owner')!==body||p?.name!=='POINT'||get(p,'owner')!==V)
      return {vertex:v,state:'unbound'};
   return {vertex:v,point:p.index,state:'bound',pointXYZ:words(p,'pvec',3),word:words(V,'tolerance',1)?.[0]??null};
 }
 function chain(head,kind,k,member,valid,ring=false){
   if(!head)return false;
   let n=head;const seen=new Set();
   for(;;){
      if(n?.name!==kind||!valid(n))return false;
      if(seen.has(n.index))return n===head&&seen.has(member.index);
      seen.add(n.index);
      const next=ptr(n,k);
      if(next===0)return !ring&&seen.has(member.index);
      if(next===null)return false;
      n=N.get(next);
   }
 }
 function faceScope(f){
   if(ptr(f,'loop')===0)return 'literal unlooped';
   const L=get(f,'loop'),F=get(L,'face');
   if(L?.name!=='LOOP'||F?.name!=='FACE')return 'incomplete FIN LOOP FACE';
   const b=new Set();
   for(const k of ['shell','front_shell']){
      const s=get(F,k);if(s?.name!=='SHELL')continue;
      const r=get(s,'region');
      for(const q of [get(s,'body'),r?.name==='REGION'?get(r,'body'):null])
         if(q?.name==='BODY')b.add(q.index);
   }
   if(b.size!==1||!b.has(body.index))return 'different or unbound body';
   if(!chain(get(F,'loop'),'LOOP','next',L,n=>get(n,'face')===F))return 'loop absent from FACE chain';
   // FIN forward is a ring, not an EDGE sharing list.
   if(!chain(get(L,'fin'),'FIN','forward',f,n=>get(n,'loop')===L,true))return 'FIN absent from LOOP chain';
   return 'actual BODY LOOP FACE';
 }
 /* Reuse the exact counted interval checks from EXP2451. */
 /* intervalCheck */
 for(const e of g.nodes.filter(n=>n.name==='EDGE')){
   const primary=ptr(e,'curve');
   if(primary===null){emit('omitted EDGE.curve');continue;}
   if(primary!==0){emit('nonzero EDGE.curve');continue;}
   emit('literal null EDGE.curve');
   const f=get(e,'fin'),o=get(f,'other');
   const row={edge:e.index,body:ptr(e,'owner'),primary:field(e,'curve'),edgeWord:words(e,'tolerance',1)?.[0]??null};
   if(get(e,'owner')!==body||f?.name!=='FIN'||o?.name!=='FIN'||f===o||get(o,'other')!==f||get(f,'edge')!==e||get(o,'edge')!==e){
      row.state='reciprocal EDGE pair withheld';edges.push(row);continue;
   }
   row.state='reciprocal EDGE pair';
   row.terms=[f,o].map(v=>{
      const other=v===f?o:f,L=get(v,'loop'),F=get(L,'face'),H=get(F,'surface'),T=get(v,'curve'),S=get(T,'basis_curve'),B=get(S,'b_curve');
      const scope=faceScope(v),curve=field(v,'curve');
      const term={fin:v.index,other:other.index,scope,loop:ptr(v,'loop'),face:F?.index??null,host:H?.index??null,hostType:H?.name??null,
                  curve,trim:T?.index??null,sp:S?.index??null,bCurve:B?.index??null,
                  sense:[savedSense(v),savedSense(T),savedSense(S),savedSense(B)],vertex:vertex(v)};
      if(scope!=='actual BODY LOOP FACE'){
         term.state=scope==='literal unlooped'&&curve.value===0?'unlooped null override':'withheld face route';return term;
      }
      if(T?.name!=='TRIMMED_CURVE'||get(T,'owner')!==v||S?.name!=='SP_CURVE'||!H){
         term.state='withheld typed trim';return term;
      }
      term.state='owned FIN trim';
      term.savedHost=field(S,'surface');term.original=field(S,'original');
      term.faceWord=words(F,'tolerance',1)?.[0]??null;
      term.originalWord=words(S,'tolerance_to_original',1)?.[0]??null;
      term.trimXYZ=['point_1','point_2'].map(k=>words(T,k,3));
      term.interval=checkInterval(e,v,other);
      return term;
   });
   edges.push(row);
 }
 return {counts,body:body.index,member:memberships[0]??null,edges};
}
