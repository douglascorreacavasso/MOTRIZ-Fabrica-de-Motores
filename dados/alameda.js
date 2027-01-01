function taps({supply}){
 return {water:Math.round(60*supply)};
}
function homes({housing}){
 return {beds:Math.round(60*housing)};
}
function settlement(d){
 return {capacity:Math.min(taps(d).water,homes(d).beds)};
}
function runoff({rain}){
 return {load:Math.round(60*rain)};
}
function gardens({green}){
 return {absorbed:Math.round(60*green)};
}
function drainage(d){
 return {excess:Math.max(0,runoff(d).load-gardens(d).absorbed)};
}
if(typeof module==='object')module.exports={settlement,drainage};
