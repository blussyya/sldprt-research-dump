"""Replay older component references and compare the large expanded frame with its literal form."""
import hashlib
import json
import lzma
from collections import Counter, defaultdict
from pathlib import Path
import re
import struct
import sys

BASE = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (302,317,327,368,370,546,618,177)]
from component_appearance import wide
from feature_nodes import xml
from keys import keys as face_keys, table as face_table
from repeated_appearances import appearance, prefix
from root_visual_component import ATTR, PROPS, STATE, UNIT, root, tail
from visual_component_links import FEATURE, HEAD, TERM, marker
from visual_feature_documents import independent_feature_pairs
from visual_state_keys import HOLDER, KEY, declaration, inputs, keys, names, views

CODES = {4400,4700,6000,7000,10000}
FACE = declaration('moCompFace_c')
SOLID = declaration('moCompSolidBody_c')
STATE_HEAD = HEAD
CHILD_STATE_HEAD = struct.pack("<5I",1,0,6,1,0)
EMPTY = b'\xff\xfe\xff\x00'
BAD = (AssertionError, IndexError, UnicodeError, ValueError, struct.error)


def short(b, p):
    return struct.unpack_from('<H', b, p)[0]


def word(b, p):
    return struct.unpack_from('<I', b, p)[0]


def fpair(b, p):
    return struct.unpack_from('<2I', b, p)


def fields(data, a, z, label):
    assert 0 <= a <= z
    if a < z:
        data.append([a,z,label])


def class_link(b, p, n):
    return b[p:p+2] == struct.pack('<H',0x8000+n)


def root_context(b, code):
    if len(b)<36 or word(b,0) != code or not b.startswith(KEY,8):
        return
    kk = keys(b,8+len(KEY),code)
    if not kk or not (nn := names(b,kk[1],code)):
        return
    start = nn[1]
    checked = root(b,start,code)
    if not checked:
        return
    state_at = b.find(STATE,checked[-1])
    if state_at < 0:
        return
    q = state_at + len(STATE)
    if b[q:q+20] != STATE_HEAD:
        return
    props = b.startswith(PROPS,checked[-1])
    if not props and (code != 4400 or checked[-1]+2 != state_at or short(b,checked[-1])):
        return
    # EXP-1271: a literal class and its new object take consecutive archive indexes.
    cidx = {k:1+2*i for i,k in enumerate(('key','rootComponent','unit','propertyAttribute')
                                               + ('property',)*props + ('state',))}
    return q+20,cidx,checked[-1]


def after_component(b,p,code,width,term):
    if not marker(b[p+2:p+2+width],width) and not (
            width==39 and b[p+2:p+37]==bytes(35)):
        return
    a=p+2+width
    if b[a+8:a+20]==term:
        return a


def simple(b, p, cidx, code, ids, *, first_shift=0, slot_shift=0, count_delta=0):
    # Replay the first feature under the root state, then walk exact component boundaries.
    p += first_shift
    if not b.startswith(FEATURE,p):
        return
    p += len(FEATURE)
    last = cidx['state']+2+slot_shift
    fid = last
    states = {cidx['state']+1+slot_shift}
    props = set()
    rows, spans = [], []
    face_stop = None
    width = 43
    while p+65 < len(b):
        if not class_link(b,p,cidx['unit']+slot_shift):
            return
        a = after_component(b,p,code,width,TERM)
        if a is None:
            return
        z = a+20
        prop_id = short(b,z)
        if class_link(b,z,cidx['propertyAttribute']+slot_shift):
            if word(b,z+2)+count_delta!=1 or short(b,z+6):
                return
            fields(spans,z,z+2,'shortPropertyAttributeClass')
            fields(spans,z+2,z+6,'propertyAttributeCount')
            fields(spans,z+6,z+8,'nullPropertyReference')
            props.add(last+3)
            q=z+8
            extra=1
        elif prop_id in props:
            fields(spans,z,z+2,'propertyAttributeObjectReference')
            q=z+2
            extra=0
        else:
            return
        this_state = short(b,q)
        if class_link(b,q,cidx['state']+slot_shift):
            if b[q+2:q+22]!=CHILD_STATE_HEAD:
                return
            fields(spans,q,q+2,'shortStateAttributeClass')
            fields(spans,q+2,q+6,'stateAttributeCount')
            fields(spans,q+6,q+10,'stateRowFirstWordUnknown')
            fields(spans,q+10,q+18,'stateRowConstantWordsUnknown')
            fields(spans,q+18,q+22,'stateRowZeroUnknown')
            states.add(last+3+extra)
            q+=22
            extra+=1
        elif this_state in states:
            fields(spans,q,q+2,'stateAttributeObjectReference')
            q+=2
        else:
            return
        rows.append([p,a,z,q,fpair(b,a)[0] in ids])
        last += 2+extra
        if q+8==len(b) and b[q:]==bytes(8):
            fields(spans,q,q+8,'terminalZeroWordsUnknown')
            return rows,spans,face_stop
        if b.startswith((FACE,SOLID),q):
            face_stop=q
            return rows,spans,face_stop
        if not class_link(b,q,fid):
            return
        p=q+2


def old4400(b,p,cidx,code,ids,*,first_shift=0,slot_shift=0):
    p += first_shift
    fid=cidx['rootComponent']+slot_shift
    uid=cidx['unit']+slot_shift
    sid=cidx['state']+slot_shift
    last=sid+2
    last_state=sid+1
    rows,spans=[],[]
    while class_link(b,p,fid):
        if not class_link(b,p+2,uid):
            return
        a=after_component(b,p+2,code,39,TERM)
        if a is None:
            return
        q=a+20
        # Before its first reuse, this property attribute was the literal root object.
        if short(b,q)!=cidx['propertyAttribute']+1+slot_shift:
            return
        fields(spans,p,p+2,'shortFeatureComponentClass')
        fields(spans,p+2,p+4,'shortUnitComponentClass')
        fields(spans,p+4,a,'unitComponentBodyUnknown')
        fields(spans,a,a+4,'featureIdCandidate' if word(b,a) in ids else 'featureIdUnknown')
        fields(spans,a+4,a+20,'featureComponentTailUnknown')
        fields(spans,q,q+2,'propertyAttributeObjectReference')
        q+=2
        extra=0
        if class_link(b,q,sid) and b[q+2:q+22]==CHILD_STATE_HEAD:
            last_state=last+2
            fields(spans,q,q+2,'shortStateAttributeClass')
            fields(spans,q+2,q+6,'stateAttributeCount')
            fields(spans,q+6,q+22,'stateAttributeBodyUnknown')
            q+=22
            extra=1
        elif short(b,q) == last_state:
            fields(spans,q,q+2,'stateAttributeObjectReference')
            q+=2
        else:
            return
        rows.append([p,a,q,word(b,a) in ids])
        p=q
        last+=2+extra
    if not rows or not b.startswith(HOLDER,p):
        return
    h=p+len(HOLDER)
    if not class_link(b,h,uid):
        return
    q=h+2
    # The holder has no feature ID. Its body ends in the same three constants.
    k=q+51
    if b[q:q+35]!=bytes(35) or b[k-12:k]!=TERM or not class_link(b,k,cidx['propertyAttribute']+slot_shift):
        return
    prop=k+6
    if word(b,k+2)!=1 or not b.startswith(PROPS,prop):
        return
    raw=prop+len(PROPS)
    pre=prefix(b,raw+12)
    if pre is None:
        return
    fields(spans,p,h,'holderComponentDeclaration')
    fields(spans,h,h+2,'shortUnitComponentClass')
    fields(spans,q,k,'holderBodyUnknown')
    fields(spans,k,k+2,'shortPropertyAttributeClass')
    fields(spans,k+2,prop,'propertyAttributeCount')
    fields(spans,prop,raw,'visualPropertyDeclaration')
    fields(spans,raw,raw+12,'appearancePrefixUnknown')
    fields(spans,raw+12,pre[2],'appearanceLeadCStrings')
    fields(spans,pre[2],pre[3],'appearanceLeadScalarsUnknown')
    return rows,spans,raw


def appear_spans(b, start, stop, cidx, code, *, shift=0):
    p=start+shift
    if fpair(b,p)!=(2,2) or not class_link(b,p+8,cidx['propertyAttribute']) or word(b,p+10)!=1:
        return
    if not class_link(b,p+14,cidx['property']):
        return
    q=p+16
    pre=prefix(b,q+12)
    if pre is None:
        return
    app=appearance(b,pre[3],stop)
    if not app or short(b,stop-2)!=cidx['state']+1:
        return
    offs,_,lead=app
    t=tail(b,offs[-1],stop-2,code)
    if not t:
        return
    spans=[]
    fields(spans,p,p+8,'beforePropertyAttributeUnknown')
    fields(spans,p+8,p+10,'shortPropertyAttributeClass')
    fields(spans,p+10,p+14,'propertyAttributeCount')
    fields(spans,p+14,p+16,'shortVisualPropertyClass')
    fields(spans,q,q+12,'appearancePrefixUnknown')
    fields(spans,q+12,pre[2],'appearanceLeadCStrings')
    cursor=pre[2]
    for a,z in ([lead] if lead else [])+[(offs[x],offs[x+1]) for x in (0,2,4,6,9)]+t:
        fields(spans,cursor,a,'appearanceBodyUnknown')
        fields(spans,a,z,'appearanceCString')
        cursor=z
    fields(spans,cursor,stop-2,'appearanceBodyUnknown')
    fields(spans,stop-2,stop,'stateAttributeObjectReference')
    return spans,q,offs[-1]


def surface_prefixes(b):
    skip=(declaration('moFaceRef_c'),declaration('moFR_c'))
    from component_face_spans import has_face_prefix
    for hit in re.finditer(re.escape(skip[0]),b):
        a=hit.end()+38
        if not has_face_prefix(b,hit.start()):
            continue
        q=a+6
        if b[a:q-2]!=b'\xff\xff\x01\x00':
            continue
        n=short(b,q-2)
        name=b[q:q+n]
        if not re.fullmatch(rb'mo[A-Za-z0-9]+SurfIdRep_c',name):
            continue
        if b[q+n:q+n+2]!=bytes(2) or not b.startswith(skip[1],q+n+2):
            continue
        yield [a,q+n,'surfaceNameDeclaration'], [q+n,q+n+2,'surfaceNamePrefixZeroUnknown']


def long_class_run(b, x, end, cidx, ids, pairs, *, shift=0, slot_shift=0, repeated_shift=0):
    x+=shift
    p=x+len(FEATURE)
    if not b.startswith(FEATURE,x):
        return
    second_tag=p+81+repeated_shift
    if b[second_tag+2:second_tag+4]!=struct.pack('<H',0x8000+cidx['unit']):
        return
    tag=short(b,second_tag)-0x8000+slot_shift
    if not cidx['state']<tag<0x8000:
        return
    last=tag
    states={cidx['state']+1}
    spans, rows=[],[]
    begin=x
    prop_ref=None
    fields(spans,x,p,'featureComponentDeclaration')
    while p+65<end:
        if not class_link(b,p,cidx['unit']):
            return
        a=after_component(b,p,7000,43,struct.pack('<3I',2,1,2))
        if a is None:
            return
        z=a+20
        field=short(b,z)
        if prop_ref is None:
            prop_ref=field
        if field!=prop_ref or not 0<field<tag:
            return
        fields(spans,p,p+2,'shortUnitComponentClass')
        fields(spans,p+2,a,'unitComponentBodyUnknown')
        pair=fpair(b,a)
        if pair[0] not in ids:
            return
        fields(spans,a,a+4,'featureIdCandidate')
        fields(spans,a+4,a+8,'featureSavedSecond' if pair in pairs else 'featureSecondWordUnknown')
        fields(spans,a+8,z,'terminalWordsUnknown')
        fields(spans,z,z+2,'propertyLinkWordUnknown')
        k=z+2
        state=short(b,k)
        new_class=False
        if state in states:
            fields(spans,k,k+2,'stateAttributeObjectReference')
            ref=b[z:k+2]
            k+=2
        elif class_link(b,k,cidx['state']) and b[k+2:k+22]==CHILD_STATE_HEAD:
            new_class=True
            state=last+3
            states.add(state)
            fields(spans,k,k+2,'shortStateAttributeClass')
            fields(spans,k+2,k+6,'stateAttributeCount')
            fields(spans,k+6,k+22,'stateAttributeBodyUnknown')
            ref=struct.pack('<2H',prop_ref,state)
            k+=22
        else:
            return
        if fpair(b,k)!=(2,2) or short(b,k+8)!=prop_ref or short(b,k+10) not in states:
            return
        fields(spans,k,k+8,'beforeRepeatedPairUnknown')
        fields(spans,k+8,k+10,'repeatedPropertyLinkWordUnknown')
        fields(spans,k+10,k+12,'repeatedStateAttributeObjectReference')
        rows.append([begin,a,z,k+12,pair in pairs,new_class,b[k+8:k+12]==ref])
        last+=2+new_class
        p=k+12
        if p+4==end and b[p:end]==bytes(4) and len(rows)>1:
            fields(spans,p,end,'beforeKeyCountZeroUnknown')
            return rows,spans
        if not class_link(b,p,tag):
            return
        begin=p
        fields(spans,p,p+2,'shortFeatureComponentClass')
        p+=2


def terminal_key_offset(b):
    hit=next(face_keys(b),None)
    if not hit:
        return
    at=hit[0]-4
    table0=face_table(b,at)
    if table0:
        return at


def copy_targets(f):
    for s in f['streams']:
        if s['type']=='DisplayLists':
            yield s['id'],None,s['data']
        elif s['type']=='DisplayLists__ZLB':
            import zlib
            for j,p in enumerate(s['parts']):
                b=b''.join(zlib.decompress(s['data'][a+8:z]) for a,z,*_ in p['chunks'])
                if len(b)==p["n"] and ("digest" not in p or hashlib.sha256(b).hexdigest()==p["digest"]):
                    yield s['id'],j,b



def matched_copies(b, a, z, targets, seed=36):
    if z-a<seed or len(set(b[a:a+seed]))<8:
        return []
    out=[]
    for si,sj,bb in targets:
        for hit in re.finditer(re.escape(b[a:a+seed]),bb):
            a0=hit.start()
            n=seed
            while a+n<z and a0+n<len(bb) and b[a+n]==bb[a0+n]:
                n+=1
            if any(b[a+h:a+h+n]==bb[a0:a0+n] for h in (-4,-2,2,4)):
                continue
            out.append([si,sj,a0,a0+n,n])
    return out


def old_appearance(b,a,z,targets):
    c=matched_copies(b,a,z,targets)
    complete=[r for r in c if r[-1]==z-a]
    if z-a!=255 or not complete:
        return
    spans=[]
    p=prefix(b,a+12)
    cursor=p[-1]
    for k in (102,122,231,243):
        v=wide(b,a+k,z)
        if not v or bool(v[1])!=(k==122):
            return
        fields(spans,cursor,a+k,'appearanceBodyUnknown')
        fields(spans,a+k,v[0],'appearanceCString')
        cursor=v[0]
    fields(spans,cursor,z,'appearanceBodyUnknown')
    return complete,spans


def late_appearance(b,start,stop,cl,targets):
    found=[]
    marker=struct.pack('<HIH',0x8000+cl['propertyAttribute'],1,0x8000+cl['property'])
    for m in re.compile(re.escape(marker)).finditer(b,start,stop):
        a=m.end()
        if not (p:=prefix(b,a+12)):
            continue
        copies=matched_copies(b,a,stop,targets)
        if not copies:
            continue
        n=max(r[-1] for r in copies)
        if n < max(p[-1]-a,100):
            continue
        z=a+n
        spans=[]
        fields(spans,m.start(),m.start()+2,'shortPropertyAttributeClass')
        fields(spans,m.start()+2,a-2,'propertyAttributeCount')
        fields(spans,a-2,a,'shortVisualPropertyClass')
        fields(spans,a,a+12,'appearancePrefixUnknown')
        fields(spans,a+12,p[2],'appearanceLeadCStrings')
        fields(spans,p[2],p[3],'appearanceLeadScalarsUnknown')
        last=p[3]
        for q in re.compile(re.escape(EMPTY)).finditer(b,last,z):
            if q.start()>=last:
                fields(spans,last,q.start(),'appearanceCopyUnknown')
                fields(spans,q.start(),q.end(),'appearanceEmptyCString')
                last=q.end()
        fields(spans,last,z,'appearanceCopyUnknown')
        found.append([a,z,copies,spans])
    return found if len(found)==1 else []


def surfaces_after_document(b, start, stop, pairs, ids):
    literal=re.compile(rb'\xff\xff\x01\x00([\x04-\x70])\x00')
    rows=[]
    for m in literal.finditer(b,start,stop):
        q=m.end()+m[1][0]
        if q+14>stop or not re.fullmatch(rb'mo[A-Za-z0-9]+SurfIdRep_c',b[m.end():q]):
            continue
        ctx,frm,obj=struct.unpack_from('<3H',b,q)
        if ctx or not 0x8000<frm<0xffff or not 0<obj<0x8000:
            continue
        pair=fpair(b,q+6)
        if pair[0] not in ids or not 725846400<=pair[1]<2145916800:
            continue
        exact=pair in pairs
        shifted=sum(fpair(b,q+6+h) in pairs for h in (-4,-2,2,4))
        spans=[]
        fields(spans,m.start(),q,'surfaceNameDeclaration')
        fields(spans,q,q+2,'surfaceNamePrefixZeroUnknown')
        fields(spans,q+2,q+4,'featureReferenceClassCandidateUnknown')
        fields(spans,q+4,q+6,'externalDocumentObjectCandidateUnknown')
        fields(spans,q+6,q+10,'featureIdCandidate')
        fields(spans,q+10,q+14,'featureSavedSecond' if exact else 'featureSecondWordUnknown')
        rows.append([m.start(),q,exact,shifted,spans])
    return rows


def run(root_dir,maps):
    tally=Counter()
    by_code=defaultdict(Counter)
    results=[]
    seen=set()
    for f in inputs(root_dir,maps):
        d,c=f['sha'][:8],f['version']
        if c not in CODES or d in seen:
            continue
        seen.add(d)
        vis=[s for s in f['streams'] if s['type']=='VisualStates__ZLB']
        if not vis:
            continue
        key=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        ids={int(x.get('id')) for x in xml(key) if x.get('id') and x.get('Name')} if key else set()
        pairs=independent_feature_pairs(f,ids)
        for s in vis:
            for j,b in views(s):
                p0=s['parts'][j]
                assert len(b)==p0["n"]
                assert "digest" not in p0 or hashlib.sha256(b).hexdigest()==p0["digest"]
                stat=by_code[c]
                stat['expandedSections']+=1
                ctx=root_context(b,c)
                if not ctx:
                    continue
                at,cl,lit_prop=ctx
                stat['rootContexts']+=1
                spans,rows,qual=[],[],{}
                main_check=old4400 if c==4400 else simple
                args=(b,at,cl,c,ids)
                parsed=main_check(*args)
                if parsed:
                    name='old4400' if c==4400 else 'simple'
                    rr,ss,stop=parsed
                    stat[name+'Archives']+=1
                    stat[name+'Rows']+=len(rr)
                    stat[name+'KeywordRows']+=sum(r[-1] for r in rr)
                    spans.extend(ss)
                    rows.extend(rr)
                    qual[name]=[at,stop]
                    if name=='old4400' and stop is not None:
                        end=len(b)-10
                        if short(b,end)==cl['state']+1 and b[end+2:]==bytes(8):
                            if cp:=old_appearance(b,stop,end,list(copy_targets(f))):
                                copies,new=cp
                                stat['code4400FullCopySections']+=1
                                stat['code4400FullCopyDestinations']+=len(copies)
                                spans.extend(new)
                                fields(spans,end,end+2,'stateAttributeObjectReference')
                                fields(spans,end+2,len(b),'terminalZeroWordsUnknown')
                                qual['oldAppearance']=[stop,end,copies]
                    for off in (-4,-2,2,4):
                        stat[name+'ShiftedStarts']+=bool(main_check(*args,first_shift=off))
                    for off in (-1,1):
                        stat[name+'ShiftedSlots']+=bool(main_check(*args,slot_shift=off))
                    if name=='simple':
                        for off in (-1,1):
                            stat[name+'ShiftedCounts']+=bool(main_check(*args,count_delta=off))
                if c==10000 and not parsed and b[at:]==bytes(8) and b.startswith(PROPS,lit_prop):
                    # No nonempty key table or trailing object begins in the eight bytes.
                    fields(spans,at,len(b),'terminalZeroWordsUnknown')
                    stat['emptyTerminal']+=1
                    stat['emptyTerminalShifted']+=sum(b[at+h:]==bytes(8) for h in (-4,-2,2,4))
                if c==7000:
                    stop=b.find(SOLID,at)
                    if stop>=0 and (ap:=appear_spans(b,at,stop,cl,c)):
                        ss,a,z=ap
                        spans.extend(ss)
                        stat['expandedAppearance']+=1
                        stat['shiftedAppearance']+=sum(bool(appear_spans(b,at,stop,cl,c,shift=h))
                                                       for h in (-4,-2,2,4))
                        obj=lit_prop+len(PROPS)
                        witnesses=matched_copies(b,a,z,list(copy_targets(f)))
                        stat['appearanceDisplayPrefixCopies']+=len(witnesses)
                        stat['appearanceFullDisplayCopies']+=sum(r[-1]==z-a for r in witnesses)
                        qual['appearance']=[a,z,witnesses,prefix(b,obj+12) is not None]
                    try:
                        finish=terminal_key_offset(b)
                    except BAD:
                        finish=None
                    if finish:
                        for h in re.compile(re.escape(FEATURE)).finditer(b,at,finish):
                            args=(b,h.start(),finish,cl,ids,pairs)
                            if not (p:=long_class_run(*args)):
                                continue
                            rr,ss=p
                            spans.extend(ss)
                            rows.extend(rr)
                            stat['longArchives']+=1
                            stat['longRows']+=len(rr)
                            stat['longFeaturePairs']+=sum(r[-3] for r in rr)
                            stat['longNewStateObjects']+=sum(r[-2] for r in rr)
                            stat['longRepeatedStateEqual']+=sum(r[-1] for r in rr)
                            stat['longRepeatedStateOtherObject']+=sum(not r[-1] for r in rr)
                            stat['longShiftedStarts']+=sum(bool(long_class_run(*args,shift=h))
                                                           for h in (-4,-2,2,4))
                            stat['longShiftedRepeatedClasses']+=sum(bool(long_class_run(*args,repeated_shift=h))
                                                                    for h in (-4,-2,2,4))
                            stat['longShiftedSlotReplay']+=sum(bool(long_class_run(*args,slot_shift=h))
                                                               for h in (-1,1))
                            qual['long']=[h.start(),finish]
                if c in (4700,7000):
                    try:
                        finish=terminal_key_offset(b)
                    except BAD:
                        finish=None
                    if finish is not None:
                        start=b.find(declaration('moFR_c'),at,finish)
                        if start>=0:
                            for x,z,exact,shifted,r in surfaces_after_document(b,start,finish,pairs,ids):
                                spans.extend(r)
                                stat['surfaceShortBodies']+=1
                                stat['surfaceShortPairs']+=exact
                                stat['surfaceShortPairShifted']+=shifted
                            if c==4700:
                                for a,z,cp,r in late_appearance(b,start,finish,cl,list(copy_targets(f))):
                                    spans.extend(r)
                                    stat['lateAppearanceCopySections']+=1
                                    stat['lateAppearanceCopyDestinations']+=len(cp)
                                    qual['lateAppearance']=[a,z,cp]
                for rr in surface_prefixes(b):
                    spans.extend(rr)
                    stat['surfaceDeclarations']+=1
                if spans:
                    spans.sort()
                    assert spans[-1][1]<=len(b)
                    assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:])), (d,c,qual)
                    results.append([d,s['id'],j,c,rows,qual,spans])
    for stat in by_code.values():
        tally.update(stat)
    return dict(counts=tally,byCode=by_code,results=sorted(results))


if __name__=='__main__':
    root_dir,maps,out=map(Path,sys.argv[2:])
    proof=run(root_dir,maps)
    out.write_text(json.dumps(proof,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(proof['counts'],sort_keys=True))
