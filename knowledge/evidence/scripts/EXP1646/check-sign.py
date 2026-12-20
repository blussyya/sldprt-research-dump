import collections
import json
import runpy
import sys

raw=json.load(sys.stdin)
sys.stdin=__import__('io').StringIO('[]')
from contextlib import redirect_stdout
with redirect_stdout(__import__('io').StringIO()):
    module=runpy.run_path(sys.argv[1])
ring=module['ring_support']
vec=module['vec']
word=module['word']
out=[]
for f in raw:
    for r in f['rows']:
        assert r['status']=='read circle'
        c,a,x=map(vec,r['circle'][:3])
        radius=word(r['circle'][3])
        s=next(x for x in r['surfaces'] if x[0]=='CONE')
        cyl=next(x for x in r['surfaces'] if x[0]=='CYLINDER')
        sense=r['faceSenses'][r['surfaces'].index(s)]
        assert sense in '+-' and s[-1] in '+-'
        sign_flipped=bytes.fromhex(s[4][0])
        other=(bytes([sign_flipped[0]^128])+sign_flipped[1:]).hex()
        alt=s[:4]+[[other,s[4][1]]]
        original=ring(s[:5],c,a,radius)
        flipped=ring(alt,c,a,radius)
        assert original['status']==flipped['status']=='coaxial'
        assert ring(cyl[:5],c,a,radius)['radiusDifferenceSign']==0
        z=module['dot'](module['sub'](c,vec(s[1])),vec(s[2]))
        out.append({'h':f['h'],'edge':r['edge'],'code':f['code'],'group':f['group'],
                    'faceSense':sense,'coneSense':s[-1],
                    'signedAxisLevel':(z>0)-(z<0),
                    'savedSineSign':(word(s[4][0])>0)-(word(s[4][0])<0),
                    'positiveSavedAxis':original,'negativeSavedAxis':flipped})
assert len(out)==15
print(json.dumps(out,sort_keys=True,separators=(',',':')))
