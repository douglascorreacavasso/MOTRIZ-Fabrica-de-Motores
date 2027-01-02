function drizzle({rain}){
 return {loss:1+2*rain};
}
function lining({cover}){
 return {saved:2*cover};
}
function exposure(d){
 return {cold:Math.max(0,drizzle(d).loss-lining(d).saved)};
}
function supply({stock}){
 return {n:Math.round(stock*16)};
}
function recipe({need}){
 return {n:Math.round(need*16)};
}
function craft(d){
 const a=supply(d).n,b=recipe(d).n;
 return {left:a<b?a:a-b,missing:Math.max(0,b-a)};
}
if(typeof module==='object')module.exports={exposure,craft};
