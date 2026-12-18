from pathlib import Path
import json,math,sys
from collections import Counter,defaultdict
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
rows=json.loads(Path(sys.argv[1]).read_text());P=Path(sys.argv[2])
for r in rows:
 if 'error' in r:
  continue
 f=P/(r['file']+':'+str(r['body'])+'.step')
 rd=STEPControl_Reader()
 if rd.ReadFile(str(f))!=IFSelect_RetDone or rd.TransferRoots()<1:
  r['error']='STEP read'
  continue
 sh=rd.OneShape()
 b=Bnd_Box()
 BRepBndLib.AddOptimal_s(sh,b,False,False)
 a=b.Get()
 r['occtDiagonal']=math.hypot(*(a[i+3]-a[i] for i in range(3)))/1000
print(json.dumps(rows,indent=2))
