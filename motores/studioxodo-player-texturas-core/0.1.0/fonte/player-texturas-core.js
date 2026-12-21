// Vendored douglascorreacavasso/PLAYER---criar-jogos/PROGRAMA_V1/web/texturas_core.js; blob 29579f5c401fc53954aa185a365a9ec05698e39d
'use strict';
(function(G){
const kinds=['stone','brick','wood','metal','concrete','tile','fabric'], levels=[0,256,512,1024,1024,2048,2048,4096,4096,8192];
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), mix=(a,b,t)=>a+(b-a)*t, mod=(x,n)=>(x%n+n)%n, smooth=t=>t*t*(3-2*t);

const brushes={paint:1,raise:4,crack:4,rust:6,wet:6,dust:6,moss:7};
function normalizeBrush(o){if(!o||!Object.prototype.hasOwnProperty.call(brushes,o.kind)||![o.u,o.v,o.radius,o.strength,o.hardness].every(Number.isFinite))return null;
return {kind:o.kind,u:clamp(o.u),v:clamp(o.v),radius:clamp(o.radius,.01,.35),strength:clamp(o.strength),hardness:clamp(o.hardness),color:typeof o.color==='string'&&/^#[0-9a-f]{6}$/i.test(o.color)?o.color:'#ffffff'};}
function strokes(o){return Array.isArray(o)?o.slice(0,128).map(normalizeBrush).filter(Boolean):[];}
function stamp(p,o){const b=normalizeBrush(o);if(!b||p.level<brushes[b.kind])throw Error('Pincel indisponível ou inválido');if((p.strokes||[]).length>=128)throw Error('Limite de 128 marcas por receita');return normalize({...p,strokes:[...(p.strokes||[]),b]});}
function strokePath(p,points,settings){
 const base=normalize(p);if(!Array.isArray(points)||!points.length||points.length>8192)throw Error('Traçado inválido');
 const brush=normalizeBrush({...settings,u:0,v:0});if(!brush||base.level<brushes[brush.kind])throw Error('Pincel indisponível ou inválido');
 if(points.some(q=>!Array.isArray(q)||q.length!==2||!q.every(Number.isFinite)))throw Error('Ponto inválido');
 const path=points.map(q=>q.map(x=>clamp(x))),marks=[];const step=Math.max(.005,brush.radius*.45),room=128-base.strokes.length;
 if(room<=0)throw Error('Limite de 128 marcas por receita');
 function mark(q){if(marks.length>=room)return false;marks.push({...brush,u:q[0],v:q[1]});return true;}
 mark(path[0]);let carry=0,limited=false;
 outer:for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy);if(!len)continue;
 let d=step-carry;for(;d<=len+1e-10;d+=step){if(!mark([a[0]+dx*Math.min(1,d/len),a[1]+dy*Math.min(1,d/len)])){limited=true;break outer;}}carry=Math.max(0,len-(d-step));}
 const end=path[path.length-1],last=marks[marks.length-1];if(!limited&&Math.hypot(end[0]-last.u,end[1]-last.v)>step*.5&&!mark(end))limited=true;
 return {recipe:normalize({...base,strokes:[...base.strokes,...marks]}),added:marks.length,limited};
}

function applyBrushes(p,u,v,s){if(!p.strokes?.length)return s;
for(const b of p.strokes){if(p.level<brushes[b.kind])continue;let dx=Math.abs(u-b.u),dy=Math.abs(v-b.v);dx=Math.min(dx,1-dx);dy=Math.min(dy,1-dy);const d=Math.hypot(dx,dy)/b.radius;if(d>=1)continue;const a=b.strength*(b.hardness>=.999?1:1-smooth(clamp((d-b.hardness)/(1-b.hardness))));
const tint=(c,t=a)=>{s.color=s.color.map((x,i)=>mix(x,c[i],t));};
switch(b.kind){
case 'paint':tint([1,3,5].map(i=>parseInt(b.color.slice(i,i+2),16)/255));break;
case 'raise':s.height=clamp(s.height+a*.25);break;
case 'crack':{const w=a*clamp(1-dx/(b.radius*.16));s.height=clamp(s.height-w*.35);tint([.08,.07,.06],w*.7);break;}
case 'rust':tint([.49,.19,.06]);s.metal=mix(s.metal,0,a);s.rough=mix(s.rough,.9,a);s.height=clamp(s.height+a*.06);break;
case 'wet':s.color=s.color.map(x=>x*(1-.35*a));s.rough=mix(s.rough,.12,a);break;
case 'dust':tint([.67,.61,.51]);s.rough=mix(s.rough,.94,a);s.metal=mix(s.metal,0,a);break;
case 'moss':tint([.15,.32,.08]);s.height=clamp(s.height+a*.12);s.rough=mix(s.rough,.87,a);s.metal=mix(s.metal,0,a);s.mask=Math.max(s.mask,a);break;
} }
s.ao=clamp(.55+.45*s.height);return s;}

function normalize(o={}){const n=(k,d,a,b)=>typeof o[k]==='number'&&Number.isFinite(o[k])?clamp(o[k],a,b):d;return {strokes:strokes(o.strokes),kind:kinds.includes(o.kind)?o.kind:'stone',level:Math.round(n('level',5,1,10)),seed:Math.round(n('seed',42,0,2147483647)),cols:Math.round(n('cols',6,2,24)),rows:2*Math.round(n('rows',8,2,24)/2),joint:n('joint',.045,.005,.15),irregular:n('irregular',.25,0,1),wear:n('wear',.2,0,1),moss:n('moss',.15,0,1),wet:n('wet',.1,0,1),rough:n('rough',.7,.04,1),metal:n('metal',o.kind==='metal'?1:0,0,1),color:typeof o.color==='string'&&/^#[0-9a-f]{6}$/i.test(o.color)?o.color:'#85796b'};}
function hash(x,y,s){let h=Math.imul(x,374761393)^Math.imul(y,668265263)^Math.imul(s,1274126177);h=Math.imul(h^(h>>>13),1274126177);return ((h^(h>>>16))>>>0)/4294967295;}
function noise(u,v,n,s){const x=u*n,y=v*n,i=Math.floor(x),j=Math.floor(y),a=smooth(x-i),b=smooth(y-j);const at=(x,y)=>hash(mod(x,n),mod(y,n),s);return mix(mix(at(i,j),at(i+1,j),a),mix(at(i,j+1),at(i+1,j+1),a),b);}
function sample(p,u,v){u=mod(u,1);v=mod(v,1);const n=noise(u,v,16,p.seed),fine=noise(u,v,64,p.seed+1),macro=noise(u,v,4,p.seed+2);let h=.5,shade=1,j=0;
if(['stone','brick','tile'].includes(p.kind)){let y=v*p.rows,x=u*p.cols+(p.kind==='tile'?0:(Math.floor(y)%2)*.5);if(p.kind==='stone'){x+=(noise(u,v,8,p.seed+3)-.5)*p.irregular*.45;y+=(noise(u,v,8,p.seed+4)-.5)*p.irregular*.35;}const a=x-Math.floor(x),b=y-Math.floor(y),edge=Math.min(a,1-a,b,1-b);j=1-smooth(clamp((edge-p.joint)/(p.joint+.04)));h=mix(.10,.72+(n-.5)*.16,1-j);shade=mix(.5,.88+.25*hash(mod(Math.floor(x),p.cols),mod(Math.floor(y),p.rows),p.seed),1-j);}
else if(p.kind==='wood'){const x=u*p.cols,a=x-Math.floor(x);j=1-smooth(clamp(Math.min(a,1-a)/p.joint));const grain=Math.sin(2*Math.PI*(u*48+noise(u,v,8,p.seed)*2));h=.55+grain*.07-j*.25;shade=.82+.12*grain-.25*j;}
else if(p.kind==='fabric'){h=.5+.15*Math.sin(u*2*Math.PI*p.cols*4)*Math.sin(v*2*Math.PI*p.rows*4);shade=.8+h*.3;}
else if(p.kind==='metal'){h=.55+.025*Math.sin(u*2*Math.PI*64);shade=.9+.06*Math.sin(u*2*Math.PI*64);}
else {h=.5+(n-.5)*.19;shade=.87+.2*n;}
const advanced=p.level>=6;const moss=p.level>=7?clamp((macro-.42)*2.6)*p.moss:0,wet=advanced?clamp((n-.25)*1.5)*p.wet:0,wear=advanced?p.wear*clamp((fine-.4)*2):0;
h=clamp(h+(advanced?(fine-.5)*.06+wear*.05+moss*.08:0));const base=[1,3,5].map(i=>parseInt(p.color.slice(i,i+2),16)/255);let color=base.map((c,i)=>clamp(mix(c*shade*(1-wet*.32)+wear*.12,[.19,.30,.10][i],moss)));if(p.level===1)color=base;return applyBrushes(p,u,v,{color,height:h,rough:clamp(p.rough+wear*.22+moss*.18-wet*.45,.04,1),metal:clamp(p.metal*(1-moss)*(1-wear)*(1-j)),ao:clamp(.55+.45*h),mask:moss});}
function available(level){return level===1?['albedo']:level<4?['albedo']:level===4?['albedo','height','normal']:level<6?['albedo','height','normal','roughness','metallic','ao']:['albedo','height','normal','roughness','metallic','ao','mask'];}
function render(input,size,map='albedo'){const p=normalize(input);if(![64,128,256,512,1024,2048].includes(size))throw Error('Resolução nativa suportada: 64 a 2048');if(!available(p.level).includes(map))throw Error('Mapa indisponível neste nível');const out=new Uint8ClampedArray(size*size*4);let heights;if(map==='normal'){heights=new Float32Array(size*size);for(let y=0;y<size;y++)for(let x=0;x<size;x++)heights[y*size+x]=sample(p,(x+.5)/size,(y+.5)/size).height;}
for(let y=0;y<size;y++)for(let x=0;x<size;x++){let c;const i=y*size+x;if(map==='normal'){const at=(a,b)=>heights[mod(b,size)*size+mod(a,size)],dx=(at(x+1,y)-at(x-1,y))*size*.025,dy=(at(x,y+1)-at(x,y-1))*size*.025,l=Math.hypot(dx,dy,1);c=[.5-.5*dx/l,.5+.5*dy/l,.5+.5/l];}else{const s=sample(p,(x+.5)/size,(y+.5)/size);const v=map==='roughness'?s.rough:map==='metallic'?s.metal:s[map];c=map==='albedo'?s.color:[v,v,v];}out.set([Math.round(c[0]*255),Math.round(c[1]*255),Math.round(c[2]*255),255],i*4);}return out;}
function estimate(size,maps,mips=true){if(!Number.isInteger(size)||size<1||!Number.isInteger(maps)||maps<1)throw Error('Parâmetros inválidos');return size*size*maps*4*(mips?4/3:1);}
function canvas(p,size=128,map='albedo'){const c=document.createElement('canvas');c.width=c.height=size;const ctx=c.getContext('2d');ctx.putImageData(new ImageData(render(p,size,map),size,size),0,0);return c;}
const cache=new Map();function tile(recipe){if(!recipe)return null;const p=normalize(recipe),k=JSON.stringify(p);if(!cache.has(k)){if(cache.size>=24)cache.delete(cache.keys().next().value);cache.set(k,canvas(p,128));}return cache.get(k);}
function drawTile(ctx,recipe,x,y,w,h){if(!recipe)return false;try{ctx.drawImage(tile(recipe),x,y,w,h);return true;}catch(e){return false;}}

const tileKinds=['#','B','='];
function cellKey(x,y){if(!Number.isInteger(x)||!Number.isInteger(y)||x<0||y<0)throw Error('Coordenadas inválidas');return x+':'+y;}
function setCell(f,x,y,recipe){const k=cellKey(x,y),ch=f?.mapa?.[y]?.[x];if(!tileKinds.includes(ch))throw Error('Selecione uma célula de chão, parede ou plataforma');const cells={...(f.texturasCells||{})};if(recipe===null)delete cells[k];else cells[k]={ch,recipe:normalize(recipe)};return cells;}
function resolveTile(f,ch,x,y){if(!tileKinds.includes(ch))return null;const q=f?.texturasCells?.[x+':'+y];return q?.ch===ch&&q.recipe?q.recipe:f?.texturasTiles?.[ch]||null;}

const api={brushes,stamp,strokePath,setCell,resolveTile,kinds,levels,normalize,noise,sample,available,render,estimate,canvas,drawTile};if(typeof module==='object'&&module.exports)module.exports=api;else G.PlayerTexture=api;
})(typeof globalThis!=='undefined'?globalThis:this);
