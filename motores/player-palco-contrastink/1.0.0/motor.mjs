function contrastInk({rgb}){
 const lin=n=>n<=.04045?n/12.92:((n+.055)/1.055)**2.4;
 const y=[.2126,.7152,.0722].reduce((a,k,i)=>a+k*lin(((rgb>>(16-8*i))&255)/255),0);
 return {ink:y>.179?'#000000':'#ffffff',ratio:Math.floor(100*Math.max((y+.05)/.05,1.05/(y+.05)))/100};
}
export function executar({dados:d}={}){
 try{
  if(!["rgb"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(d.rgb<0||d.rgb>16777215)throw Error();
  if(['large','rgb','reduced'].some(k=>k in d&&!Number.isInteger(d[k])))throw Error();
  return contrastInk(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
