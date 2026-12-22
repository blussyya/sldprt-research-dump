from pathlib import Path
import sys
S=Path(sys.argv[1])
v=(S/'EXP2231/read.cjs').read_text()
a=v.index('const kept=rows.filter')
b=v.index('const W=',a)
v=v[:a]+"""const kept=rows;
assert.equal(new Set(kept.map(x=>x.h)).size,kept.length);
"""+v[b:]
v=v.replace('assert.equal(parts.length,1);',
  "if(parts.length!==1){out.push({h,group,code:q.code,cfg,refused:'candidate stream count',count:parts.length});continue;}")
v=v.replace("assert(!s.error&&s.out[0]?.kind==='partition');",
  "if(s.error||s.out[0]?.kind!=='partition'){out.push({h,group,code:q.code,cfg,refused:'native primary envelope',firstKind:s.out[0]?.kind??null});continue;}")
v=v.replace('assert(!g.error&&g.terminated&&g.consumed===g.total);',
  "if(g.error||!g.terminated||g.consumed!==g.total){out.push({h,group,code:q.code,cfg,expandedDigest:sha(bytes),refused:'incomplete transmit',consumed:g.consumed,total:g.total});continue;}")
v=v.replace('const count={},relative={},faceCount=', 'const count={},relative={},witness=[],faceCount=')
w="add(C,state!=='positive'?'ownerResolution:'+state:v===res?'equal':v<res?'below':'above');"
x="""const cmp=state!=='positive'?'ownerResolution:'+state:v===res?'equal':v<res?'below':'above';
   add(C,cmp);
   if(cmp!=='above'){
     const local=suffix(n,k),global=suffix(other,'res_linear');
     assert(local&&(!global||global.end-global.start===8));
     const bits=q=>q?Buffer.from(bytes.subarray(q.start,q.end)).toString('hex'):null;
     witness.push({kind,id:n.index,owner:other.index,cmp,nativeWord:[local.start,local.end,bits(local)],
                   bodyWord:global?[global.start,global.end,bits(global)]:null,littleEndian:g.header.littleEndian});
   }"""
assert v.count(w)==1
v=v.replace(w,x).replace('positiveRelativeToOwnedBody:relative}','positiveRelativeToOwnedBody:relative,witness}')
print(v,end='')
