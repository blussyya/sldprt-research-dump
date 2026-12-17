"""Write counts and a native-axis witness index without sketch coordinates."""
import json
from pathlib import Path
import sys


def main(tags,prefix,receivers,geometry,names):
    src=[json.loads(p.read_text()) for p in (tags,prefix,receivers,geometry,names)]
    counts={k:v['counts'] for k,v in zip(('tags','prefix','receivers','geometry','names'),src)}
    rows=[]
    for d,i,c,a,start,k,p,end,j,pose,exact,shadow,control in src[3]['rows']:
        matches=[[kind,stage,sorted([[f,body,t] for f,body,t,*_ in group])]
                 for kind,stage,group in exact]
        rows.append([d,i,c,a,start,k,p,end,j,pose,matches,bool(shadow),bool(control)])
    return {'counts':counts,'rows':rows}


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
