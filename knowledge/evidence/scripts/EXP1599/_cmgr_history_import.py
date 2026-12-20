import struct

def u(b,p):return struct.unpack_from("<I",b,p)[0]

def literal_or_short(b,p):
    if b[p:p+2]==b'\xff\xff':
        n=struct.unpack_from('<H',b,p+4)[0]
        return p+6+n
    assert b[p+1]&128
    return p+2

def history(b):
    assert b[6:24]==b'moVersionHistory_c'
    p=literal_or_short(b,0)
    n=u(b,p)
    assert 0<n<1000
    p+=4
    rows=[]
    for _ in range(n):
        t=u(b,p+6)
        p+=10
        if b[p]==255:
            assert b[p:p+3]==b'\xff\xfe\xff'
            p+=4+2*b[p+3]
        else:
            p+=1+b[p]
        v=u(b,p)
        p=literal_or_short(b,p+4)
        k=u(b,p)
        assert k<100
        words=[u(b,p+4+4*j) for j in range(k)]
        p+=4+4*k
        rows.append((v,t,words))
    return rows
