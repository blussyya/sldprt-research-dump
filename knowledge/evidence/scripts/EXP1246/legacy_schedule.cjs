'use strict';
const assert=require('node:assert/strict');

function seeds(U,V) {
    assert(Number.isInteger(U) && Number.isInteger(V) && U===2*V && V>=12);
    const mid=V+3;
    const uv=(u,v)=>[v===0||v===V?-1:((u%U)+U)%U,v];
    const north=(u,v)=>[uv(u,v),uv(u+1,v+1),uv(u,v+1)];
    const side=(u,v)=>[uv(u,v),uv(u+1,v),uv(u+1,v+1)];
    const south=(u,v)=>[uv(u,v),uv(u-1,v),uv(u-1,v-1)];
    const turn=(u,v)=>[uv(u,v),uv(u-1,v-1),uv(u,v-1)];
    const top=u=>[uv(u,V-1),uv(u,V),uv(u-1,V-1)];
    const bottom=u=>[uv(u,0),uv(u,1),uv(u-1,1)];
    const lastCap=u=>[uv(u,V-1),uv(u+1,V-1),uv(u,V)];
    // These opening offsets are fitted on SW2011 C14. They are not stored geometric selectors.
    const reverse=[north(4,3),top(4),south(3,V-1),turn(1,V-3),bottom(mid+1),top(mid),
        turn(2,V-2),south(mid,V-1),top(mid-1),south(mid-2,V-1),south(mid-1,V-1)];
    for(const [u,start] of [[mid,V-2],[0,V-5]]) {
        for(let v=start;v>=2;v--) reverse.push(south(u,v));
        reverse.push(bottom(u));
    }
    for(let v=1;v<=V-5;v++) {
        if(v!==3) reverse.push(north(v+1,v));
        reverse.push(side(mid-1,v+1));
        if(v===1) reverse.push(top(3));
        reverse.push(north(mid+v,v));
        if(v<V-5) reverse.push(side(U-1,v+1));
        if(v===3) reverse.push(top(mid-2));
    }
    reverse.push(north(V-3,V-4),side(mid-1,V-3),north(U-1,V-4),north(0,V-3),
        north(V-2,V-3),side(mid-1,V-2),lastCap(V-1),lastCap(1),south(V,V-1),south(2,V-1));
    assert.equal(reverse.length,6*V-6);
    return reverse.reverse();
}
module.exports={seeds};
