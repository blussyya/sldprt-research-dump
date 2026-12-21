import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
s=s.replace(' const all=g.nodes.filter', ' const codes=[];\n const all=g.nodes.filter',1)
a='   rows.push({surface:'
assert s.count(a)==1
s=s.replace(a,'''   for(const [i,ax] of ['u','v'].entries()){
     const a=axes[i],f=span(n,ax+'_knot_type'),d0=dec.fields.find(f=>f.name===ax+'_knot_type');
     assert(d0?.kind==='u'&&d0.count===1&&f.kind==='u'&&f.end===f.start+1&&xt[f.start]===n.values[ax+'_knot_type']);
     const k=a.K.v.map((_,j)=>{const b=xt.readBigUInt64BE(a.K.extent[0]+8*j),e=(b>>52n)&2047n;return ((b>>63n)?-1n:1n)*((b&((1n<<52n)-1n))+(e?1n<<52n:0n))<<(e?e-1n:0n);});
     const step=k.slice(1).map((x,j)=>x-k[j]),m=a.M.v.slice(0,a.nk);
     codes.push({surface:b.index,nurbs:n.index,axis:ax,offset:f.start,code:xt[f.start],periodic:a.periodic,closed:scalar(n,ax+'_closed','l'),clamped:m[0]===a.p+1&&m.at(-1)===a.p+1,interior:m.length-2,simple:m.slice(1,-1).every(v=>v===1),degreeMultiplicity:m.slice(1,-1).every(v=>v===a.p),uniform:step.every(v=>v===step[0])});
   }
'''+a)
print(s.replace('return {counts,associations:', 'return {codes,counts,associations:'))
