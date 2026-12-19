"""Compare secondary edge-name records with the first counted list."""
from collections import Counter
import json
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203,1142)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from read_first_named_chamfer_group import MARK


def read(b,S,z,prior):
    rows=[]
    for p,stop in zip(S,S[1:]+[z]):
        R=[]
        for a in range(p+40,min(p+124,stop)):
            t,ctx,fr,doc,owner,stamp,key=struct.unpack_from('<4H3I',b,a)
            if ctx or not 0x8000<=t<0xffff or not 0x8000<=fr<0xffff or not 0<doc<20000:
                continue
            if owner not in prior or not stamp or key>=200000:
                continue
            R.append([a,owner,stamp,key])
        rows.append(dict(at=p,tag=struct.unpack_from('<H',b,p)[0],names=R))
    return rows


def main(root,maps,scopes,earlier,native,extra_out,copies_out):
    first={r['file']:r for r in json.loads(earlier.read_text())}
    atoms={r['file']:r['bodyAtom']for r in json.loads(native.read_text())}
    W={r['file']:r for r in json.loads(scopes.read_text()) if r['file']not in first or first[r['file']]['moreSentinels']}
    O=[];extra=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h not in W:
            continue
        r=W.pop(h)
        s=next(q for q in f['streams']if q['id']==r['stream'])
        b=s['data'];a,z=r['at'][0],min(r['dimOffsets'])
        K=next(q for q in f['streams']if q['type']in ('KeyWords','KeyWords__ZLB'))
        names={(int(e.get('id')),e.get('Name'))for e in xml(K)if e.get('id') and e.get('Name')}
        prior={j for p,_,j,n in candidates(b,features_tag(b))if p<a and (j,n)in names}
        S=[m.start()-22 for m in MARK.finditer(b,a,z)if m.start()-22>a+2]
        U=read(b,S,z,prior)
        if h not in first:
            for i,q in enumerate(U):
                count=struct.unpack_from('<H',b,q['at']-2)[0]
                if not 0<count<=len(U)-i:
                    continue
                V=U[i:i+count]
                if any(v['tag']!=q['tag'] or len(v['names'])!=4 for v in V):
                    continue
                if i+count<len(U)and U[i+count]['tag']==q['tag']:
                    continue
                if any(any(y[0]-x[0]not in (20,24) for x,y in zip(v['names'],v['names'][1:]))for v in V):
                    continue
                extra.append(dict(file=h,code=c,stream=s['id'],owner=r['owner'],count=count,countAt=q['at']-2,
                                  skippedMarkers=i,moreSentinels=len(U)-i-count,
                                  rows=[dict(at=v['at'],roleNames=v['names'])for v in V]))
            continue
        F=first[h]
        n=F['count']
        assert len(U)==n+F['moreSentinels'] and [v['names']for v in U[:n]]==[q['roleNames']for q in F['rows']]
        A=atoms[h]
        pack=struct.pack('<II',A,A)
        for j,q in enumerate(U[n:],n):
            role=[x[1:]for x in q['names']]
            same=[i for i,v in enumerate(U[:n])if role==[x[1:]for x in v['names']]]
            k,=same
            base=U[k]
            p0,p1=base['at'],q['at']
            end0=base['names'][-1][0]+20
            end1=q['names'][-1][0]+20
            atomLimit=min(z,p1+280,U[j+1]['at']if j+1<len(U)else z)
            atom_offsets=[v for v in range(end1,atomLimit-7)if b[v:v+8]==pack]
            equal=[b[x[0]:x[0]+20]==b[y[0]:y[0]+20]for x,y in zip(base['names'],q['names'])]
            O.append(dict(file=h,stream=s['id'],code=c,owner=r['owner'],copyAt=p1,firstAt=p0,firstOrdinal=k,
                          exactFrames=sum(equal),exactAfterTag=b[p0+2:end0]==b[p1+2:end1],
                          bytesThroughNames=end1-p1-2,tupleEnd=end1,bodyAtom=A,atomCopies=atom_offsets,
                          remainingRecordLength=(U[j+1]['at']-p1 if j+1<len(U)else None)))
    assert not W and len(O)==20 and len(extra)==1
    extra_out.write_text(json.dumps(extra,indent=1))
    copies_out.write_text(json.dumps(sorted(O,key=lambda r:(r['file'],r['copyAt'])),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
