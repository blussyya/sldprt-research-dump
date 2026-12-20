"""Read guarded specialized SWIFT face reference candidates for local native replay."""
import base64
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
S=Path(sys.argv[1])
sys.path[:0]=[str(S/'EXP330'),str(S/'EXP302')]
from external_document_spans import declaration,EXTERNAL,read
from component_face_spans import FACE,has_face_prefix
endtag=declaration('moFromSktEntSurfIdRep_c')
fr=declaration('moFR_c')
pp=declaration('moSwiftPlaneGeom_c')
E=(AssertionError,IndexError,ValueError,UnicodeError,struct.error)
out=[]
for line in sys.stdin:
    h,c,streams=json.loads(line)
    for i,n,v in streams:
        mm=re.fullmatch(r'SWIFT/Config-?(\d+)-Schema(\d+)',n,re.I)
        if not mm:continue
        b=base64.b64decode(v)
        if pp not in b:continue
        for m in re.finditer(re.escape(FACE),b):
            p=m.end()
            if not has_face_prefix(b,m.start()) or not b.startswith(endtag+bytes(2)+fr+EXTERNAL,p+38):continue
            d=p+38+len(endtag)+2+len(fr)+len(EXTERNAL)
            try:en=read(b,d,c)[-2]
            except E:continue
            owner,stamp,word=struct.unpack_from('<III',b,en+12)
            if not owner or not stamp:continue
            out.append(dict(h=h,c=c,i=i,cfg=int(mm[1]),serial=int(mm[2]),schemaHash=hashlib.sha256(b).hexdigest(),
                    owner=owner,stamp=stamp,word=word,faceStart=m.start(),faceStop=p+38,ownerAt=en+12,wordAt=en+20,
                    shifted=[struct.unpack_from('<I',b,en+20+k)[0] for k in (-4,-2,2,4)]))
print(json.dumps(sorted(out,key=lambda x:(x['h'],x['i'],x['faceStart'])),separators=(',',':')))

