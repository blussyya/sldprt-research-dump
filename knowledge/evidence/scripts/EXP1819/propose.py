import json
import sys

old=json.load(open(sys.argv[1]))
delta=[]
for h,s,i,sd,ed,rows,orders in old['frames']:
    spans=[[a,a+1,'localCIRCLE.sense.literal'+('Plus' if x==43 else 'Minus')+'Octet',1819,'plain']
           for _,a,x,_ in rows]
    assert all(x[0]<y[0] for x,y in zip(spans,spans[1:]))
    delta.append([h[:8],s,i,spans])
assert sum(len(row[-1]) for row in delta)==old['summary']['circles']
print(json.dumps(delta,separators=(',',':')))
