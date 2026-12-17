"""EXP-256. Check the point and placement at the root of the Origin sketch."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/'EXP250'),str(BASE/'EXP225')]
from folder_boundaries import inputs, features_tag, declarations, u16, u32
from placements import pose, planes, close, declare

SK=declare('sgSketch')
REF=declare('moCompRefPlane_c')
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)


def point(b,p,code):
    assert u16(b,p)==1
    q=p+4
    # The attribute block has a null external object.
    assert u16(b,q+45)==0
    at=q+10+35+2+(19 if code<11000 else 27)+2
    x,y=struct.unpack_from('<dd',b,at)
    assert x==y==0.0
    assert u16(b,at+18)==0          # use count
    assert b[at+20:at+26]==bytes(6) # two handles and arc-center count
    assert struct.unpack_from('<i',b,at+26)[0]==-2
    return at,u32(b,q+6)


def footer(b,q,code,stop):
    width=20 if code<12000 else 24
    z=q+width
    if z>stop:
        return None
    s,t,k=struct.unpack_from('<iII',b,q)
    if (s,t)!=(-7,0) or not 0<k<4096:
        return None
    if b[q+12:z]!=bytes(z-q-12):
        return None
    return z,k


def main(root,maps,folder_path,out):
    raw=gzip.decompress(folder_path.read_bytes())
    scope={(d,i):(code,a,p,e,x,z) for d,i,code,k,n,a,p,e,x,mid,z,_ in json.loads(raw)
           if k=='moOriginProfileFeature_c'}
    counts=Counter()
    widths=Counter()
    rows=[]
    failed=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        lw={}
        for w in f['streams']:
            if w['type']=='Config-N-LWDATA':
                try:
                    lw[w['name'].rsplit('-',1)[0].lower()]=planes(w,code)
                except (AssertionError, ValueError, IndexError, struct.error):
                    pass
        for s in f['streams']:
            if (d,s['id']) not in scope:
                continue
            i=s['id']
            _,a,p,e,x,z=scope[d,i]
            b=s['data']
            assert b.startswith(SK,z)
            start=z+len(SK)
            counts['sketches']+=1
            try:
                xy,slot=point(b,start,code)
            except (AssertionError, ValueError, IndexError, struct.error):
                counts['pointNotRead']+=1
                continue
            counts['singlePointAtOrigin']+=1
            counts['pointWithIdOne']+=slot==1
            r=[(t,w,c) for t,w,c,v in declarations(b,features_tag(b)) if z<t<z+2600]
            next_named=next((o for o,w,c in r if u16(b,w)==features_tag(b)),len(b))
            owner=next((t for t,w,c in r if c=='moCompRefPlane_c' and t<next_named),None)
            stop=min(next_named,z+1200)
            pp=lw.get(s['name'].rsplit('-',1)[0].lower(),{})
            if owner is not None:
                candidates=[(owner,owner+len(REF)+2)]
            else:
                candidates=[(n-4,n) for n in range(start+430,min(stop,start+755))
                            if b[n:n+4]==b'\x02\x00\x00\x00'
                            and u16(b,n-2)>=0x8000 and u16(b,n-4)>=0x8000]
            opts=[]
            for a0,a1 in candidates:
                try:
                    p0,ident,_,which,flag,rotation,v,_,end,new=pose(b,a1,code)
                    got=footer(b,end,code,stop)
                    if not got:
                        continue
                    if a1==a0+4 and (ident not in pp or not close(rotation,pp[ident][2])):
                        continue
                    opts.append((a0,a1,ident,flag,new,end,*got,rotation,v))
                except (IndexError, ValueError, AssertionError, struct.error):
                    continue
            if len(opts)!=1:
                counts['positionOrFooterUnresolved']+=1
                failed.append([d[:8],i,code,z,start,owner,next_named,len(opts)])
                continue
            k0,b0,ident,flag,word,end,after,k,rot,v=opts[0]
            widths[code,after-end]+=1
            counts['placementsWithFooter']+=1
            counts['componentReferenceOnly']+=owner is None
            counts['footerEndAtNextNamedDeclaration']+=after==next_named
            counts['footerEndTwoBeforeNextNamedDeclaration']+=after+2==next_named
            counts['footerType.'+str(k)]+=1
            counts['poseEndWord.'+str(word)]+=1
            counts['matchedPlaneAvailable']+=ident in pp
            counts['matchedPlaneIdentity']+=rot==I
            counts['matchedPlaneZeroTranslation']+=all(c==0 for c in v)
            counts['matchedPlaneRotationAndOrigin']+=ident in pp and close(pp[ident][2],rot) and close(pp[ident][3],v)
            rows.append([d,i,code,a,z,start,xy,k0,b0,end,after,k,ident,flag,owner is None])
    data=json.dumps(rows,separators=(',',':')).encode()
    out.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=counts,widths=[[*k,v] for k,v in sorted(widths.items())],
                          failures=failed,rangesSHA256=hashlib.sha256(data).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
