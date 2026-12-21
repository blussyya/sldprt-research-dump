from pathlib import Path
import sys
j,p,b,t=map(Path,sys.argv[1:])
s=j.read_text()
k="   return {loop:loop.index"
assert s.count(k)==1
s=s.replace(k,"""   const z=span(e,'tolerance');
   const f0=g.edits.find(x=>x.type===16)?.fields.find(x=>x.name==='tolerance');
   assert(e.type===16&&xt.readInt16BE(e.start)===16&&f0?.kind==='f'&&f0.count===1&&f0.transmit!==false&&z.end-z.start===8);
   assert(z.start>=e.start&&z.end<=e.end&&z.value===xt.readDoubleBE(z.start)&&z.value===e.values.tolerance&&z.value>0);
"""+k.replace('{loop','{edgeTolerance:rawReal(e,\'tolerance\',\'f\'),loop'))
(t/'inspect.inc').write_text(s)
s=p.read_text()
k="prior={r['h']:r"
assert s.count(k)==1
s=s.replace(k,b.read_text()+'\n'+k)
s=s.replace('rows=[]\nfor r in json.load(sys.stdin):','rows=[]; bounds=[]\nfor r in json.load(sys.stdin):')
s=s.replace("        pair=[];cylinder=None","        pair=[];cylinder=None;rawPair=[]")
s=s.replace("            uv,dom,p=class_uv(x)","            rawPair.append((t[0],t[2],x))\n            uv,dom,p=class_uv(x)")
s=s.replace("        rows.append([h,r['code'],r['expandedDigest'],e,b,pair])","""        rows.append([h,r['code'],r['expandedDigest'],e,b,pair])
        if h.startswith('0314b484') and e==11:
            bounds.append(assess(h,r['expandedDigest'],e,rawPair,pair))
""")
s+="\nassert len(bounds)==1\nprint(json.dumps(bounds[0],separators=(',',':')))\n"
(t/'check.py').write_text(s)
