"""Check the zeroed reference block between a stamped name and a topology component."""
import json
import lzma
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP203'))
from feature_nodes import candidates,features_tag,inputs,xml

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
P=struct.Struct('<I')
ST=struct.Struct('<4H2I')
PA=struct.Struct('<i')
SHORT=struct.Struct('<3H')
CONFIG=re.compile(r'(?:Contents/)?Config-(\d+)-ResolvedFeatures$',re.I)
SHIFTS=(-4,-2,2,4)


def counted(b,q,code):
    return b[q:q+16]==struct.pack('<iiII',-12345,-12345,0,code)


def main(root,maps,census):
    anchored=census is not None
    T=defaultdict(list)
    if anchored:
        for h,c,i,k,a,z,l,r,_ in json.loads(lzma.decompress(census.read_bytes()) if census.suffix=='.xz' else census.read_text())['rows']:
            if h.startswith('118a3cb0')and z-a==126 and l=='copiedNamingLink.savedSecond'and r=='topologyComponent.innerTag':
                T[h,i].append(a)
    stats=Counter(); jobs=[]; partial=[]; K=defaultdict(Counter)
    for f in inputs(root,maps):
        h,code=f['sha'],f['version']
        if anchored and not any(x[0]==h for x in T):
            continue
        marker=struct.pack('<iiII',-12345,-12345,0,code)
        pattern=re.compile(re.escape(marker))
        kw=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if kw is None:continue
        try:
            names={(int(e.get('id')),e.get('Name')):e.tag.rsplit('}',1)[-1]
                   for e in xml(kw)if e.get('id')and e.get('Name')}
        except BAD:
            continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            G=T.pop((h,i),None)if anchored else [m.start()-94 for m in pattern.finditer(b)]
            if not G:continue
            try:
                F=[r for r in candidates(b,features_tag(b))if r[2:]in names]
            except BAD:
                stats['unassignedFeatureTag']+=len(G)
                continue
            by_id=defaultdict(list)
            for q in F:
                by_id[q[2]].append(q)
            B={k:v[0]for k,v in by_id.items()if len(v)==1}
            config=CONFIG.fullmatch(s['name'])
            if not config:
                stats['unassignedNumericConfiguration']+=len(G)
                continue
            config_id=int(config[1])
            points=[r[0]for r in F]
            for a in G:
                stats['markerCandidates']+=1
                if not 16<=a<=len(b)-128 or not counted(b,a+94,code):
                    continue
                slot=P.unpack_from(b,a)[0]
                if not 1<=slot<=8 or b[a+4:a+78]!=bytes(74):
                    continue
                stats['countedZeroPrefix']+=1
                tag,ctx,fr,doc,parent,stamp=ST.unpack_from(b,a-16)
                if not(0x8000<=tag<0xffff and 0x8000<=fr<0xffff and 0<doc<0x7fff and parent in B):
                    continue
                stats['stampedOwnerPrefix']+=1
                k=P.unpack_from(b,a+78)[0]
                if k not in B:
                    continue
                stats['targetIndexed']+=1
                y=bisect_right(points,a)-1
                if y<0:
                    continue
                value=P.unpack_from(b,a+86)[0]
                stats['configurationWordMatches']+=value==config_id
                if value!=config_id or b[a+90:a+94]!=bytes(4):
                    continue
                shifts=[j for j in SHIFTS if P.unpack_from(b,a+78+j)[0]in B]
                if shifts:
                    stats['shiftedID']+=1
                    continue
                shifted_config=[j for j in SHIFTS if P.unpack_from(b,a+86+j)[0]==config_id]
                target=B[k]
                row=[h[:8],i,code,a,slot,parent,F[y][2],k,names[target[2:]],target[0]-a,config_id,shifted_config]
                stats['qualifiedFeatureAndConfiguration']+=1
                stats['shiftedConfigurationAlsoMatches']+=bool(shifted_config)
                stats['shiftedNonzeroConfigurationAlsoMatches']+=bool(shifted_config)and config_id!=0
                check_zero=b[a+110:a+122]==bytes(12)
                check_tags=all(0x8000<=q<0xffff for q in SHORT.unpack_from(b,a+122))
                if not check_zero or not check_tags:
                    partial.append([*row,check_zero,check_tags])
                    continue
                stats['closedBlock']+=1
                stats['futureTarget']+=target[0]>a
                stats['sameOwnerAndTarget']+=k==parent
                K[h[:8],i][k]+=1
                jobs.append(row)
    assert not T
    stats['withScope']+=len(K)
    stats['sharedTargetsForEveryBlockOfStream']+=sum(len(v)==1 for v in K.values())
    print(json.dumps(dict(counts=stats,rows=sorted(jobs),prefixOnly=sorted(partial)),indent=1,sort_keys=True))


if __name__=='__main__':
    p,q,*r=map(Path,sys.argv[1:])
    main(p,q,r[0]if r else None)
