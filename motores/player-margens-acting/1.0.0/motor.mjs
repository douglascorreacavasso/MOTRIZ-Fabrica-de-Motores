function affect({mood,stress}){
 const cheek=Math.max(0,mood),pain=Math.max(0,-mood);
 return {cheek,brow:6*pain-4*stress,arch:5*stress+2*cheek,smile:6*mood,squint:.28*cheek+.16*stress};
}
function viseme({sound,phase}){
 const pulse=Math.sin(Math.PI*phase);
 return {jaw:[0,0,9,4,6,2][sound]*pulse,round:[0,1,0,-4,7,2][sound]*pulse};
}
function acting(d){
 const face=affect(d),mouth=viseme(d);
 return {...face,...mouth,smile:face.smile*(1-mouth.jaw/20),chin:mouth.jaw*.55};
}
export function executar({dados:d}={}){
 try{
  if(!Number.isFinite(d.mood)||d.mood<-1||d.mood>1)throw Error();
  if(!Number.isFinite(d.stress)||d.stress<0||d.stress>1)throw Error();
  if(!Number.isInteger(d.sound)||d.sound<0||d.sound>5)throw Error();
  if(!Number.isFinite(d.phase)||d.phase<0||d.phase>1)throw Error();
  return acting(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
