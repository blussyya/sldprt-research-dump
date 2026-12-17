from pathlib import Path
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepBndLib import BRepBndLib
from OCP.GProp import GProp_GProps
from OCP.Bnd import Bnd_Box
from OCP.TopAbs import TopAbs_SOLID,TopAbs_FACE,TopAbs_VERTEX
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from collections import Counter
from OCP.TopExp import TopExp_Explorer
import math,json,sys

def read(path):
    rd=STEPControl_Reader()
    if rd.ReadFile(str(path))!=IFSelect_RetDone or rd.TransferRoots()<1:
        return None
    shape=rd.OneShape()
    if shape.IsNull():
        return None
    V=GProp_GProps()
    A=GProp_GProps()
    BRepGProp.VolumeProperties_s(shape,V)
    BRepGProp.SurfaceProperties_s(shape,A)
    b=Bnd_Box()
    BRepBndLib.AddOptimal_s(shape,b,False,False)
    def count(t):
        n=0
        it=TopExp_Explorer(shape,t)
        while it.More():
            it.Next()
            n+=1
        return n
    def vec(p):
        return p.X(),p.Y(),p.Z()
    faces=[]
    it=TopExp_Explorer(shape,TopAbs_FACE)
    while it.More():
        f=TopoDS.Face_s(it.Current())
        g=GProp_GProps()
        BRepGProp.SurfaceProperties_s(f,g)
        faces.append((int(BRepAdaptor_Surface(f).GetType()),g.Mass(),vec(g.CentreOfMass())))
        it.Next()
    vertices=set()
    it=TopExp_Explorer(shape,TopAbs_VERTEX)
    while it.More():
        p=BRep_Tool.Pnt_s(TopoDS.Vertex_s(it.Current()))
        vertices.add(vec(p))
        it.Next()
    return dict(solids=count(TopAbs_SOLID),faces=len(faces),valid=BRepCheck_Analyzer(shape).IsValid(),
                volume=V.Mass(),area=A.Mass(),bbox=b.Get(), faceProperties=faces,vertexCoordinates=sorted(vertices))

def compare(gold,generated):
    left=read(gold)
    if not generated.is_file():
        return dict(leftFound=left is not None,rightFound=False)
    right=read(generated)
    if left is None or right is None:
        return dict(leftFound=left is not None,rightFound=right is not None)
    def join(A,B,available,distance):
        B=list(B)
        stats=[]
        for a in A:
            opts=[(distance(a,b),i) for i,b in enumerate(B) if available(a,b)]
            if not opts:
                continue
            n,i=min(opts)
            stats.append(n)
            B.pop(i)
        return stats
    V0,V1=left['vertexCoordinates'],right['vertexCoordinates']
    points=join(V0,V1,lambda a,b: True,math.dist)
    F0,F1=left['faceProperties'],right['faceProperties']
    face=join(F0,F1,lambda a,b:a[0]==b[0],
              lambda a,b:(math.dist(a[2],b[2]),abs(a[1]-b[1])/max(abs(a[1]),1e-12)))
    return dict(leftFaces=left['faces'],rightFaces=right['faces'],
                vertexCounts=[len(V0),len(V1)],vertexWithin10nm=sum(x<=1e-5 for x in points),
                maxVertexErrorMm=max(points,default=None),surfaceTypesAgree=Counter(x[0] for x in F0)==Counter(x[0] for x in F1),
                faceCentresWithin10nm=sum(d<=1e-5 for d,_ in face),maxFaceCentreMm=max((d for d,_ in face),default=None),
                maxFaceRelativeAreaError=max((r for _,r in face),default=None),
                leftSolids=left['solids'],rightSolids=right['solids'],leftValid=left['valid'],rightValid=right['valid'],
                volumeErrorRelative=abs(left['volume']-right['volume'])/max(abs(left['volume']),1e-12),
                areaErrorRelative=abs(left['area']-right['area'])/max(abs(left['area']),1e-12),
                maxBBoxErrorMm=max(abs(x-y) for x,y in zip(left['bbox'],right['bbox'])))

if __name__=='__main__':
    gold,out=map(Path,sys.argv[1:3])
    report={}
    for file in sorted(gold.glob('*.step')):
        report[file.stem]=compare(file,out/file.name)
    print(json.dumps(report,indent=2,sort_keys=True))
