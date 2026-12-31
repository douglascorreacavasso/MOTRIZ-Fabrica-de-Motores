'use strict';
function slope({pixels,width,strength}){
 const n=pixels.length,normal=new Uint8Array(n*4);
 for(let i=0;i<n;i++){
  const x=i%width,l=x?i-1:i,r=x===width-1?i:i+1,u=i<width?i:i-width,d=i+width<n?i+width:i;
  const a=(pixels[l]-pixels[r])*strength/255,b=(pixels[d]-pixels[u])*strength/255;
  const f=127/Math.sqrt(1+a*a+b*b);
  normal[4*i]=Math.round(128+a*f);normal[4*i+1]=Math.round(128+b*f);
  normal[4*i+2]=Math.round(128+f);normal[4*i+3]=255;
 }
 return {normal};
}
function grain({pixels,width,base}){
 const n=pixels.length,rough=new Uint8Array(n*4);
 let sum=0;
 for(let i=0;i<n;i++){
  const x=i%width,l=x?i-1:i,r=x===width-1?i:i+1,u=i<width?i:i-width,d=i+width<n?i+width:i;
  const h=pixels[i],avg=(pixels[l]+pixels[r]+pixels[u]+pixels[d])*.25;
  const v=Math.min(255,Math.max(16,Math.round(base*255+(128-h)*.26+Math.abs(h-avg)*.7)));
  sum+=v;rough.fill(v,i*4,i*4+3);rough[i*4+3]=255;
 }
 return {rough,mean:sum/n};
}
function patina(d){
 const {normal}=slope(d),{rough,mean}=grain(d);
 let relief=0;
 for(let i=2;i<normal.length;i+=4)if(normal[i]<254)relief++;
 return {normal,rough,mean,relief};
}
function formation({allies}){
 const roles=new Set(allies.map(a=>a.role));
 const guards=allies.filter(a=>a.role===0).length;
 return {armor:guards>=2?3:0,power:roles.size>=3?4:0,types:roles.size};
}
function priority({self,foes}){
 let target=-1,score=Infinity;
 foes.forEach((e,i)=>{
  const dist=Math.abs(self.x-e.x)+Math.abs(self.y-e.y);
  const cost=dist*10+(e.role===0?-4:0)+e.hp/e.max*3-(self.role===3&&e.role===2?14:0);
  if(cost<score){target=i;score=cost}
 });
 return {target};
}
function banner(d){
 const {armor,power,types}=formation(d),{target}=priority(d);
 const foe=d.foes[target];
 const range=Math.abs(foe.x-d.self.x)+Math.abs(foe.y-d.self.y);
 const damage=Math.max(1,d.self.atk+power-d.defense-(foe.role===0?4:0));
 return {armor,power,types,target,range,damage};
}
if(typeof module==='object')module.exports={slope,grain,patina,formation,priority,banner};
