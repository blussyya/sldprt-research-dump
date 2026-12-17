"""EXP-357. Look up physical, stream, or expanded ranges for one checked part."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,339)]
from extend import checked,merge,read
from version_coverage import DELTAS

ATLAS_DELTAS=tuple(sorted((*DELTAS,341,345,348,351,354,356)))


def locate(args):
    files=read(186,'atlas')
    if args.file is not None:
        digest=hashlib.sha256(args.file.read_bytes()).hexdigest()
    else:
        digest=args.sha.lower()
        if re.fullmatch(r'[0-9a-f]{8,64}',digest) is None:
            raise ValueError('give 8 to 64 hexadecimal SHA-256 digits')
    choices=[d for d in files if d.startswith(digest)]
    if len(choices)!=1:
        raise ValueError('SHA-256 does not select exactly one atlas file')
    sha=choices[0]
    code,container,size,physical,streams=files[sha]
    if args.stream is None:
        if args.section is not None:
            raise ValueError('choose a stream before its expanded section')
        return dict(sha=sha,saveCode=code,container=container,scale='physical',length=size),physical,[]
    i=args.stream
    if not 0<=i<len(streams):
        raise ValueError(f'stream must be 0 through {len(streams)-1}')
    kind,size,parts=streams[i]
    j=args.section
    if j is None:
        scale='extracted'
        rows,=[r for d,k,r in read(186,'ledger') if d==sha[:8] and k==i]
    else:
        scale='expanded'
        if not 0<=j<len(parts):
            raise ValueError(f'stream {i} has {len(parts)} expanded sections')
        _,_,_,_,size,_,rows=parts[j]
    used=[]
    for n in ATLAS_DELTAS:
        patch=[r for d,k,t,r in checked(n,'delta') if d==sha[:8] and k==i and t==j]
        if patch:
            assert len(patch)==1
            rows=merge(rows,patch[0],size)
            used.append(n)
    info=dict(sha=sha,saveCode=code,container=container,stream=i,streamFamily=kind,
              scale=scale,length=size,appliedDeltas=used)
    if j is not None:
        info['section']=j
    return info,rows,used


def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    src=p.add_mutually_exclusive_group(required=True)
    src.add_argument('--sha')
    src.add_argument('--file',type=Path)
    p.add_argument('--stream',type=int)
    p.add_argument('--section',type=int)
    view=p.add_mutually_exclusive_group()
    view.add_argument('--offset',type=lambda x:int(x,0))
    view.add_argument('--gaps',type=int)
    a=p.parse_args(argv)
    try:
        info,rows,_=locate(a)
    except ValueError as e:
        p.error(str(e))
    if a.offset is not None:
        if not 0<=a.offset<info['length']:
            p.error(f"offset must be less than {info['length']} and non-negative")
        rows=[row for row in rows if row[0]<=a.offset<row[1]]
        assert len(rows)==1
    if a.gaps is not None:
        if a.gaps<0:
            p.error('gap limit must be non-negative')
        rows=sorted((r for r in rows if r[2]=='outside'),
                    key=lambda r:(r[0]-r[1],r[0]))[:a.gaps]
    info['ranges']=[dict(start=x,stop=y,label=k) for x,y,k,*_ in rows]
    print(json.dumps(info,indent=2,sort_keys=True))


if __name__=='__main__':
    main(sys.argv[1:])
