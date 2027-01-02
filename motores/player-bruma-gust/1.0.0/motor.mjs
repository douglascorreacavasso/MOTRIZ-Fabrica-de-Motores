function gust({wind}){
 return {g:12*(wind-.5)};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.wind)||d.wind<0||d.wind>1)throw Error();
  return gust(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
