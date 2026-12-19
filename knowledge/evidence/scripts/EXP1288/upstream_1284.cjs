'use strict';
const fs=require('node:fs'),path=require('node:path');
const published=path.resolve(__dirname,'../EXP1284');
const prior=process.env.EXP1284_SCRIPTS?path.resolve(process.env.EXP1284_SCRIPTS):
    fs.existsSync(path.join(published,'native_selection.cjs'))?published:path.resolve(__dirname,'../helper-active-bodies');
module.exports={prior};
