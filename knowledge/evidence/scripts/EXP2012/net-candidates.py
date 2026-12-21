from collections import Counter
from pathlib import Path
from struct import unpack_from
import base64,json,lzma,re,sys

s=Path(sys.argv[1]);sys.path[:0]=[str(s/"EXP301"),str(s/"EXP191")]
from component_property_rows import COMPONENT,CURVATURE,ROW,prefix
C=Counter();out=[]
for line in sys.stdin:
    h,c,streams=json.loads(line)
    for i,n,text in streams:
        m=re.fullmatch(r"(?:Contents/)?Config-(\d+)",n,re.I)
        if not m:continue
        b=base64.b64decode(text)
        cfg=int(m[1]);C["ordinaryConfigStreams"]+=1
        at=b.find(COMPONENT)
        if at<0:continue
        p=at+len(COMPONENT)
        e=b.find(CURVATURE,p)
        if e<0 or p+7>e or b[p:p+3]!=bytes((2,0,0)):continue
        count=unpack_from("<I",b,p+3)[0]
        if not 2<=count<1024:continue
        R=[p+7+q.start()for q in re.finditer(ROW,b[p+7:e])if prefix(b,p+7+q.start(),e)]
        if len(R)!=count or R[0]!=p+7:continue
        for before,end in zip(R,R[1:]):
            a=end-40;z=end-8
            if a-16<=before or b[a+16:a+28]!=bytes(12) or unpack_from("<I",b,a+28)[0]!=1:
                continue
            tag,ctx,fr,doc,fid,stamp=unpack_from("<4H2I",b,a-16)
            if not(0x8000<=tag<0xffff and ctx==0 and 0x8000<=fr<0xffff and 0<doc<0x7fff and
                   0<fid<0x10000 and 700000000<=stamp<=2200000000):
                continue
            atom,face=unpack_from("<II",b,z)
            if not(0<atom<0x10000 and 0<face<1000000):
                continue
            triples=[list(unpack_from("<3i",b,a+j))for j in (-4,-2,0,2,4)]
            near=[list(unpack_from("<3i",b,a+j))for j in (4,8,12)]
            out.append(dict(h=h,c=c,i=i,cfg=cfg,a=a,z=z,fid=fid,stamp=stamp,atom=atom,face=face,triples=triples,near=near))
            C["width32Candidate"]+=1
print(json.dumps(dict(counts=C,rows=sorted(out,key=lambda q:(q["h"],q["i"],q["a"]))),sort_keys=True,separators=(",",":")))
