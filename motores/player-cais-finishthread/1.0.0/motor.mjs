function finishThread({h,left,right,up,down,base}){
 const x=left-right,y=up-down,k=127/Math.hypot(x,y,1);
 return {r:Math.round(128+k*x),g:Math.round(128+k*y),b:Math.round(128+k),
  rough:Math.round(255*Math.min(1,Math.max(0,base+.22*(.5-h)))),tone:Math.round(166+84*h)};
}
export function executar({dados:d}={}){
 try{
  if(!["h", "left", "right", "up", "down", "base"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.h<0||d.h>1)throw Error();
  if(d.left<0||d.left>1)throw Error();
  if(d.right<0||d.right>1)throw Error();
  if(d.up<0||d.up>1)throw Error();
  if(d.down<0||d.down>1)throw Error();
  if(d.base<0||d.base>1)throw Error();
  return finishThread(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
