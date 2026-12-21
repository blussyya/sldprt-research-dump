from pathlib import Path
import sys

o,n=map(Path,sys.argv[1:])
a=o.read_text()
body=a[a.index('function inspect(b,g,t,frame){'):a.index('let oleLib;')]
body=body.replace('all=g.nodes.filter(n=>n.type===38);','all=g.nodes.filter(n=>n.type===38&&n.values.surface?.some(k=>P.get(k)?.name==="SWEPT_SURF")&&P.get(n.values.chart)?.type===40&&P.get(n.values.intersection_data)?.name==="INTERSECTION_DATA");')
s=n.read_text()
b=s.index('function extract(xt,g){')
e=s.index('const rows=[],totals={};',b)
s=s[:b]+body+'''
function extract(bytes,g){
 const N=new Map(g.nodes.map(n=>[n.index,n]));
 const select=n=>n.type===38&&n.values.surface?.some(k=>N.get(k)?.name==='SWEPT_SURF')&&
     N.get(n.values.chart)?.name==='CHART'&&N.get(n.values.intersection_data)?.name==='INTERSECTION_DATA';
 const has=g.nodes.some(select);
 if(!has)return null;
 const native=inspect(bytes,{...g,nodes:g.nodes},null,null);
 return {...native,curves:native.curves.filter(c=>c.carriers.some(s=>s.type==='SWEPT_SURF'))};
}
'''+s[e:]
s=s.replace('bump(totals,\'companionNodes\',b.counts.allCompanions??0);','if(!b)continue;')
s=s.replace("bump(totals,'pairedCompactCharts',b.data.length);", "bump(totals,'pairedCompactSweepCharts',b.curves.length);")
s=s.replace("if(b.data.length) rows.push", "if(b.curves.length) rows.push")
s=s.replace("bytes:bytes.length,C:b.C,data:b.data", "bytes:bytes.length,...b")
s=s.replace("const bump=(t,k)=>t[k]=(t[k]??0)+1;","const bump=(t,k,n=1)=>t[k]=(t[k]??0)+n;")
print(s,end='')
