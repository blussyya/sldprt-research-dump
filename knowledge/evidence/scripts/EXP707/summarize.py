"""Save compact verified display-tail offsets and tag witnesses."""
import json
from pathlib import Path
import sys


def load(path):
    return json.loads(path.read_text())


def main(full,repeats,literal):
    full,repeats,literal=map(load,(full,repeats,literal))
    by_literal={(d,i,t):r for d,i,c,t,a,r in literal['rows']}
    local=0
    out=[]
    for d,i,c,p,a,z,owner,q,end,t,x,strings,tag,copied,peer in repeats['rows']:
        support=by_literal.get((d,i,t),[])
        supported=bool(tag or support)
        local+=supported
        out.append([d,i,c,p,a,z,owner,q,end,t,x,strings,int(supported),copied,peer,support])
    return dict(tails=full['counts'],copies=repeats['counts'],literal=literal['counts'],
                witnessedClassTagCount=local, rows=out)


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
