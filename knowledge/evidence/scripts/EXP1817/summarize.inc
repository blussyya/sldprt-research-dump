assert set(rounding_rows)==set(captures)
out0=[]
for h in sorted({h for h,_ in captures}):
    gap=between(captures[h,1520][0],captures[h,1512][0])
    rad={}
    for fin in (1520,1512):
        distances,inside=rounding_rows[h,fin]
        rad[fin]=(bracket(max(distances))[1],inside)
    old=bracket(gap)
    shift=rad[1520][0]+rad[1512][0]
    assert 0<shift<old[0]
    out0.append(dict(file=h,edge=1249,nominalGap24=old,traceMoveUpper24={k:v[0] for k,v in rad.items()},
                     nominalEndpointCellsWhollyInsideSpan={k:v[1] for k,v in rad.items()},
                     minimumGapLower24=old[0]-shift))
print(json.dumps(dict(unitMetres='1e-24',rows=out0),sort_keys=True,separators=(',',':')))
