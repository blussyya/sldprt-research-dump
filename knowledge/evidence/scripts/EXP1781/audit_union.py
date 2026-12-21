from hashlib import sha256
import json
from pathlib import Path
import sys

delta=Path(sys.argv[1]).read_bytes()
source=Path(sys.argv[2])
claims={tuple(r[:3]):r[3] for r in json.loads(delta)}
assert claims
base=source.read_text()
end="runpy.run_path(str(p),run_name='__main__')"
assert base.count(end)==1
base=base.replace(end,'''body=p.read_text()
needle="        used=checks(adds,b['bytes'])"
hook="""        extra=tori.pop(k,[])
        if extra:
            from bisect import bisect_left,bisect_right
            coarse_starts=[r[0] for r in rows]
            used_starts=[r[0] for r in adds]
            for aa,zz,label,n,layer in extra:
                assert n==1781 and layer=='plain'
                q=bisect_right(coarse_starts,aa)-1
                assert q>=0 and rows[q][0]<=aa<zz<=rows[q][1]
                slot,kind=rows[q][2:]
                assert slot in {'B_SURFACE.nurbs','B_SURFACE.data'} and kind=='p'
                j=bisect_left(used_starts,zz)-1
                assert j<0 or adds[j][1]<=aa
"""
assert body.count(needle)==1
body=body.replace(needle,hook+needle)
exec(compile(body,str(p),'exec'),{"__name__":"__main__", "tori":tori})
assert not tori''')
sys.argv=sys.argv[2:]
exec(compile(base,str(source),'exec'),{'tori':claims})
print(sha256(delta).hexdigest(),file=sys.stderr)
