"""Read code-4400 display dimensions inside indexed Config-N features."""
from collections import Counter, defaultdict
from pathlib import Path
from bisect import bisect_left
import json
import math
import re
import struct
import sys


BAD=(AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error)
SHIFT=(-4,-2,2,4)
RELEASE=4400
MARK=b'\xff\xfe\xff'
CONFIG=re.compile(r'(?:Contents/)?Config-(\d+)$',re.I)
FOLDERS={'moSensorFolder_c','moDocsFolder_c','moDetailCabinet_c','moSurfaceBodyFolder_c',
         'moSolidBodyFolder_c','moEnvFolder_c','moEqnFolder_c','moMaterialFolder_c',
         'moRefPlane_c','moProcessBends_c','moOneBend_c'}
SECONDARY={'moFixedFaceInFlat_c','moOneBend_c','moProcessBends_c'}
LONG_DIMS={'ThreeDRadiusDim_c','ParallelPlaneDistanceDim_c','moScalerDim_c','AngleDim_c',
           'ThreeDdiameterDim_c','moNumberDim_c','moLimiterDim_c'}
PARAMS={'moLengthParameter_c','moScalerParameter_c','moAngleParameter_c','moIntegerParameter_c'}
DISPLAY_HANDLES={'moFeatureDimHandle_c','moSkDimHandleRadial_c','moSkDimHandleValG2_c',
                 'moSkDimHandleAngular_c','moSkDimHandleAngle_c'}


def u16(b,p):
    return struct.unpack_from('<H',b,p)[0]


def u32(b,p):
    return struct.unpack_from('<I',b,p)[0]


def f64(b,p):
    return struct.unpack_from('<d',b,p)[0]


def high(b,p):
    return p>=0 and p+2<=len(b) and 0x8000<u16(b,p)<0xffff


def add(out,a,z,k):
    if a<z:
        out.append([a,z,k])


def label_matches(v,labels):
    if not math.isfinite(v) or abs(v)<1e-12:
        return set()
    result=set()
    for val in labels:
        literal,bare,angle=NUMBER.fullmatch(val).groups()
        s=bare.replace(',','.')
        bound=.5*10**(-len(s.partition('.')[2]))+1e-10
        x=float(s)
        scales=(math.pi/180,) if angle else (.001,.0254,.01,1.)
        if abs(x)>1e-12 and any(abs(v-x*scale)<=bound*scale for scale in scales):
            result.add('angle' if angle else 'radius' if literal=='R' else
                       'diameter' if literal=='<MOD-DIAM>' else 'linear')
    return result


def dim_prefix(b,pa,prior,params):
    """Read a literal or short dimension followed by its parameter class."""
    opts=[]
    if pa in params:
        p,name=params[pa]
        owner=p-4
        if u32(b,owner) in (1,2,3):
            if owner in prior:
                a,k=prior[owner]
                opts.append((a,owner,p,pa,k,name))
            elif high(b,owner-2):
                opts.append((owner-2,owner,p,pa,'short',name))
    else:
        p=pa-2
        owner=pa-6
        if high(b,p) and u32(b,owner) in (1,2,3):
            if owner in prior:
                a,k=prior[owner]
                opts.append((a,owner,p,pa,k,'short'))
            elif high(b,owner-2):
                opts.append((owner-2,owner,p,pa,'short','short'))
    return opts[0] if len(opts)==1 else None


def displayed(b,start,end,hdecl,ddecl,views,*,shift_count=0,count_delta=0,shift_width=0):
    """Close the +370 settings form at a handle and the +57 form at the dimension."""
    opts=[]
    for hbody in (start-57+shift_width,):
        if hbody in hdecl:
            h,k=hdecl[hbody]
            if k!='moFeatureDimHandle_c':
                continue
        elif high(b,hbody-2):
            h=hbody-2
            k='short'
        else:
            continue
        if h<400:
            continue
        for n in range(33):
            p=h-370-4*n
            if p<2 or u32(b,p+151+shift_count)+count_delta!=n:
                continue
            if b[p:p+8]!=bytes(8) or b[p+16:p+20]!=b"\xff\xff\x00\x00":
                continue
            if p in ddecl:
                a,dk=ddecl[p]
            elif high(b,p-2):
                a,dk=p-2,'short'
            else:
                continue
            if a<end or p+155+4*n>h:
                continue
            vi=struct.unpack_from('<'+'I'*n,b,p+155)
            if n and (not views or not all(v in views for v in vi)):
                continue
            opts.append((a,p,p+151,p+155,p+155+4*n,h,hbody,k,dk,n))
    # Prefer an exact literal class over a short interpretation in its body.
    literal=[r for r in opts if r[7]!='short' or r[8]!='short']
    use=literal if literal else opts
    return use[0] if len(use)==1 else None


def views_in(b):
    try:
        p=b.index(VIEW)
        n=u16(b,p-2)
        if not 1<=n<=250:
            return set()
        r,q=annotation_group(b,p,RELEASE,n,30)
        nums={row[-1] for row in r}
        assert annotation_trailer(b,q,RELEASE,max(nums),n)[0]
        return nums
    except BAD:
        return set()



def favourite(b, z, stop, *, shift=0):
    # EXP-707 starts the matrix at +70 in later codes. This form uses +54.
    choices=[]
    for dx in (282,310):
        a=z+dx+shift
        if b.startswith(FAVORITE,a):
            p=a+len(FAVORITE)
            literal=True
        elif high(b,a):
            p=a+2
            literal=False
        else:
            continue
        x=p+8
        if x+190>stop or b[p:x]!=bytes(4)+b'\xff'*4 or b[x+54:x+126]!=IDENTITY:
            continue
        if b[x+20:x+28]!=b[x+36:x+44] or b[x+182:x+190]!=2*WIDE_EMPTY:
            continue
        choices.append((a,p,x,literal,dx))
    return choices[0] if len(choices)==1 else None


def copy_spans(out,a,z,copies,label):
    for at in copies:
        if a<=at and at+8<=z:
            add(out,a,at,label)
            add(out,at,at+8,'radiusValueCopy')
            a=at+8
    add(out,a,z,label)


def favourite_fields(out,bridge,info,copies):
    a,p,x,literal,_=info
    copy_spans(out,bridge,a,copies,'beforeFavouriteUnknown')
    add(out,a,p,'favouriteDeclaration' if literal else 'favouriteClassReferenceUnknown')
    add(out,p,x,'favouriteSentinelWordsUnknown')
    add(out,x,x+20,'favouriteBodyUnknown')
    add(out,x+20,x+28,'favouriteScalarCopyUnknown')
    add(out,x+28,x+36,'favouriteBodyUnknown')
    add(out,x+36,x+44,'favouriteScalarCopyUnknown')
    add(out,x+44,x+54,'favouriteBodyUnknown')
    add(out,x+54,x+126,'favouriteIdentityFrame')
    add(out,x+126,x+182,'favouriteBodyUnknown')
    add(out,x+182,x+190,'favouriteEmptyCStrings')


def check_stream(b,index,words):
    tag=pair_tag(b)
    nodes=sorted((a,z,i,n,index[i,n]) for a,z,i,n in candidates(b,tag) if (i,n) in index)
    lookup={n[0]:n for n in nodes}
    starts=[n[0] for n in nodes]
    decls=list(declarations(b,tag))
    dims={z:(a,k) for a,z,k,_ in decls if k in LONG_DIMS}
    params={z:(a,k) for a,z,k,_ in decls if k in PARAMS}
    handles={z:(a,k) for a,z,k,_ in decls if k in DISPLAY_HANDLES}
    settings={z:(a,k) for a,z,k,_ in decls if k.startswith('moDisplay') and k.endswith('Dim_c')}
    views=views_in(b)
    c=Counter()
    out,fieldsets,negatives=[],[],[]
    if views:
        c['checkedViewTables']+=1
    for j,(a,z,k,ok) in enumerate(decls):
        if ok and z in lookup and k in FOLDERS:
            c['indexedNextClass']+=1
            add(out,a,z,'featureDeclaration')
            if k=='moRefPlane_c' and b[a-4:a]==MARK+b'\0':
                add(out,a-4,a,'beforePlaneEmptyCString')
            if k=='moOneBend_c' and j and decls[j-1][1]==a and decls[j-1][2]=='moFixedFaceInFlat_c':
                add(out,decls[j-1][0],a,'flatFaceDeclaration')
                c['fixedFaceAndBend']+=1
    for pa,pz,pv,pn,typ in generic(b,tag,RELEASE):
        j=bisect_left(starts,pa)-1
        if j<0:
            continue
        owner=nodes[j]
        _,owner_end,_,owner_name,owner_class=owner
        stop=starts[j+1] if j+1<len(starts) else len(b)
        param=dim_prefix(b,pa,dims,params)
        if not param:
            continue
        a,mode,ptag,node,decl,pclass=param
        if a<owner_end:
            continue
        c['typedOrShortParameter']+=1
        retained=set()
        raw=words.get(pn+'@'+owner_name,())
        if raw:
            c['keywordLabelComparables']+=1
            retained=label_matches(f64(b,pv),raw)
            c['keywordLabelMatches']+=bool(retained)
            c['keywordShiftedMatches']+=sum(bool(label_matches(f64(b,pv+h),raw)) for h in SHIFT)
            if not retained:
                negatives.append([pa,pv,'sameOwnerRoundedLabel'])
            for n in (j-1,j+1):
                if 0<=n<len(nodes):
                    alternative=words.get(pn+'@'+nodes[n][3],())
                    if alternative:
                        c['adjacentFeatureLabelComparable']+=1
                        c['adjacentFeatureLabelMatch']+=bool(label_matches(f64(b,pv),alternative))
        w=displayed(b,a,owner_end,handles,settings,views)
        axes=strings(b,pv+113) if pv+129<=stop else None
        if axes and axes[-1]<=stop:
            c['fourCStrings']+=1
            for h in SHIFT:
                c['shiftedFourCStrings']+=bool(strings(b,pv+113+h))
        else:
            axes=None
        fav=favourite(b,axes[-1],stop) if axes else None
        if not w and not retained and not fav:
            continue
        if fav:
            c['oldFavouriteBodies']+=1
            c['oldFavouriteLiteral']+=fav[3]
            c['oldFavouriteShort']+=not fav[3]
            c['oldFavourite282']+=fav[4]==282
            c['oldFavourite310']+=fav[4]==310
            c['oldFavouriteShifted']+=sum(bool(favourite(b,axes[-1],stop,shift=h)) for h in SHIFT)
            x=fav[2]
            c['favCopiedF64Nonzero']+=bool(f64(b,x+20))
            c['favCopiedF64SameParam']+=bool(f64(b,x+20)) and b[x+20:x+28]==b[pv:pv+8]
        if w:
            aa,p,co,fr,ve,h,hbody,hh,dd,n=w
            c['displayAndHandle']+=1
            c['viewIds']+=n
            c['displayLiteral']+=dd!='short'
            c['handleLiteral']+=hh!='short'
            c['bothLiteral']+=dd!='short' and hh!='short'
            c['displayShort']+=dd=='short'
            c['shortHandle']+=hh=='short'
            for dz in SHIFT:
                c['shiftedHandleWidth']+=bool(displayed(b,a,owner_end,handles,settings,views,shift_width=dz))
                shifted_view=bool(displayed(b,a,owner_end,handles,settings,views,shift_count=dz))
                c['shiftedViewCount']+=shifted_view
                c['shiftedNonzeroViewCount']+=bool(n) and shifted_view
            for dz in (-1,1):
                c['alteredViewCount']+=bool(displayed(b,a,owner_end,handles,settings,views,count_delta=dz))
            add(out,aa,p,'displayClassReferenceUnknown' if dd=='short' else 'displayDeclaration')
            add(out,p,co,'displaySettingsUnknown')
            add(out,co,fr,'annotationViewCount')
            add(out,fr,ve,'annotationViewIds')
            add(out,ve,h,'displaySettingsUnknown')
            add(out,h,hbody,'handleClassReferenceUnknown' if hh=='short' else 'featureHandleDeclaration')
            add(out,hbody,a,'featureHandleBodyUnknown')
        add(out,a,mode,'dimensionClassReferenceUnknown' if decl=='short' else 'dimensionDeclaration')
        add(out,mode,ptag,'dimensionModeUnknown')
        add(out,ptag,node,'parameterClassReferenceUnknown' if pclass=='short' else 'parameterDeclaration')
        add(out,node,pz,'parameterName')
        add(out,pz,pv,'parameterHeaderUnknown')
        kind=next(iter(retained)) if len(retained)==1 else None
        add(out,pv,pv+8,('named'+kind.capitalize()+'Value') if kind else 'parameterScalarUnknown')
        if axes:
            add(out,pv+8,axes[0],'afterParameterUnknown')
            for x,y in zip(axes,axes[1:]):
                add(out,x,y,'parameterDisplayCString')
        modern_copy=[]
        if kind=='radius' and pv+437<=stop:
            c['radiusTripletComparable']+=1
            expected=(171,405,429)
            if all(b[pv+h:pv+h+8]==b[pv:pv+8] for h in expected):
                c['radiusTripletCopies']+=1
                c['radiusCopyShifted']+=sum(all(b[pv+h+d:pv+h+d+8]==b[pv:pv+8] for h in expected)
                                             for d in SHIFT)
                for h in expected:
                    modern_copy.append(pv+h)
            else:
                negatives.append([pa,pv,'radius171Triplet'])
            other=(277,511,535)
            if pv+other[-1]+8<=stop:
                c['radius277TripletComparable']+=1
                if all(b[pv+h:pv+h+8]==b[pv:pv+8] for h in other):
                    c['radius277Triplet']+=1
                    c['radius277TripletShifted']+=sum(
                        all(b[pv+h+d:pv+h+d+8]==b[pv:pv+8] for h in other) for d in SHIFT)
        if fav:
            favourite_fields(out,axes[-1],fav,modern_copy)
        for cp in modern_copy:
            if not fav or not axes[-1]<=cp<fav[0]:
                add(out,cp,cp+8,'radiusValueCopy')
        fieldsets.append([a,pa,pz,pv,stop,owner[0],owner_class,typ,decl,pclass,sorted(retained),
                          w,axes,modern_copy,fav])
    return c,out,fieldsets,negatives


def main(root,maps,out):
    counters=Counter()
    rows=[]
    negatives=[]
    seen=set()
    for f in inputs(root,maps):
        d=f['sha']
        if d in seen or f['version']!=RELEASE:
            continue
        seen.add(d)
        key=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if not key:
            continue
        index,words=keyword(key)
        counters['parts']+=1
        for s in f['streams']:
            if s['type']!='Config-N' or not CONFIG.fullmatch(s['name']):
                continue
            try:
                c,r,details,misses=check_stream(s['data'],index,words)
            except BAD:
                counters['rejectedConfigStreams']+=1
                continue
            counters['configStreams']+=1
            counters.update(c)
            if misses:
                negatives.append([d,s['id'],sorted(misses)])
            if r:
                rows.append([d,s['id'],details,sorted(r)])
    out.write_text(json.dumps(dict(counts=counters,rows=sorted(rows),negatives=sorted(negatives)),sort_keys=True,
                              separators=(',',':'))+'\n')
    print(json.dumps(counters,sort_keys=True))


if __name__=='__main__':
    e,root,maps,out=map(Path,sys.argv[1:])
    sys.path[:0]=[str(e/f'EXP{n}') for n in (170,183,191,195,203,234,237,250,271,336,458)]
    from arrays import inputs
    from annotation_views import A as VIEW, group as annotation_group, trailer as annotation_trailer
    from display_handle_repeats import declaration, strings
    from post_favourite_settings import IDENTITY, WIDE_EMPTY
    FAVORITE=declaration('moFavoriteHandle_c')
    from folder_boundaries import declarations
    from named_scalars import generic
    from names import pair_tag
    from parameters import NUMBER, candidates, keyword
    main(root,maps,out)
