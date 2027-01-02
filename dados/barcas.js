function waiting({queue}){
 return {n:Math.round(queue*100)};
}
function berths({seats}){
 return {n:Math.round(seats*12)};
}
function boarding(d){
 const q=waiting(d).n,boarded=Math.min(q,berths(d).n);
 return {boarded,left:q-boarded};
}
function tickets({sales}){
 return {value:Math.round(sales*48)};
}
function sailing({cost}){
 return {value:Math.round(cost*40)};
}
function margin(d){
 return {net:tickets(d).value-sailing(d).value};
}
if(typeof module==='object')module.exports={boarding,margin};
