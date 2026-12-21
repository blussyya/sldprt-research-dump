from pathlib import Path
import json,sys
D=Path(sys.argv[1])
p=json.loads((D/'original.json').read_bytes())
assert len(p['rows'])==1
h,i,c,a,z,x,y,k,proof=p['rows'][0]
assert a<=x<y<=z and y-x==18 and proof==[[79,True],0,0,True,[]]
assert json.loads((D/'net.json').read_bytes())['literalHits']['0'][k]>0
print(json.dumps([[h[:8],i,None,[[x,y,'planeReference.literalClass',2143,'outside']]]],separators=(',',':')))
