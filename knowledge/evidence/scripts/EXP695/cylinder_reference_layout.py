"""Read the cylinder wrapper over an ordinary face component."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,268,302,567)]
from arrays import inputs
from feature_nodes import xml
from component_face_spans import WRAPPER,width
from topology_naming_rows import naming
from standalone_topology_prefixes import prefix

TYPE=b'moCylinderRef_w'
TAG=struct.pack('<3H',65535,1,len(TYPE))+TYPE


def short(b,p):
    return 0x8000<=struct.unpack_from('<H',b,p)[0]<0xffff


def main(root,maps,out):
    counts=Counter()
    widths=Counter()
    rows=[]
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if not kw:
            continue
        ids={int(v.get('id')) for v in xml(kw) if v.get('id')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            for m in re.finditer(re.escape(TAG),b):
                a,x=m.span()
                counts['literalReferences']+=1
                declared=b.startswith(WRAPPER,x)
                tag=x+(len(WRAPPER) if declared else 2)
                begin=tag+2
                end=begin+width(c)
                h=end+3
                if (h+54>len(b) or (not declared and not short(b,x))
                        or not short(b,tag) or b[begin:begin+2]!=bytes.fromhex('0200')
                        or b[end]!=0 or not short(b,end+1) or not prefix(b,h)):
                    counts['unreadPrefix']+=1
                    continue
                counts['guardedPrefix']+=1
                counts['nestedLiteralFaceClass']+=declared
                key=naming(b,h+38)
                counts['firstNameRow']+=key is not None
                counts['knownFeatureId']+=key is not None and key[-2] in ids
                counts['shiftedPrefix']+=sum(bool(prefix(b,h+j)) for j in (-2,2))
                widths[c,h-x,int(declared)]+=1
                rows.append([d[:8],i,c,a,x,tag,begin,end,h,int(declared),key,
                             struct.unpack_from('<I',b,h+16)[0]])
    out.write_text(json.dumps(dict(counts=counts,widths=[[*k,n] for k,n in sorted(widths.items())],
                                   rows=sorted(rows)),sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
