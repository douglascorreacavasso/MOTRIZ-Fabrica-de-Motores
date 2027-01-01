function ward({cover}){
 return {factor:1-.5*cover};
}
function forceScale({power}){
 return {raw:power*20};
}
function clash(d){
 return {damage:Math.round(ward(d).factor*forceScale(d).raw)};
}
function harvest({workers}){
 return {income:workers*8};
}
function supply({stock}){
 return {available:stock*200};
}
function reserve(d){
 return {total:Math.min(200,Math.round(supply(d).available+harvest(d).income))};
}
if(typeof module==='object')module.exports={clash,reserve};
