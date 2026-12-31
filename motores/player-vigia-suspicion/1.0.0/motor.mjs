function suspicion({alert,visible,heard,hidden,close}){
 const value=close?100:alert+(visible&&!hidden?54:heard?16:-24);
 return {alert:Math.min(100,Math.max(0,value)),caught:value>=100};
}
export function executar({dados:d}={}){
 try{
  const w=d.map[0].length;
  if(!Array.isArray(d.map)||d.map.length>48||w<2||w>48||!d.map.every(s=>typeof s==='string'&&s.length===w))throw Error();
  const cell=i=>Number.isInteger(i)&&i>=0&&i<w*d.map.length&&d.map[Math.floor(i/w)][i%w]!=='#';
  const num=x=>Number.isFinite(x)&&x>=0&&x<=100;
  if(!cell(d.from)||!cell(d.to))throw Error();
  if(!num(d.alert)||typeof d.hidden!=='boolean')throw Error();
  if(![d.visible,d.heard,d.close].every(v=>typeof v==='boolean'))throw Error();
  return suspicion(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
