"""Check the suffix after older property copies and one configuration-scoped face name."""
import json
import lzma
from pathlib import Path
import re
import struct
import sys
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"EXP1283"))
from check_expanded_visual import (BAD, EMPTY, declaration, fpair, independent_feature_pairs,
                                   inputs, root_context, short, terminal_key_offset, views, wide,
                                   xml)
from manager import headers

END_FACE=declaration('moEndFaceSurfIdRep_c')
ID_RUN=(24,20,28,20)


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()) if path.suffix=='.xz' else path.read_bytes())


def config_pairs(f,c):
    s=next((s for s in f['streams'] if s['type']=='CMgrHdr2'),None)
    if not s:
        return {}
    result={}
    try:
        for row in headers(s['data'],c)[0]:
            number,name=row[4],row[6]
            if name in result:
                result[name]=None
            else:
                result[name]=number
    except BAD:
        return {}
    return result


def own_pairs(f,ids,num):
    s=[s for s in f['streams'] if s['type'] in ('Config-N','Config-N-ResolvedFeatures')
       and re.fullmatch(r'Config-'+str(num)+r'(?:-ResolvedFeatures)?',s['name'].rsplit('/',1)[-1],
                        re.IGNORECASE)]
    return independent_feature_pairs({'streams':s},ids)


def child_frame(f,b,decl,ids,by_name,*,shift=0,pair_shift=0,wrong_scope=False):
    if not b.startswith(END_FACE,decl):
        return
    h=decl+len(END_FACE)
    ca=h+34+shift
    root=wide(b,ca,len(b))
    if not root:
        return
    q,name=root
    num=by_name.get(name)
    if num is None:
        return
    if wrong_scope:
        pair=set().union(*(own_pairs(f,ids,n) for n in set(by_name.values())-{num,None}))
    else:
        pair=own_pairs(f,ids,num)
    if not pair:
        return
    first=q+12+pair_shift
    at=[first]
    for delta in ID_RUN:
        at.append(at[-1]+delta)
    if at[-1]+8>len(b) or not all(fpair(b,p) in pair for p in at):
        return
    if short(b,h) or short(b,h+2)<0x8000:
        return
    if any(short(b,p-6) or short(b,p-4)!=short(b,h+2) for p in at[1:]):
        return
    rows=[[decl,h,'surfaceNameDeclaration'],
          [h,h+2,'surfaceNamePrefixZeroUnknown'],
          [h+2,h+4,'reusedFeatureClassCandidateUnknown'],
          [h+4,ca,'inlineDocumentHeaderUnknown'],
          [ca,q,'configurationName'],
          [q,first,'afterConfigurationUnknown']]
    end=first
    for p in at:
        if p>end:
            rows.extend(([end,p-8,'afterNamedFeatureUnknown'],
                         [p-8,p-6,'shortSurfaceNameClassCandidateUnknown'],
                         [p-6,p-4,'surfaceNamePrefixZeroUnknown'],
                         [p-4,p-2,'reusedFeatureClassCandidateUnknown'],
                         [p-2,p,'externalDocumentObjectCandidateUnknown']))
        rows.extend(([p,p+4,'featureId'],[p+4,p+8,'featureSavedSecond']))
        end=p+8
    return rows


def suffix_candidates(b,k,index):
    a=k-140
    if a<0 or short(b,k-6)!=index or b[k-4:k]!=bytes(4):
        return
    offsets=[k+x for x in (-92,-46,-30,-18)]
    if not all(b[p:p+4]==EMPTY for p in offsets):
        return
    fields=[]
    for p in offsets:
        fields.extend(([a,p,'terminalAppearanceCopyUnknown'],[p,p+4,'appearanceEmptyCString']))
        a=p+4
    fields.extend(([a,k-6,'terminalAppearanceCopyUnknown'],
                   [k-6,k-4,'stateAttributeObjectReference'],
                   [k-4,k,'beforeKeyCountZeroUnknown']))
    return fields


def main(fixtures,maps,prior,out,against=None):
    wanted={(d,i,j):(c,qual) for d,i,j,c,rs,qual,ss in load(prior)['results']}
    sfx=[]
    data={}
    extra=[]
    counts=Counter()
    for f in inputs(fixtures,maps):
        d,c=f['sha'][:8],f['version']
        if c not in (4700,7000):
            continue
        for s in f['streams']:
            if s['type']!='VisualStates__ZLB':
                continue
            for j,b in views(s):
                key=(d,s['id'],j)
                if key not in wanted:
                    continue
                _,qual=wanted[key]
                ctx=root_context(b,c)
                if not ctx:
                    continue
                a0,cl,_=ctx
                k=terminal_key_offset(b)
                if not k:
                    continue
                if c==4700 and 'lateAppearance' in qual:
                    counts['terminalCandidates']+=1
                    if sp:=suffix_candidates(b,k,cl['state']+1):
                        sfx.append([*key,k,sp])
                        data[key]=b
                        counts['terminalShape']+=1
                        counts['shiftedSuffixShape']+=sum(bool(suffix_candidates(b,k+h,cl['state']+1))
                                                            for h in (-4,-2,2,4))
                if c!=7000:
                    continue
                key_stream=next((s0 for s0 in f['streams'] if s0['type'] in ('KeyWords','KeyWords__ZLB')),None)
                if not key_stream:
                    continue
                ids={int(e.get('id')) for e in xml(key_stream) if e.get('id') and e.get('Name')}
                cfg=config_pairs(f,c)
                for h in re.compile(re.escape(END_FACE)).finditer(b,a0,k):
                    a=h.start()
                    counts['code7000EndFaceLiteral']+=1
                    args=f,b,a,ids,cfg
                    if not (r:=child_frame(*args)):
                        continue
                    counts['configurationScopedNameWalks']+=1
                    counts['configurationScopedPairs']+=5
                    counts['reassignedConfigurationMatches']+=bool(child_frame(*args,wrong_scope=True))
                    counts['shiftedNameStarts']+=sum(bool(child_frame(*args,shift=h)) for h in (-4,-2,2,4))
                    counts['shiftedNamePairs']+=sum(bool(child_frame(*args,pair_shift=h)) for h in (-4,-2,2,4))
                    extra.append([*key,r])
    result={}
    for d,i,j,k,rows in sfx:
        b=data[d,i,j]
        same=[]
        for dd,ii,jj,q,_ in sfx:
            if dd==d:
                continue
            bb=data[dd,ii,jj]
            if b[k-140:k]==bb[q-140:q]:
                assert all(b[k-140:k]!=bb[q-140+h:q+h] for h in (-4,-2,2,4))
                same.append([dd,ii,jj,q])
        if same:
            result[d,i,j]=rows
            counts['terminalCopySections']+=1
            counts['terminalCopySameCorpusWitnesses']+=len(same)
    for d,i,j,rows in extra:
        key=d,i,j
        result.setdefault(key,[]).extend(rows)
    packed=[[d,i,j,sorted(rs)] for (d,i,j),rs in sorted(result.items())]
    proof=dict(counts=counts,suffixShapes=sfx,rows=packed)
    out.write_text(json.dumps(proof,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[2:]))
