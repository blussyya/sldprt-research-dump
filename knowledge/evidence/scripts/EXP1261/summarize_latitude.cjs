'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const [resultDirectory,...names]=process.argv.slice(2);
const read=f=>JSON.parse(fs.readFileSync(path.join(resultDirectory,f),'utf8'));
const result=[];
for(const name of names){
    const v=read(name+'.json'),native=read(name+'-native.json');
    const mode=v.byMode.forwardLatitudeSineDirectPoles;
    assert.equal(v.sha,native.sha);
    assert.equal(native.uniqueChartSize,v.reference.uniqueChartAddresses);
    assert.equal(native.uniqueChartPositionsSHA256,mode.nativeUniqueChartSHA256);
    for(const [k,q] of Object.entries(native.orders)){
        if(q.rejected){assert(v.nativeOrders[k].rejected);continue;}
        assert.equal(q.positionSHA256,v.nativeOrders[k].variants.forwardLatitudeSineDirectPoles.sha);
    }
    result.push({label:name,sha:v.sha,schema:v.schema,grid:v.grid,ref:v.reference,sourceOnly:native,
        cacheAligned:Object.fromEntries(Object.entries(v.byMode).map(([k,m])=>[k,{
            matches:m.counts.matched,unique:m.counts.exactUniqueAddresses,
            changedAxes:m.counts.changedAxes,latitudeMisses:m.counts.byLatitude,
            southPole:m.counts.southPole,northPole:m.counts.northPole,exactFirstAzimuthMisses:m.counts.firstAzimuth,
            lastAzimuthMisses:m.counts.lastAzimuth,zeroSignOnlyRecords:m.counts.zeroSignOnlyRecords,
            maxComponentMetres:m.counts.maxComponentMetres,positionSHA256:m.positionsAtSavedAddressesSHA256}])),
        nativeOrder:v.nativeOrders,firstRemainingExample:mode.missedAddresses[0]??null});
}
console.log(JSON.stringify(result,null,2));
