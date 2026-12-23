import base64,hashlib,json,math,struct,sys
from collections import Counter
from pathlib import Path
flag=bytes.fromhex('ffff01001000')+b'moDimTolerance_c'
one=bytes.fromhex('000000000000f03f')
empty=bytes.fromhex('fffeff00')
def name_node(b,p):
    if p<0 or p+22>len(b) or not 0x8000<=struct.unpack_from('<H',b,p)[0]<0xffff:
        return False
    if b[p+2:p+5]!=empty[:3]:
        return False
    n=b[p+5]
    e=p+6+2*n
    if not 2<=n<=64 or e+12>len(b):
        return False
    s=b[p+6:e].decode('utf-16le',errors='replace')
    return s.startswith('D') and s[1:].isascii() and s[1:].isdigit() and b[e:e+7]==bytes(7) and b[e+7] in (0x40,0x50) and b[e+8:e+12]==b'\xff'*4
def guards(b,t):
    tb=t+len(flag)
    if t<9 or tb+107>len(b):
        return False
    val=struct.unpack_from('<d',b,t-9)[0]
    return math.isfinite(val) and b[tb+33:tb+41]==one and b[tb+71:tb+79]==one and b[tb+49:tb+57]==empty*2 and b[tb+93:tb+105]==empty*3
def audit(scope,net):
    wanted={}
    if not net:
        for h,i,c,a,z,_,_,l,_ in scope['rows']:
            wanted.setdefault((h,i),[]).append((c,a,z,l))
    count=Counter()
    rows=[]
    codes=Counter()
    for line in sys.stdin:
        h,c,streams=json.loads(line)
        for i,n,enc in streams:
            if not n.endswith('-ResolvedFeatures'):
                continue
            if not net and (h,i) not in wanted:
                continue
            b=base64.b64decode(enc)
            count['streams']+=1
            if c<10000:
                continue
            windows=[(c,0,len(b),len(b))] if net else wanted[h,i]
            for code,a,z,l in windows:
                assert code==c and len(b)==l
                t=a-1
                while True:
                    t=b.find(flag,t+1,z)
                    if t<0:break
                    count['literal']+=1
                    tb=t+len(flag)
                    if not guards(b,t):continue
                    count['body']+=1
                    q=tb+207
                    if not name_node(b,q) or (not net and q!=z):continue
                    count['bounded']+=1
                    assert tb+107<q
                    shifts=sum(name_node(b,q+k) for k in (-4,-2,2,4))
                    count['shifted']+=shifts
                    mode=struct.unpack_from('<I',b,tb)[0]
                    values=struct.unpack_from('<dd',b,tb+8)
                    count['nonzeroFirstOrSecond']+=bool(values[0] or values[1])
                    count['modeNonzero']+=bool(mode)
                    rows.append([h,i,c,t,tb,tb+107,q,hashlib.sha256(b[t:tb+107]).hexdigest(),bool(mode),bool(values[0] or values[1])])
                    codes[c]+=1
    print(json.dumps(dict(counts=dict(count),codes=dict(codes),rows=sorted(rows)),sort_keys=True,separators=(',',':')))
if __name__=='__main__':
    net=sys.argv[1]=='net'
    scope={} if net else json.loads(Path(sys.argv[2]).read_text())
    audit(scope,net)
