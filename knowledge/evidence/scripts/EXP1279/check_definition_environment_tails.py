"""Check named Definition environment tails and the older configuration table."""
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import argparse
import json
import math
import struct
import sys

E = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(E/f'EXP{n}') for n in (183, 191, 195, 203, 211, 234, 1022, 1264)]
from arrays import inputs, u16, u32
from check_definition_document_frames import read as transform
from definition import BOM, ENV, MGR, ROOT, declare, environment, font_table
from feature_nodes import xml
from manager import headers, string
from read_configuration_parameter_lists import table as workbook
from views import VIEW, read as model_views

BAD = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)
WIDE = b'\xff\xfe\xff'
EMPTY = WIDE+b'\0'
RECT = declare('CRectNonOleItems_c')
TABLE = declare('uoConfigurationTable_c')
SHIFT = (-4, -2, 2, 4)
BOOK_CONTROL = '118a3cb020176df010d601ce87296bcb383ce4a672756d0b0c70b0a7a6f5c56d'


def str_at(b, p, z, empty=False):
    if p<0 or p+4>z or not b.startswith(WIDE,p):
        return
    try:
        q,s=string(b,p)
    except BAD:
        return
    if q<=z and len(s)<=512 and ((empty and s=='') or (not empty and s and s.isprintable())):
        return q,s


def read_settings(b,p,q,code,last):
    if p<0 or p+159>q or u16(b,p) or not b.startswith(EMPTY,p+47) or not b.startswith(EMPTY,p+155):
        return
    coords=struct.unpack_from('<4d',b,p+2)
    if not all(math.isfinite(x) and abs(x)<1e8 for x in coords) or coords[-1]<=0:
        return
    width=q-p
    if width in (177,204,208):
        n=177
        strings=[47,155]
    elif width>=257 and b.startswith(EMPTY,p+239):
        n=257 if code<9000 else 261
        strings=[47,155,239]
    else:
        return
    if p+n>q or (not last and p+n!=q):
        return
    if last and width not in (204,208,288,292,320,352) and not b.startswith(RECT,p+n+2):
        return
    spans=[[p,p+2,'secondaryPrefixUnknown'],[p+2,p+34,'secondaryF64TupleUnknown']]
    t=p+34
    for offset in strings:
        a=p+offset
        spans.extend([[t,a,'settingsFieldsUnknown'],[a,a+4,'emptySettingsCString']])
        t=a+4
    spans.append([t,p+n,'settingsFooterUnknown'])
    return p+n,spans


def typed_views(f):
    out=defaultdict(list)
    for s in f['streams']:
        if s['type']!='Config-N':
            continue
        b=s['data']
        try:
            for a,n,x,p,z,flag,rotation,t in model_views(b,b.index(VIEW),f['version']):
                _,name=string(b,n)
                out[name].append((s['id'],b[p:p+32],rotation))
        except BAD:
            continue
    return out


def names_for_part(f):
    cfg = []
    idx = defaultdict(set)
    for s in f['streams']:
        if s['type']=='CMgrHdr2':
            try:
                cfg = [r[6] for r in headers(s['data'],f['version'])[0]]
            except BAD:
                continue
        elif s['type'] in ('KeyWords','KeyWords__ZLB'):
            for e in xml(s):
                n,i=e.get('Name'),e.get('id')
                if n and i:
                    idx[n].add(int(i))
    return cfg,idx


def table_lists(b, p, stop, columns, kw):
    groups=[]
    for _ in range(3):
        if p+2>stop:
            return
        n=u16(b,p)
        if not 1<=n<=512:
            return
        a=p
        p+=2
        rows=[]
        for _ in range(n):
            got=str_at(b,p,stop)
            if got is None:
                return
            q,s=got
            if q+4>stop:
                return
            rows.append((p,q,q+4,s,u32(b,q)))
            p=q+4
        groups.append((a,p,rows))
    first,second,third=[g[2] for g in groups]
    if [r[3] for r in first]!=[r[3] for r in third]:
        return
    if not all(s in columns and v==1 for _,_,_,s,v in first):
        return
    if not all(v in kw[s] for _,_,_,s,v in second):
        return
    return groups


def parse_table(f,b,a,stop,book,G):
    p=a+len(TABLE)
    names,kw=names_for_part(f)
    if not names or not b.startswith(TABLE,a) or p+16>stop:
        return
    if struct.unpack_from('<3H',b,p)!=(65535,1,0) or len(set(names))!=len(names):
        return
    q=p+6
    n=u16(b,q)
    if n!=len(names) or not b.startswith(EMPTY,q+2):
        return
    r=q+6
    m=u16(b,r)
    if not 1<=m<=512:
        return
    F=[[a,p,'configurationTableDeclaration'],[p,q,'configurationTablePrefixUnknown'],
       [q,q+2,'configurationNameCount'],[q+2,r,'configurationTableEmptyCString'],
       [r,r+2,'configurationTableColumnCount']]
    t=r+2
    columns=[]
    positions=[]
    for i in range(1,m+1):
        k=str_at(b,t,stop)
        if not k:
            return
        u,s=k
        if u+2>stop or u16(b,u)!=i:
            return
        positions.append((t,u))
        columns.append(s)
        F.extend([[t,u,'configurationTableColumnName'],[u,u+2,'configurationTableColumnOrdinal']])
        t=u+2
    for name in names:
        k=str_at(b,t,stop)
        if not k or k[1]!=name:
            return
        z,_=k
        F.append([t,z,'configurationTableConfigurationName'])
        t=z
    types=t+8*m
    s=t+9*m+8
    if s+16>stop or not b.startswith(EMPTY,s):
        return
    groups=table_lists(b,s+16,stop,set(columns),kw)
    if not groups:
        return
    G['configurationTables']+=1
    G['configurationNamesOrdered']+=n
    G['configurationColumns']+=m
    G['tableFeatureNames']+=len(groups[1][2])
    G['tableColumnNameRepeats']+=len(groups[0][2])
    G['tableFeatureIdReadBefore']+=sum(u32(b,q0-4)in kw[s0] for q0,_,_,s0,_ in groups[1][2])
    G['tableConfigNamesReverseControl']+=names[::-1]==names
    for j in SHIFT:
        G[f'shiftTableList:{j:+d}']+=bool(table_lists(b,s+16+j,stop,set(columns),kw))
        G[f'shiftedFeatureId:{j:+d}']+=sum(u32(b,q0+j)in kw[na] for _,q0,_,na,_ in groups[1][2])
    for d in (-1,1):
        G[f'columnCountControl:{d:+d}']+=b.startswith(EMPTY,t+9*(m+d)+8)
    seen=[]
    boxes={}
    for j,name in enumerate(columns):
        y=b[types+j]
        k=name.casefold()
        if k.startswith('$status@'):
            G['statusFieldType7']+=y==7
        if '@' in k and not k.startswith('$'):
            G['plainParameterType6']+=y==6
        if '@' in k:
            G['columnFeatureNameInKeywords']+=name.rsplit('@',1)[-1] in kw
        if book and f['sha']==BOOK_CONTROL:
            states,params,rows=book
            G['workbookParameterColumnName']+=k in params
            G['workbookStatusColumnName']+=k.startswith('$status@') and k[8:] in states
            data=rows.get(names[-1],{})
            if k in params and params[k] in data:
                original=float(Decimal(data[params[k]]))
                first=t+8*j
                value=struct.unpack_from('<d',b,first)[0]
                ok=struct.pack('<d',original)==b[first:first+8]
                G['workbookFinalNumericCompared']+=1
                G['workbookFinalNumericExact']+=ok
                G['workbookFinalNumericMetreControl']+=struct.pack('<d',original*.001)==b[first:first+8]
                for off in SHIFT:
                    G[f'workbookNumericShift:{off:+d}']+=struct.pack('<d',original)==b[first+off:first+off+8]
                if ok:
                    boxes[j]='workbookFinalLengthMillimetres'
                seen.append([j+1,ok])
    if book and f['sha']==BOOK_CONTROL:
        states,params,rows=book
        G['workbookConfigurationNamesOrdered']+=names==list(rows)
        for name in names:
            rr=rows.get(name,{})
            score=sum(struct.pack('<d',float(Decimal(rr[params[k.casefold()]])))==b[t+8*j:t+8*j+8]
                      for j,k in enumerate(columns) if k.casefold() in params and params[k.casefold()] in rr)
            G['workbookOtherConfigurationsWithAsManyNumericMatches']+=(name!=names[-1] and score>=len(boxes))
    for j in range(m):
        a0=t+8*j
        F.append([a0,a0+8,boxes.get(j,'configurationTableCellUnknown')])
    F.extend([[types,types+m,'configurationTableTypeBytesUnknown'],[types+m,s,'beforeTableListsUnknown'],
              [s,s+4,'configurationTableEmptyCString'],[s+4,s+16,'tableListPrefixUnknown']])
    for kind,(a0,e,L) in zip(('initial','features','repeated'),groups):
        F.append([a0,a0+2,'configurationTableListCount'])
        for x,y,z,_,_ in L:
            F.extend([[x,y,'checkedFeatureName' if kind=='features' else 'copiedColumnName'],
                      [y,z,'checkedFeatureId' if kind=='features' else 'configurationTableListWordUnknown']])
    assert F==sorted(F)
    return dict(declaration=a,end=F[-1][1],counts=[n,m,*[len(g[2]) for g in groups]],
                workbookNumericChecks=seen,fields=F)


def inspect(f,book,G):
    S={s['type']:s for s in f['streams']}
    d=S.get('Definition')
    if not d:
        return
    b=d['data']; c=f['version']; layer=d['id']
    try:
        p,n,_=font_table(b,b.index(MGR),c,[])
        q=b.index(BOM,p)
        fields=[]
        if not n:
            return
        environment(b,S.get('Header2',{}).get('data'),c,p,n,q,fields)
        candidates=[(a,z) for a,z,k in fields if k=='environmentName']
    except BAD:
        G['environmentListRejected']+=1
        return
    if len(candidates)!=n:
        G['environmentListRejected']+=1
        return
    G['environmentLists']+=1
    standard=typed_views(f)
    D=[s for s in f['streams'] if s['type']=='DisplayLists']
    root_at=b.find(ROOT)
    root=transform(b,root_at+16,len(b)) if root_at in (16,20) else None
    rr=[]
    for j,((a,z),stop) in enumerate(zip(candidates,[v[0] for v in candidates[1:]]+[q])):
        last=j+1==len(candidates)
        K='last' if last else 'earlier'
        frame=transform(b,z+13,stop)
        G[K+'FramesSeen']+=1
        if frame is None:
            G[K+'FrameRejected']+=1
            continue
        flag,g,_=frame
        G[K+'FrameTyped']+=1
        F=[]
        if not last:
            F.extend([[z+16,z+17,'rotationPresent'],[g-32,g-8,'translation3Metres'],
                      [g-8,g,'transformScale']])
            if flag:
                F.append([z+17,g-32,'rotation3x3'])
        secondary=read_settings(b,g,stop,c,last)
        if secondary is None:
            G[K+'SettingsRejected']+=1
            continue
        end,spans=secondary
        F.extend(spans)
        G[K+'SettingsTyped']+=1
        E0={}
        full=b[a:end]; sig=b[g:g+51]
        known=b[g+2:g+34]!=bytes(24)+struct.pack('<d',1.)
        strong=[]
        body=[]
        for s in D:
            x=s['data'].find(full)
            if x>=0:
                strong.append([s['id'],x])
            elif known and (x:=s['data'].find(sig))>=0:
                body.append([s['id'],x])
        G[K+'FullNamedDisplayCopies']+=bool(strong)
        G[K+'NonDefaultSettingsDisplayCopies']+=known and bool(strong or body)
        G[K+'SameRootFrame']+=bool(root and b[z+13:g]==b[root_at+16:root[1]])
        _,name=string(b,a)
        ts=standard[name]
        G[K+'SettingsNamedConfigView']+=bool(ts)
        G[K+'SettingsFrameNamedConfigView']+=any(t[1]==b[g+2:g+34] for t in ts)
        for off in SHIFT:
            G[f'{K}SettingsShift:{off:+d}']+=bool(read_settings(b,g+off,stop,c,last))
        tab=None
        rect=end+2
        if last and rect+len(RECT)<=stop and b.startswith(RECT,rect):
            t=rect+len(RECT)
            G['rectangleClassBeforeNext']+=1
            F.append([rect,t,'rectangleItemsDeclaration'])
            if b.startswith(TABLE,t):
                tab=parse_table(f,b,t,stop,book,G)
                if tab:
                    F.extend(tab['fields'])
                else:
                    G['configurationTableRejected']+=1
        G[K+'ExplicitEmptyCStrings']+=sum(k=='emptySettingsCString' for _,_,k in F)
        rr.append(dict(file=f['sha'],code=c,stream=layer,nameAt=a,nameEnd=z,previousTransformEnd=g,
                       last=last,bound=stop,settingsEnd=end,fullNamedDisplayCopies=strong,
                       partialDisplayCopies=body,configurationTable=tab,fields=sorted(F)))
    return rr


def main(root,maps,out,bookpath):
    book=workbook(bookpath) if bookpath else None
    counters=defaultdict(Counter)
    result=[]
    seen=set()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        r=inspect(f,book,counters[c])
        if r:
            result.extend(r)
    n=sum(counters.values(),Counter())
    result.sort(key=lambda r:(r['file'],r['nameAt']))
    out.write_text(json.dumps(dict(counts=n,byCode=counters,rows=result),sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(n,sort_keys=True))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('root','maps','out'):
        ap.add_argument(n,type=Path)
    ap.add_argument('--book',type=Path)
    a=ap.parse_args()
    main(a.root,a.maps,a.out,a.book)
