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
from OCP.TopExp import TopExp_Explorer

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
