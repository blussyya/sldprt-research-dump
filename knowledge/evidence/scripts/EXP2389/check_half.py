from fractions import Fraction as Q
from half import connected

def point(t):
    x=(1-t*t)/(1+t*t)
    y=-2*t/(1+t*t)
    e=Q(1,100000)
    return [(x-e,x+e),(y-e,y+e),(-1,1)]

def checked(s):
    return {'state':'strict witness','branchControls':[[-1,s]]}

A=[point(Q(1,3)),point(Q(2,3))]
assert connected(Q(1),Q(1),Q(1,4),Q(0),Q(1,2),A,[checked(1),checked(1)])['verdict']=='simple arc in one axial branch'
assert connected(Q(1),Q(1),Q(1,4),Q(0),Q(1,2),A,[checked(-1),checked(1)])['verdict']=='no chosen finite connection'
assert connected(Q(1),Q(3,4),Q(1,4),Q(0),Q(3,5),A,[checked(-1),checked(1)])['verdict']=='simple arc through one radical join'
