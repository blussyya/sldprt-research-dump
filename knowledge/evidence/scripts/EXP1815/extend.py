"""Keep the prior proof intact and collect two exact planar trim pairs."""
from pathlib import Path
import sys

source=Path(sys.argv[2]).read_text()
if sys.argv[1]=='inspect':
    at='...planarTrim(t,sp,host,F,Q),peerPlane:'
    patch="""...planarTrim(t,sp,host,F,Q),precision:(()=>{
         if(e.index!==1249||![1509,1521].includes(t.index))return null;
         const body=N.get(b), v0=to(q,'vertex'), v1=to(f,'vertex');
         assert(body?.type===12&&v0?.type===18&&v1?.type===18);
         return [[body,'res_linear'],[face,'tolerance'],[e,'tolerance'],
           [sp,'tolerance_to_original'],[v0,'tolerance'],[v1,'tolerance']].map(([n,k])=>{
           const s=span(n,k);
           if(!s){assert(!Object.hasOwn(n.values,k));return [n.name,n.index,k,null,null];}
           assert(s.kind==='f'&&s.end-s.start===8&&s.start>=n.start&&s.end<=n.end);
           const bits=xt.subarray(s.start,s.end).toString('hex');
           assert(Object.is(bits==='c2bc928f996e0000'?null:xt.readDoubleBE(s.start),s.value));
           return [n.name,n.index,k,s.start,bits];
         });
       })(),peerPlane:"""
    assert source.count(at)==1
    print(source.replace(at,patch),end='')
else:
    assert sys.argv[1]=='check'
    assert source.count('def phase(shape):')==1 and source.count('return None,result')==1
    source=source.replace('def phase(shape):','captures={}\ndef phase(shape):')
    source=source.replace('return None,result','return None,result|(dict(transient=(vals,xyz,shape.get("precision"))) if shape.get("precision") else {})')
    at="if why:counts[why]+=1;out.append(summary|{'refused':why})"
    assert source.count(at)==1
    source=source.replace(at,"if got and 'transient' in got:captures[summary['file'],summary['fin']]=got.pop('transient')\n            "+at)
    print(source)
    print(Path(sys.argv[3]).read_text())
