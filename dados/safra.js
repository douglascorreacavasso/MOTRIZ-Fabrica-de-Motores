function rainfall({rain}){
 return {added:Math.round(rain*2)};
}
function soil({moisture}){
 return {held:Math.round(moisture*2)};
}
function irrigation(d){
 const water=Math.min(2,soil(d).held+rainfall(d).added);
 return {water,grows:water>0};
}
function ripening({stage}){
 return {steps:Math.round(stage*4)};
}
function dryHeat({heat}){
 return {loss:1+Math.round(heat)};
}
function season(d){
 return {...ripening(d),...dryHeat(d)};
}
if(typeof module==='object')module.exports={irrigation,season};
