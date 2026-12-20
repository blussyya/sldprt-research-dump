import hashlib,json,struct
from explore import inputs
out=[]
for h,i,c,a,z,k,b,left,right in inputs():
 if h.startswith('118a3cb0') and z-a==207 and left[2]==161:
  out.append([h,i,c,a,hashlib.sha256(b).hexdigest(),struct.unpack_from('<d',b,a+107)[0], [struct.unpack_from('<d',b,a+107+d)[0] for d in (-4,-2,2,4)]])
assert len(out)==25
print(json.dumps(sorted(out),separators=(',',':')))
