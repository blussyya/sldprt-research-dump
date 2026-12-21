"""Find the counted DeleteFace declaration in ordinary RF streams."""
import base64, collections, hashlib, json, re, struct, sys

needle = bytes.fromhex('ffff01000f00') + b'moDelFaceData_c'
seen = collections.Counter()
found = []
files = set()
for line in sys.stdin:
    h, c, streams = json.loads(line)
    files.add(h)
    for i, name, data in streams:
        b = base64.b64decode(data)
        cfg = int(name.rsplit('-',2)[1])
        seen[c] += 1
        for m in re.finditer(re.escape(needle), b):
            p = m.start()
            q = p + len(needle)
            guarded = b[q:q+6] == b'\1\0\0\0\1\0' and b[q+12:q+19] == bytes.fromhex('02000000400000')
            pair = guarded and b[q+19:q+23] == b[q+23:q+27]
            found.append(dict(h=h,code=c,stream=i,cfg=cfg,start=p,data=q,rfDigest=hashlib.sha256(b).hexdigest(),
                              prefix=guarded,repeatedPair=pair))
print(json.dumps(dict(files=len(files),streams=dict(sorted(seen.items())),rows=sorted(found,key=lambda r:(r['h'],r['stream'],r['start']))),sort_keys=True,separators=(',',':')))
