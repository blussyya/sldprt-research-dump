"""Record digest witnesses for the two extracted streams read by the packet study."""
from hashlib import sha256
from pathlib import Path
import json
import sys

from check_cam_workpiece_packet import inputs


def main(root,maps,out):
    seen=set()
    rows=[]
    for part in inputs(root,maps):
        h=part['sha']
        if h in seen:
            continue
        seen.add(h)
        d={s['type']:s for s in part['streams']}
        m=d.get('GSSLMachineWorks')
        s=d.get('CMgrHdr2')
        if m is not None:
            rows.append([h,m['id'],sha256(m['data']).hexdigest(),
                         sha256(s['data']).hexdigest() if s else None])
    out.write_text(json.dumps(sorted(rows),separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
