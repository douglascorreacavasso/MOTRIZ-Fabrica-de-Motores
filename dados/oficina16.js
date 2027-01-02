function release({busy}){
 return {ready:busy===0};
}
function vacancy({occupied}){
 return {free:occupied===0};
}
function transfer(d){
 const {ready}=release(d),{free}=vacancy(d);
 return {move:ready&&free,blocked:ready&&!free};
}
function windowSize({deadline}){
 return {ticks:Math.max(1,Math.round(deadline*60))};
}
function batch({quota}){
 return {count:Math.max(1,Math.round(quota*10))};
}
function tempo(d){
 return {interval:windowSize(d).ticks/batch(d).count};
}
if(typeof module==='object')module.exports={transfer,tempo};
