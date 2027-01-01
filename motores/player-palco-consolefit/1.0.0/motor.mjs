function touchSize({width,height,large}){
 const compact=width<620||height<510;
 return {compact,size:(compact?44:48)+large*4};
}
function contrastInk({rgb}){
 const lin=n=>n<=.04045?n/12.92:((n+.055)/1.055)**2.4;
 const y=[.2126,.7152,.0722].reduce((a,k,i)=>a+k*lin(((rgb>>(16-8*i))&255)/255),0);
 return {ink:y>.179?'#000000':'#ffffff',ratio:Math.floor(100*Math.max((y+.05)/.05,1.05/(y+.05)))/100};
}
function consoleFit(d){
 const {compact,size}=touchSize(d);
 return {...contrastInk(d),compact,size,gap:compact?6:10,columns:Math.max(1,Math.floor((d.width-24)/(size+68)))};
}
export function executar({dados:d}={}){
 try{
  if(!["width", "height", "large", "rgb"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=16777215))throw Error();
  if(d.width<0||d.width>50000)throw Error();
  if(d.height<0||d.height>50000)throw Error();
  if(d.large<0||d.large>1)throw Error();
  if(d.rgb<0||d.rgb>16777215)throw Error();
  if(['large','rgb','reduced'].some(k=>k in d&&!Number.isInteger(d[k])))throw Error();
  return consoleFit(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
