function side({bank}){
 return {v:36*(bank-.5)};
}
function gust({wind}){
 return {g:12*(wind-.5)};
}
function drift(d){
 return {vx:side(d).v+gust(d).g};
}
function elevator({pitch}){
 return {v:24*(pitch-.5)};
}
function bankLoss({tilt}){
 return {drop:2*tilt*tilt};
}
function climb(d){
 return {vy:elevator(d).v-bankLoss(d).drop};
}
if(typeof module==='object')module.exports={drift,climb};
