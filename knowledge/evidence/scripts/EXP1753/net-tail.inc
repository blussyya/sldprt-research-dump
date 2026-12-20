const rows=[],totals={};
const wanted=new Map(JSON.parse(fs.readFileSync(CHECK)).rows.filter(q=>q.group==='net').map(q=>[q.h,q]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=wanted.get(h);
 if(!q)continue;wanted.delete(h);
 const cfg=q.sel?.selected;
 if(cfg===null||cfg===undefined){bump(totals,'unselected');continue;}
 const A=L.archive(raw);
 assert.equal(A.code,q.code);
 const name=A.names.find(n=>{
    const m=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(n);
    return m&&Number(m[1]??0)===cfg;
 });
 if(!name){bump(totals,'missingPartition');continue;}
 const stream=A.read(name),s=P.sections(stream,0,codec);
 if(s.error||!s.out?.length||s.out[0].kind!=='partition'){
   bump(totals,'unsupportedPartition');continue;
 }
 const bytes=Buffer.from(s.out[0].body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.consumed!==g.total||g.header.littleEndian){
    bump(totals,'unsupportedTransmit');continue;
 }
 bump(totals,'complete');
 const counts=g.nodes.reduce((c,n)=>(c[n.name]=(c[n.name]??0)+1,c),{});
 if(counts.BODY!==1||counts.LIST!==1||counts.POINTER_LIS_BLOCK!==1){
    bump(totals,'otherRoster');continue;
 }
 const b=inspect(bytes,g);
 if(!b?.ranges){bump(totals,b?.refusal??'otherFraming');continue;}
 bump(totals,'ownedList');
 rows.push({h,code:q.code,config:cfg,stream:null,frame:0,
    streamDigest:sha(stream),expandedDigest:sha(bytes),bytes:bytes.length,...b});
}
assert.equal(wanted.size,0);
console.error(JSON.stringify(totals));
console.log(JSON.stringify(rows.sort((a,b)=>a.h.localeCompare(b.h))));
