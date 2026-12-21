import collections,json,sys
frames=json.load(open(sys.argv[1]))
c=collections.Counter()
for h,i,j,d,rows in frames:
 for r in rows:
  c[tuple(r[k] for k in ('axis','code','periodic','closed','clamped','interior','simple','degreeMultiplicity','uniform'))]+=1
print(json.dumps([[*k,v] for k,v in sorted(c.items())],separators=(',',':')))
