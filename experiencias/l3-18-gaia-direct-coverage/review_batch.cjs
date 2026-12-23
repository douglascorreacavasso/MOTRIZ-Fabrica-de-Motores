"use strict";
const fs=require("node:fs"),{review}=require("./gaia_review_v3.cjs");
try {
const input=fs.readFileSync(0,"utf8");if(Buffer.byteLength(input)>200000)throw Error("input budget");
const p=JSON.parse(input);if(!Array.isArray(p)||p.length>12)throw Error("batch size");
console.log(JSON.stringify(p.map(x=>review(x,process.env.GAIA_CHILD_DIR))));
}catch(e){console.log(JSON.stringify({state:"abstain",reason:e.message}));process.exitCode=2;}
