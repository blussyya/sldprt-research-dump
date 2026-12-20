"""Apply validated nonoverlapping atlas edits using binary-search boundaries."""
from bisect import bisect_right
from pathlib import Path
import sys

root=Path(sys.argv[1]).absolute()
sys.path.insert(0,str(root))
import coverage


def incremental(rows, delta, size):
    assert not rows and size==0 or (rows[0][0]==0 and rows[-1][1]==size)
    seq=sorted(delta)
    if not seq:
        return rows
    nxt=0
    updated=[]
    active=0
    part_start=None
    for p,q,label,_,prior in seq:
        assert nxt<=p<q<=size
        i=bisect_right(rows,p,lo=active,key=lambda r:r[0])-1
        assert i>=active
        if i>active:
            if part_start is not None:
                a,z,old,*rest=rows[active]
                assert a<part_start<=z
                if part_start<z:
                    updated.append([part_start,z,old,*rest])
                active+=1
                part_start=None
            updated.extend(rows[active:i])
            active=i
        a,z,old,*rest=rows[active]
        if part_start is not None:
            assert a<part_start<=z
            a=part_start
        assert a<=p<q<=z and prior==old
        if p>a:
            updated.append([a,p,old,*rest])
        updated.append([p,q,label])
        part_start=q
        nxt=q
    if part_start is not None:
        a,z,old,*rest=rows[active]
        assert a<part_start<=z
        if part_start<z:
            updated.append([part_start,z,old,*rest])
        active+=1
    updated.extend(rows[active:])
    return updated


def main():
    if len(sys.argv)>2 and sys.argv[2]=='test':
        import random
        rng=random.Random(715)
        for _ in range(1000):
            values=[];edits=[];last=0
            for q in range(rng.randrange(1,50)):
                n=last+rng.randrange(1,20)
                old=rng.choice(('outside','boundedUnknown','other'))
                values.append([last,n,old,*([55] if rng.randrange(2) else [])])
                b=last
                while b<n and rng.randrange(3):
                    j=rng.randrange(b,n);k=rng.randrange(j+1,n+1)
                    edits.append([j,k,'checked',1641,old]);b=k
                last=n
            rng.shuffle(edits)
            assert incremental(values,edits,last)==coverage.merge(values,edits,last)
        print('1,000 deterministic merge controls agree',file=sys.stderr)
    coverage.merge=incremental
    coverage.main()


if __name__=='__main__':
    main()
