"""EXP-250. Test folder tail widths against the next class declaration."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/'EXP204'),str(BASE/'EXP203')]
from child_lists import candidates2, features_tag, inputs, string

DECL=re.compile(rb'\xff\xff\x01\x00([\x06-\x3f])\x00([A-Za-z][A-Za-z_0-9]{5,63})')
SIMPLE={'moCommentsFolder_c','moSensorFolder_c','moDocsFolder_c','moEqnFolder_c'}
FOLDER={'moFavoriteFolder_c','moHistoryFolder_c','moSelectionSetFolder_c',
        'moSurfaceBodyFolder_c','moSolidBodyFolder_c','moMaterialFolder_c','moRefPlane_c',
        'moOriginProfileFeature_c','moInkMarkupFolder_c'}|SIMPLE


def u16(b,a):
    return struct.unpack_from('<H',b,a)[0]


def u32(b,a):
    return struct.unpack_from('<I',b,a)[0]


def declarations(b,node):
    key=struct.pack('<H',node)+b'\xff\xfe\xff'
    for hit in DECL.finditer(b):
        a=hit.start()
        z=hit.start(2)+hit[1][0]
        name=b[hit.start(2):z]
        if re.fullmatch(rb'[A-Za-z][A-Za-z_0-9]+',name):
            yield a,z,name.decode('ascii'),b.startswith(key,z)


def common(code):
    return 4 if code<10000 else 8 if code==10000 else 12


def shell(code):
    return 10 if code<10000 else 12 if code==10000 else 16


def tail(b,cls,p,code):
    # Measure offsets only from the terminal u16 of the name node.
    x=p+common(code)
    mid=x
    n=None
    if cls in SIMPLE or cls=='moInkMarkupFolder_c':
        z=x+(4 if code>=11000 else 0)
    elif cls=='moFavoriteFolder_c':
        z=x+(2 if code<8000 else 8 if code<=10000 else 12)
    elif cls=='moHistoryFolder_c':
        mid=x+(4 if code>=11000 else 0)
        n=u16(b,mid)
        z=mid+2
    elif cls=='moSelectionSetFolder_c':
        mid=x+(4 if code>=11000 else 0)
        n=u16(b,mid)
        z=mid+2+(4 if n==0 else 0)
    elif cls=='moSurfaceBodyFolder_c':
        z=x+shell(code)
    elif cls=='moSolidBodyFolder_c':
        z=x+shell(code) # The next two bytes can be a body archive reference.
    elif cls=='moMaterialFolder_c':
        mid=x+(4 if code>=11000 else 0)
        z,_=string(b,mid)
        z+=4 if code>=6000 else 0
    elif cls=='moRefPlane_c':
        width=140 if code<6000 else 142 if code==6000 else 146 if code<13000 else 150
        z=x+width
    elif cls=='moOriginProfileFeature_c':
        z=x+10
    else:
        raise ValueError(cls)
    return x,mid,z,n


def main(root,maps,out):
    rows=[]
    tests=Counter()
    outcome=defaultdict(Counter)
    version=defaultdict(Counter)
    lengths=defaultdict(Counter)
    files=set()
    examples=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            cand=list(declarations(b,features_tag(b)))
            for (a,p,cls,known),(z,q,nxt,next_node) in zip(cand,cand[1:]):
                if cls not in FOLDER or not known:
                    continue
                tests['candidates']+=1
                try:
                    x,_=string(b,p+2)
                    need=x+12
                    if need>=z:
                        raise ValueError
                    variants=list(candidates2(b,need,z,code))
                except (AssertionError, IndexError, UnicodeError, ValueError, struct.error):
                    variants=[]
                if len(variants)!=1:
                    tests['noUniqueNodeEnd']+=1
                    continue
                label,v0,v1,v2,term,refs,_,_=variants[0]
                c=outcome[cls]
                c['unique']+=1
                version[code]['unique']+=1
                try:
                    x,mid,end,n=tail(b,cls,term,code)
                except (AssertionError, IndexError, UnicodeError, ValueError, struct.error):
                    c['invalidCandidate']+=1
                    version[code]['invalidCandidate']+=1
                    continue
                valid=True
                if cls=='moHistoryFolder_c':
                    valid=(n>0 and nxt=='moHistoryFeatItemData_c') or (n==0 and nxt=='moSelectionSetFolder_c')
                elif cls=='moSelectionSetFolder_c':
                    valid=(n>0 and nxt=='moSelectionSetData_c') or (n==0 and nxt=='moSensorFolder_c')
                elif cls=='moRefPlane_c':
                    valid=nxt=='moDefaultRefPlnData_c'
                elif cls=='moOriginProfileFeature_c':
                    valid=nxt=='sgSketch'
                if valid and cls=='moSolidBodyFolder_c' and end+2==z and u16(b,end)<0x7fff:
                    end+=2
                    c['includesBodyTag']+=1
                if valid and cls=='moInkMarkupFolder_c' and end+2==z and u16(b,end)<0x7fff and nxt=='moSolidBodyFolder_c':
                    end+=2
                    c['includesExtraTag']+=1
                if not valid or end!=z:
                    c['unclosed']+=1
                    version[code]['unclosed']+=1
                    if len(examples)<240:
                        examples.append([sha[:8],i,code,cls,nxt,term,end,z])
                    continue
                if x>term:
                    c['sharedTailWords']+=(x-term)//4
                    c['firstTailWordNonzero']+=bool(u32(b,term))
                if code>=11000:
                    c['secondTailWordOne']+=u32(b,term+4)==1
                    c['thirdTailWordZeroOrOne']+=u32(b,term+8) in (0,1)
                files.add(sha)
                c['closed']+=1
                c['sharedWidthTwelveWouldMiss']+=x-term!=12
                version[code]['closed']+=1
                lengths[cls][z-x]+=1
                if n is not None:
                    c['withItems']+=n>0
                rows.append([sha,i,code,cls,nxt,a,p,term,x,mid,end,n])
    data=json.dumps(rows,separators=(',',':')).encode()
    out.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(files=len(files),tests=tests,outcome=outcome,byCode=version,lengths=lengths,
                          unclosedExamples=examples,rangesSHA256=hashlib.sha256(data).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
