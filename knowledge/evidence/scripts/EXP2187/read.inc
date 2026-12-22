const audit=JSON.parse(fs.readFileSync(PROOF)).rows;
const inv=JSON.parse(fs.readFileSync(S+'/EXP2082/inventory.json'));
const excluded=new Set(['solids','sheets','additionalSourceCases'].flatMap(k=>inv[k].map(r=>r.fileSHA256)));
const admitted=new Map(inv.solids.filter(r=>inv.solids.filter(s=>s.fileSHA256===r.fileSHA256).length===1).map(r=>[r.fileSHA256,r]));
const roster=new Map(audit.filter(q=>q.sel.selected!=null&&q.explicit?.bodies===1&&q.native?.bodies===1&&q.all?.bodies===1&&q.explicit.faces===q.primaryFaces&&q.localKeptFaces===0&&!q.localUnreadable&&!q.primaryUnreadable&&!q.explicit.errors&&(!excluded.has(q.h)||admitted.has(q.h))).map(q=>[q.h,q]));
const count={},classes=new Map(),zlib=require('node:zlib');
const count1=k=>count[k]=(count[k]??0)+1;
for(const [group,root] of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=roster.get(h);
 if(!q||q.group!==group)continue;
 roster.delete(h); count1('pinnedSelectedSingleCandidate');
 const a=L.archive(raw),n=q.sel.selected, known=admitted.get(h);
 assert(+a.code===+q.code);
 if(known)assert(known.config===n);
 const m=a.names.filter(x=>new RegExp('^(?:Contents/)?(?:Config-'+n+'-)?Partition$','i').test(x)&&(!/^(Contents\/)?Partition$/i.test(x)||n===0));
 if(m.length!==1){count1('notUniquePrimaryName');continue;}
 const localName=a.names.some(s=>new RegExp('^(?:Contents/)?Config-'+n+'-FeatureBodies/LocalBodies$','i').test(s));
 const sb=a.read(m[0]), p=P.sections(sb,0,{inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync});
 const transmits=(p.out??[]).filter(x=>x.kind==='partition');
 if(p.error||transmits.length!==1){count1('notExactlyOnePrimaryTransmit');continue;}
 const bytes=Buffer.from(transmits[0].body),g=X.parse(bytes,true);
 if(g.error||!g.terminated||g.total!==g.consumed){count1('incomplete');continue;}
 const bodies=L.bodies(g);
 if(bodies.length!==1||bodies[0].member!==1||bodies[0].type!=='solid'||g.nodes.filter(r=>r.name==='BODY').length!==1){count1('notExactlyOneRawSolid');continue;}
 const digest=hash(bytes), v=classes.get(digest)??{bytes,data:[]};
 assert(bytes.equals(v.bytes));
 v.data.push({h,group,code:+q.code,config:n,selection:q.sel.why,localName,wholeProof:known?.wholeProof??null});
 classes.set(digest,v); count1('eligible');if(localName)count1('namedLocalStreamNeverOpened');
}
assert.equal(roster.size,0);
const pairedSizes=new Map();
for(const v of classes.values()) for(const r of v.data){
  const k=v.bytes.length,t=pairedSizes.get(k)??[0,0];t[r.wholeProof?0:1]++;pairedSizes.set(k,t);
  count1(r.wholeProof?'certifiedSource':'notInInventory');
}
const crossSize=[...pairedSizes.values()].filter(x=>x.every(Boolean));
count.crossInventorySameLengthGroups=crossSize.length;
count.crossInventorySameLengthPairs=crossSize.reduce((n,[a,b])=>n+a*b,0);
const dup=[...classes].filter(([,v])=>v.data.length>1).map(([digest,v])=>({digest,bytes:v.bytes.length,data:v.data.sort((a,b)=>a.h.localeCompare(b.h))})).sort((a,b)=>a.digest.localeCompare(b.digest));
console.log(JSON.stringify({count,distinct:classes.size,dup},null,0));
