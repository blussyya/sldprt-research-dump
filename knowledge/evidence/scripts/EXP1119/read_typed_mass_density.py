"""Compare the typed configuration density with an independently checked mass."""
from collections import Counter,defaultdict
import json,math
from pathlib import Path
import re,struct,sys

root,maps,S,report=map(Path,sys.argv[1:])
S=S.resolve()
sys.path[:0]=[str(S/'EXP183'),str(S/'EXP191')]
from arrays import inputs,u16
from manager import string


def tag(name):
    return struct.pack('<3H',65535,1,len(name))+name.encode('ascii')


M=tag('moMaterial_c')
D=tag('moDensityParameter_c')
N=tag('uoModelData_c')
W=defaultdict(list)
for r in json.load(report.open()):
    if 'centroidResidual'in r and r['centroidResidual']<=1e-9 and r['volumeRelative']<=1e-9 and r['areaRelative']<=1e-9:
        W[r['file']].append(r)
R=[]
for f in inputs(root,maps):
    d=f['sha']
    for r in W.pop(d,()):
        streams=[s for s in f['streams']if s['type']=='Config-N' and s['name'].rsplit('/',1)[-1]=='Config-'+str(r['config'])]
        out=dict(file=d,code=r['code'],config=r['config'],massAt=r['at']+40,massNormalization=r['massPerVolume'])
        if len(streams)!=1:
            R.append(out);continue
        s=streams[0];b=s['data'];P=[]
        for k in re.finditer(re.escape(M+D),b):
            a=k.end()
            if a+34>len(b) or u16(b,a)!=0 or struct.unpack_from('<i',b,a+10)[0]!=-1:
                continue
            end=b.find(N,a,a+256)
            if end<0:
                continue
            value=end-9
            rho=struct.unpack_from('<d',b,value)[0]
            if not math.isfinite(rho) or not 0<rho<1e6:
                continue
            candidates=[]
            for tail in (a+16,a+20,a+24):
                if value==tail:candidates.append(('fixed',tail))
            try:
                j,_=string(b,a+18)
                if value==j+2:candidates.append(('cstring',j))
            except(AssertionError,IndexError,UnicodeError,struct.error,ValueError):pass
            if not candidates:
                continue
            P.append(dict(stream=s['id'],at=value,materialAt=k.start(),followingObject=end,
                          density=rho,layout=candidates,shifted=[abs(struct.unpack_from('<d',b,value+i)[0]-r['massPerVolume'])<=rho*1e-9 for i in (-4,-2,2,4)],relative=abs(rho-r['massPerVolume'])/rho))
        R.append(dict(out,parameter=P))
assert not W
print(json.dumps(R,indent=1))
