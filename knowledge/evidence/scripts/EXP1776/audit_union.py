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
        for aa,zz,label,n,layer in extra:
            assert n==1776 and layer=='plain'
            assert sum(x<=aa<zz<=y and slot in {'NURBS_SURF.bspline_vertices','NURBS_SURF.u_knot_mult','NURBS_SURF.v_knot_mult','NURBS_SURF.u_knots','NURBS_SURF.v_knots'} and kind=='p' for x,y,slot,kind in rows)==1
            assert all(zz<=x or y<=aa for x,y,_ in adds)
"""
assert body.count(needle)==1
body=body.replace(needle,hook+needle)
exec(compile(body,str(p),'exec'),{"__name__":"__main__", "tori":tori})
assert not tori''')
sys.argv=sys.argv[2:]
exec(compile(base,str(source),'exec'),{'tori':claims})
print(sha256(delta).hexdigest(),file=sys.stderr)
