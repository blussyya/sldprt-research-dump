from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text();a=' return {owner:body.index'
assert s.count(a)==1
s=s.replace(a,""" const rawRoot=spans.get(body.index+':BODY.attribute_chains');
 const ord=g.nodes.indexOf(body),idx=g.spans.filter(x=>x.label==='node_index')[ord];
 const q=pointer(xt,rawRoot.start),bidx=pointer(xt,idx.start);
 assert(rawRoot.kind==='p'&&rawRoot.start>=body.start&&rawRoot.end<=body.end&&q?.[0]===list.index&&q[1]===rawRoot.end-rawRoot.start);
 assert(xt.readInt16BE(body.start)===12&&bidx?.[0]===body.index&&bidx[1]===idx.end-idx.start);
"""+a).replace('owner:body.index,list:list.index','owner:body.index,rawRoot:[rawRoot.start,rawRoot.end,q[0]],list:list.index')
print(s,end='')
