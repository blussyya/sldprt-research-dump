function syntheticControls(){
 const a=(x,y,z,w)=>[x*w,y*w,z*w,w].map(dyadic);
 const pts=[a(0,0,2,1),a(2,0,2,2),a(0,5,2,4),a(2,5,2,8)];
 assert.equal(rank(pts)[0],2);
 const axis=rank(pts)[1];
 assert(!nz(cross(axis,[0n,0n,1n])));
 const shifted=[...pts.slice(0,3),[...pts[3]]];
 shifted[3][2]+=1n;assert.equal(rank(shifted)[0],3);
 const alteredAxis=[0n,1n,0n];assert(nz(cross(axis,alteredAxis)));
 const P=[a(0,0,2,1),a(2,0,2,2),a(5,0,2,4)];
 assert.equal(rank(P)[0],1);assert.equal(rank([P[0],P[0]])[0],0);
}
syntheticControls();
