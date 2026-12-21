import sys, json, collections, base64, struct, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'EXP191'))
from manager import headers, manager, string
E=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)
def digest(b):
    return hashlib.sha256(b).hexdigest()
def fits(b,p,z):
    if p+8>z or b[p:p+4]!=b'\xff\xfe\xff\0':return False
    a,t=string(b,p)
    if a!=p+4 or t or b[a:a+4]!=b'\xff\xfe\xff\0':return False
    q,t=string(b,a)
    return q==a+4 and not t
def main():
    record=[]; count=collections.Counter(); codes=collections.Counter(); failed=[]
    for row in sys.stdin:
        group,h,c,i,original,clocks,raw,rawh=json.loads(row)
        b=base64.b64decode(raw);hd=base64.b64decode(rawh)
        source=sorted(manager(b)); H={row[4]:row for row in headers(hd,c)[0]}
        for j,(_,_,stamp) in enumerate(clocks):
            a=stamp+4
            right=next((q for q,x in enumerate(source) if x[0]>=a),None)
            z=source[right][0] if right is not None else len(b)
            if group=='original' and not any([i,c,a,z]==t for t in original):continue
            count[group,'scopes']+=1
            if right is None or right<1:
                count[group,'noFollowingNamedNode']+=1;continue
            count[group,'bounded']+=1
            x=source[right-1];r=H[x[3]]
            assert x[4]==r[6]
            assert struct.unpack_from('<I',b,stamp)[0]==r[5]
            p=a+144
            shifts=[s for s in (-4,-2,2,4) if fits(b,p+s,z)]
            if not fits(b,p,z):
                failed.append([group,h,i,c,a,z,shifts]);continue
            assert p+8<=z
            record.append([group,h,i,c,a,z,p,x[3],digest(b),shifts])
            count[group,'doubleEmpty']+=1; count[group,'positiveShift']+=len(shifts);codes[group,c]+=1
    for kind in ('original','net'):
        count[kind,'positiveFiles']=len({r[1] for r in record if r[0]==kind})
    out={'counts':[[*k,n] for k,n in sorted(count.items())],
         'codes':[[*k,n] for k,n in sorted(codes.items())],
         'failures':sorted(failed),'rows':sorted(record)}
    print(json.dumps(out,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
