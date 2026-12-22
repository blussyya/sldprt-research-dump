from pathlib import Path
import sys
s,d,p,t=map(Path,sys.argv[1:])
src=(d/'check.py').read_text()
importer=s/'EXP1844/check.py'; text=importer.read_text()
defs=text[text.index('def add(A,B):'):text.index('def norm_bands(')] + text[text.index('def atan_bracket'):text.index('def cut(')]
a='out=[]'
b="        P['turnNotInferredFromCoincidentEnds']=True"
assert src.count(a)==src.count(b)==1
src=src.replace(a,'from math import factorial\n'+defs+'\n'+p.read_text()+'\nout=[]; new=[]')
src=src.replace(b,b+"""
        new.append([r['h'],r['frame'],r['edge'],r['trim'],r['basis'],finite_circle(r,T,V,t,pl,cy)])
""")
(t/'check.py').write_text(src+"\nassert sorted(x[2] for x in new)==[14,81,7473]\nprint(json.dumps(new,sort_keys=True,separators=(',',':')))\n")
raw=t/'raw.inc'
x=raw.read_text()
key=" if(c.name==='CIRCLE')out.circle="
assert x.count(key)==1
x=x.replace(key,""" if(c.name==='CIRCLE'){
   const sense=n=>{
      const a=spanOf(n,'sense','c',[1]);assert(a);
      const v=String.fromCharCode(a.bytes[a.s.start]);
      assert(v===a.s.value&&v===n.values.sense&&['+','-'].includes(v));
      return v;
   };
   out.rawSenseChecked=sense(t)===out.trimSense&&sense(c)===out.basisSense;
 }
"""+key)
raw.write_text(x)
