"""Run one root proof per bit-identical signature and audit each occupant."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import time

from prove import solve_record, iv


def job(item):
    r, digits, depth, flip, reverse = item
    iv.dps = digits
    if flip:
        x = bytearray.fromhex(r['stored']['d'])
        x[7] ^= 128
        r['stored']['d'] = x.hex()
    if reverse:r['stored']['orient']['edge'] *= -1
    try:
        return solve_record(r, depth)
    except ValueError as e:
        return {'status':str(e)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('private_input',type=Path)
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--digits',type=int,default=45)
    p.add_argument('--max-depth',type=int,default=5)
    p.add_argument('--only',type=int,action='append')
    p.add_argument('--flip-offset',action='store_true')
    p.add_argument('--flip-edge-sense',action='store_true')
    args=p.parse_args()
    rows=[r for r in map(json.loads,args.private_input.open()) if not args.only or r['edge'] in args.only]
    groups=defaultdict(list)
    for r in rows:
        groups[r.get('nativeDigest',(r['h'],r['edge']))].append(r)
    items=[]
    for k,R in groups.items():
        anchor=R[0]
        for r in R:
            for x in ('stored','seeds','free','witness'):
                assert r.get(x)==anchor.get(x), (k,x)
        items.append((anchor,args.digits,args.max_depth,args.flip_offset,args.flip_edge_sense))
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for (_,R),V in zip(groups.items(),pool.map(job,items)):
            for r in R:
                row={k:r.get(k) for k in ('h','code','group','config','edge','curve','nativeDigest','prior')}
                row['sameRawProofOccupants']=len(R)
                row['storedTolerances']={k:(r.get('stored') or {}).get(k) for k in ('edgeTolerance','vertexTolerances','bodyResolution')}
                row.update(V)
                if args.flip_offset:row['negativeControl']='reversed stored offset'
                if args.flip_edge_sense:row['negativeControl']='reversed EDGE sense'
                print(json.dumps(row,separators=(',',':')),flush=True)
    import sys
    print(f'{len(rows)} occupants, {len(groups)} exact classes; {time.monotonic()-start:.2f} s with {args.jobs} processes',file=sys.stderr)


if __name__=='__main__':
    main()
