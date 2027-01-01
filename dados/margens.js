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
function attention({time,actor,stress}){
 const glance=Math.sin(time*1.27+actor*3);
 return {gaze:2+glance-5*stress*Math.max(0,-glance)**4,drop:stress*Math.max(0,-glance)*4,breath:2.4*Math.sin(time*(2+stress*.6)+actor*3)};
}
function impulse({elapsed,active,mood}){
 const t=Math.max(0,elapsed-(active?0:.38));
 const nod=Math.sin(Math.PI*Math.min(1,t/.93))**2;
 return {nod,lean:nod*(active?7:4*mood)};
}
function blocking(d){
 const a=attention(d),b=impulse(d);
 return {...a,...b,tilt:2*d.mood+b.nod*(d.active?3:-4)+a.breath*.3,y:a.breath+b.nod*3};
}
if(typeof module==='object')module.exports={affect,viseme,acting,attention,impulse,blocking};
