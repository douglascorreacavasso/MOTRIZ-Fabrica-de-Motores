function spectrum({rgb}){
 const l=rgb.map(([r,g,b])=>Math.round(.2126*r+.7152*g+.0722*b)).sort((a,b)=>a-b);
 const q=x=>l[Math.floor((l.length-1)*x)];
 return {low:q(.08),mid:q(.5),high:q(.92),clipped:l.filter(x=>x<5||x>250).length/l.length};
}
function textureField({rgb,width}){
 let energy=0,count=0;
 for(let i=0;i<rgb.length;i++){
  for(const j of [i%width?i-1:-1,i-width]){
   if(j<0)continue;
   const a=rgb[i],b=rgb[j];
   energy+=Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);count++;
  }
 }
 return {detail:Math.round(energy/Math.max(1,count)/Math.sqrt(3))};
}
function prism(d){
 const {low,mid,high,clipped}=spectrum(d),{detail}=textureField(d);
 const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
 const gain=clamp(1+(108-mid)/900,.94,1.09);
 const contrast=clamp(1+(198-high+low)/850-clipped*.15,.94,1.12);
 return {low,mid,high,clipped,detail,gain,contrast,halo:clamp(1-detail/110,.35,.86),stroke:mid<105?'#d3fff9':'#142334'};
}
export function executar({dados:d}={}){
 try{
  if(!Array.isArray(d.rgb)||!d.rgb.length||d.rgb.length>65536||!d.rgb.every(v=>Array.isArray(v)&&v.length===3&&v.every(n=>Number.isFinite(n)&&n>=0&&n<=255)))throw Error();
  if(!Number.isInteger(d.width)||d.width<1||d.rgb.length%d.width)throw Error();
  return prism(d);
 }catch{return {erro:'Verifique dados, coordenadas, limites e listas do contrato.'}}
}
