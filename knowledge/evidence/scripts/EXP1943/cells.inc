const bridge=Buffer.alloc(8);
function adjacent(x,towardUp){
    if(x===0)return towardUp?Number.MIN_VALUE:-Number.MIN_VALUE;
    bridge.writeDoubleBE(x);
    let b=bridge.readBigUInt64BE();
    b+=((x>0)===towardUp)?1n:-1n;
    bridge.writeBigUInt64BE(b);
    const y=bridge.readDoubleBE();
    assert(Number.isFinite(y)&&(towardUp?x<y:y<x));
    return y;
}
function cell(x){
    const v=exact(x);
    const a=exact(adjacent(x,false))+v,b=exact(adjacent(x,true))+v;
    assert(a<=2n*v&&2n*v<=b);
    return [a,b];
}
const subtractInterval=(a,b)=>[a[0]-b[1],a[1]-b[0]];
function mul(a,b){
    const v=[a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]];
    return [v.reduce((x,y)=>x<y?x:y),v.reduce((x,y)=>x>y?x:y)];
}
function excludes(p,o,d){
    const r=p.map((q,i)=>subtractInterval(q,o[i]));
    const out=[[1,2],[2,0],[0,1]].map(([i,j])=>subtractInterval(mul(r[i],d[j]),mul(r[j],d[i])));
    return out.reduce((bits,[l,u],i)=>bits|((l>0n||u<0n)?1<<i:0),0);
}


const testP=[0,adjacent(1,false),0].map(cell),testQ=[1,adjacent(1,true),0].map(cell);
const testO=[0,1,0].map(cell),testD=[1,-0,0].map(cell);
assert.deepEqual([excludes(testP,testO,testD),excludes(testQ,testO,testD),excludes(testQ,testP,testD),
    excludes([1,adjacent(adjacent(1,true),true),0].map(cell),testO,testD),excludes([1,1,0].map(cell),testO,testD)],
    [0,0,4,4,0]);
