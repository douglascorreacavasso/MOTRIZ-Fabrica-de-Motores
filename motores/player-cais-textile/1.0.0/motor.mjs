function twill({x,y}){
 const a=x*Math.PI/4,b=y*Math.PI/4;
 const over=((Math.floor(x/8)+Math.floor(y/8))%4)<2;
 const fiber=Math.sin((over?x:y)*Math.PI*.75);
 return {height:.5+.32*Math.cos(over?a:b)+.08*fiber+.065*Math.cos((a-b)*.25)};
}
function finishThread({h,left,right,up,down,base}){
 const x=left-right,y=up-down,k=127/Math.hypot(x,y,1);
 return {r:Math.round(128+k*x),g:Math.round(128+k*y),b:Math.round(128+k),
  rough:Math.round(255*Math.min(1,Math.max(0,base+.22*(.5-h)))),tone:Math.round(166+84*h)};
}
function textile({x,y,base}){
 const get=(i,j)=>twill({x:(x+i+32)%32,y:(y+j+32)%32}).height;
 return finishThread({base,h:get(0,0),left:get(-1,0),right:get(1,0),up:get(0,-1),down:get(0,1)});
}
export function executar({dados:d}={}){
 try{
  if(!["x", "y", "base"].every(k=>Number.isFinite(d[k])&&Math.abs(d[k])<=100000))throw Error();
  if(d.x<0||d.x>99999)throw Error();
  if(d.y<0||d.y>99999)throw Error();
  if(d.base<0||d.base>1)throw Error();
  return textile(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
