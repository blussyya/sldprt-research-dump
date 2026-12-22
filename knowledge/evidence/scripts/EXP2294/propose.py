from pathlib import Path
import json,lzma,sys
R={(h,i,a,z):(l,r) for h,i,c,a,z,l,r,n,k in json.loads(Path(sys.argv[1]).read_bytes())['rows'] if k=='Config-N'}
rows=[]
proof=Path(sys.argv[2]); b=proof.read_bytes()
if proof.suffix=='.xz': b=lzma.decompress(b)
for h,i,c,a,z,std,hit,shifts,digest in json.loads(b)['rows']:
    if not(std and hit[0] and not shifts[0]):continue
    l,r=R[h,i,a,z]
    assert (l,r)==('style.fontData','dimensionStyleTail.firstF64Unknown')
    rows.append([h,i,a,a+1,'dimensionStylePrelude.definitionDraftingEnumLowByte','outside',a,z,l,r,digest])
assert len(rows)==len({(x[0],x[1],x[2]) for x in rows})==200
print(json.dumps(rows,separators=(',',':')))
