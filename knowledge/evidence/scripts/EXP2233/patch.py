from pathlib import Path
import sys
S=Path(sys.argv[1])
base=(S/'EXP1589/read.cjs').read_text().split('const records=[];',1)[0]
s=(S/'EXP1945/inspect.inc').read_text()
a='const expectedFiles=proof.size;'
s=s.replace(a,"for(const [h,q]of proof)if(q.code!==18000||q.group!=='original'||q.sel.selected===null||!q.primaryFaces)proof.delete(h);\nconst expectedFiles=proof.size;assert.equal(expectedFiles,16);")
a=' const hidden=new Set(p.hidden??[]),owners=new Set();let ambiguousBodies=0;'
extra=r"""
 const Z=require(R+'/src/container/modern'),zip=require('node:zlib');
 const ole=Z.isOLE2(raw)?O.read(raw):null,dir=ole?ole.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const cfg=q.sel.selected;
 const match=dir.filter(e=>{const v=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i.exec(e.name);return v&&Number(v[1]??0)===cfg;});
 assert.equal(match.length,1);
 const e=match[0],source=ole?Buffer.from(ole.stream(e)):zip.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize));
 assert.equal(source.length,e.size);if(!ole)assert.equal(Z.crc32(source),e.crc);
 const S0=P.sections(source,0,{inflate:zip.inflateSync,inflateRaw:zip.inflateRawSync});assert(!S0.error&&S0.out[0]?.kind==='partition');
 const bytes0=Buffer.from(S0.out[0].body),rawP=X.parse(bytes0,true);
 assert(!rawP.error&&rawP.terminated&&rawP.consumed===rawP.total);
 const rawN=new Map(rawP.nodes.map(n=>[n.index,n])),spans=new Map(rawP.spans.map(x=>[x.node+':'+x.label,x])),cache=new Map();
 function val0(n,k){
  const s=rawN.get(n.index),key=n.index+':'+k;
  assert(s?.type===n.type&&Object.is(s.values[k],n.values[k]));
  if(cache.has(key))return cache.get(key);
  const a=spans.get(n.index+':'+n.name+'.'+k);
  let result;
  if(!a){assert(!Object.hasOwn(s.values,k));result=['absent',null];}
  else{
   assert(a.kind==='f'&&a.end-a.start===8&&a.start>=s.start&&a.end<=s.end);
   const b=Buffer.from(bytes0.subarray(a.start,a.end));if(rawP.header.littleEndian)b.reverse();
   const v=b.readDoubleBE(0);
   if(b.toString('hex')==='c2bc928f996e0000'){assert.equal(s.values[k],null);result=['sentinel',null];}
   else {assert(Object.is(v,s.values[k]));result=[!Number.isFinite(v)?'nonfinite':v>0?'positive':v<0?'negative':'zero',v];}
  }
  cache.set(key,result);return result;
 }
 const precision={EDGE:{},FACE:{},VERTEX:{},BODY:{}},precisionStrict={EDGE:{},FACE:{},VERTEX:{},BODY:{}};
"""
assert s.count(a)==1
s=s.replace(a,extra+a)
a='     add(count,r.k);'
extra=r"""
     if(r.k!=='literal exact control'){
      const U=vec(A),num=dot(subtract(vec(P),vec(O)),U),d=dot(U,U);
      assert(num!==0n&&d>0n);
      for(const [n,k]of [[a,'tolerance'],[face,'tolerance'],[vertex,'tolerance'],[bd,'res_linear']]){
       const [state,v]=val0(n,k),word=state==='positive'?exact(v):null;
       const t=word===null?state:num*num===d*word*word?'equal':num*num<d*word*word?'below':'above';
       add(precision[n.name],t);
       if(r.effect)add(precisionStrict[n.name],t);
      }
     }
"""
assert s.count(a)==1
s=s.replace(a,extra+a).replace('count,distinct,planes:',"count,distinct,precision,precisionStrict,expandedDigest:hash(bytes0),planes:").replace('if(!zeroOnly)assert(expectedFiles===1214);','')
print(base+s,end='')
