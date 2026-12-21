from pathlib import Path
import sys
base=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
base=base.replace('old=json.load',inc+'\nboxes=[]\nBC=Counter()\nold=json.load',1)
s='    S,F0=matches(q[0]'
i=base.index(s)
base=base[:i]+'''    boxes.append([c['index'],list(boxcheck(q[0],c['surfaces'],tail,'firstT',BC)),
                  list(boxcheck(q[1],c['surfaces'],tail,'secondT',BC)),
                  list(boxcheck(rows[-1],c['surfaces'],tail,'lastChart',BC))])
'''+base[i:]
base+="\nprint(json.dumps({'scope':ids,'counts':dict(BC),'overlaps':boxes},separators=(',',':')))\n"
print(base,end='')
