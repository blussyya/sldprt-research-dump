def history_pairs(b):
    p=0
    def take(n):
        nonlocal p
        if p+n>len(b):raise ValueError('truncated History')
        a=p;p+=n
        return b[a:p]
    def intn(n):return int.from_bytes(take(n),'little')
    def klass():
        t=intn(2)
        if t==65535:
            take(2);take(intn(2))
        elif not t&32768:raise ValueError('invalid History class')
    klass()
    count=intn(4)
    if count>1000:raise ValueError('invalid History count')
    paired=set(); rows=[]
    for j in range(count):
        take(6); second=intn(4)
        n=intn(1)
        if n==255:
            if intn(2)!=65534:raise ValueError('invalid History CString')
            n=2*intn(1)
        take(n); code=intn(4); klass(); k=intn(4)
        if k>100:raise ValueError('invalid History build-date count')
        paired.update((code,intn(4)&0xffffff) for _ in range(k))
        rows.append([code,second or None])
    return paired,rows,len(b)-p
