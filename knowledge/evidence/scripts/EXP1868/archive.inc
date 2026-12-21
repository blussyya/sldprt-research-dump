 function scan(raw,source){
   const G=Buffer.from(P.GUID),stream=sha(raw);
   let frame=0, priorEnd=0, streams=0;
   for(let i=raw.indexOf(G);i>=0;i=raw.indexOf(G,i+1)){
     bump(totals,source+'.guidHits');
     if(i<4||i-4<priorEnd){bump(totals,source+'.insideOrShort');continue;}
     const end=i+raw.readUInt32LE(i-4);
     if(end>raw.length||end<i+24){bump(totals,source+'.boundRefused');continue;}
     const result=P.sections(raw.subarray(0,end),i-4,codec);
     if(result.error||result.out.length!==1||result.out[0].start!==i-4||
        !['plain','partition'].includes(result.out[0].kind)){
        bump(totals,source+'.envelopeRefused');continue;
     }
     priorEnd=end; streams++;
     const xt=Buffer.from(result.out[0].body);
     add(xt,source,stream,frame++);
   }
   if(streams)bump(totals,source+'.withStrictFrame');
 }
 const matches=A.names.filter(n=>new RegExp('^(?:Contents/)?Config-'+cfg+'-FeatureBodies/LocalBodies$','i').test(n));
 const ordinary=A.names.filter(n=>{
   const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
   return m&&Number(m[1]??0)===cfg;
 });
 function add(xt,source,stream,frame){
   const g=X.parse(xt,true);
   if(g.error||!g.terminated||g.total!==g.consumed||g.header.littleEndian){
     bump(totals,source+'.nativeRefused');return;
   }
   bump(totals,source+'.complete');
   const b=extract(xt,g);
   bump(totals,source+'.companionNodes',b.counts.allCompanions??0);
   bump(totals,source+'.pairedCompactCharts',b.data.length);
   rows.push({h,code:q.code,config:cfg,stream:null,source,frame,
       streamDigest:stream,expandedDigest:sha(xt),bytes:xt.length,C:b.C,data:b.data,shapes:b.shapes,scope:b.scope});
 }
 if(matches.length>1)bump(totals,'LocalBodies.ambiguous');
 else if(matches.length===1){
   bump(totals,'LocalBodies.present');
   scan(A.read(matches[0]),'LocalBodies');
 } else bump(totals,'LocalBodies.absent');
 if(ordinary.length>1)bump(totals,'LaterPartition.ambiguous');
 else if(ordinary.length===1){
   const raw=A.read(ordinary[0]),stream=sha(raw),res=P.sections(raw,0,codec);
   if(res.error||!res.out.length||res.out[0].kind!=='partition'){
     bump(totals,'LaterPartition.initialFramingRefused');continue;
   }
   for(let i=1;i<res.out.length;i++){
     const s=res.out[i];
     if(s.kind!=='partition'){bump(totals,'LaterPartition.excluded:'+s.kind);continue;}
     bump(totals,'LaterPartition.present');
     add(Buffer.from(s.body),'LaterPartition',stream,i);
   }
 } else bump(totals,'LaterPartition.absent');

 const o=M.isOLE2(raw)?O.read(raw):null,ent=o?o.entries.filter(e=>e.type===2):M.readDirectory(raw);
 const targets=ent.filter(e=>new RegExp('^(?:Contents/)?Config-'+cfg+'-ResolvedFeatures$','i').test(e.name));
 if(targets.length>1)bump(totals,'ResolvedFeatures.ambiguous');
 else if(!targets.length)bump(totals,'ResolvedFeatures.absent');
 else{
   bump(totals,'ResolvedFeatures.present');
   const e=targets[0];
   const b=o?Buffer.from(o.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
   if(!o)assert(b.length===e.size&&M.crc32(b)===e.crc);
   scan(b,'ResolvedFeatures');
 }
