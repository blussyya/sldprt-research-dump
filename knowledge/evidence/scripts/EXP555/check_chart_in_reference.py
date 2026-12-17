"""EXP-555. Compare the saved chart to edges joining cylindrical STEP faces."""
import json
import sys
from pathlib import Path
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.IFSelect import IFSelect_RetDone
from OCP.gp import gp_Pnt
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
from OCP.TopExp import TopExp
from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
from OCP.TopoDS import TopoDS

step, points = map(Path,sys.argv[1:])
r = STEPControl_Reader()
assert r.ReadFile(str(step)) == IFSelect_RetDone and r.TransferRoots() > 0
m = TopTools_IndexedDataMapOfShapeListOfShape()
TopExp.MapShapesAndAncestors_s(r.OneShape(),TopAbs_EDGE,TopAbs_FACE,m)
chart = [tuple(a*1000 for a in p) for p in json.loads(points.read_text())['points']]
matches = [[] for p in chart]
edge_count = 0
for i in range(1,m.Extent()+1):
    if [int(BRepAdaptor_Surface(TopoDS.Face_s(f)).GetType()) for f in m.FindFromIndex(i)] != [1,1]:
        continue
    edge_count += 1
    edge = TopoDS.Edge_s(m.FindKey(i))
    for j,p in enumerate(chart):
        q = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex(),edge)
        q.Perform()
        if q.IsDone():
            matches[j].append((q.Value(),i))
nearest = [min(row) for row in matches]
print(json.dumps(dict(chartPoints=len(chart), candidateEdges=edge_count,
                      matchedEdges=len(set(edge for _,edge in nearest)),
                      chartPointsWithinMicrometre=sum(distance<=.001 for distance,_ in nearest),
                      maxNearestMillimetres=max(distance for distance,_ in nearest)),
                 sort_keys=True, indent=2))
