(function(root){'use strict';
// Procedural material recipes are reproducible offline, not copies of scanned assets.
// UV coordinates are periodic; normals use OpenGL (+Y) convention, no baked lighting.
const recipes=Object.freeze({
 Bricks063:{kind:'brick',color:[132,119,101],seed:63},Bricks099:{kind:'brick',color:[118,107,91],seed:99},
 Planks011:{kind:'wood',color:[145,102,63],seed:11},PaintedMetal015:{kind:'metal',color:[104,119,124],seed:15},
 PaintedMetal006:{kind:'metal',color:[77,112,83],seed:6},Fabric001:{kind:'fabric',color:[105,116,130],seed:1},
 Ground037:{kind:'ground',color:[100,104,69],seed:37},Rock030:{kind:'stone',color:[127,123,114],seed:30},
 StudioWeatheredWood:{kind:'oldwood',color:[128,91,55],seed:201},StudioRedBrick:{kind:'brick',color:[151,76,46],seed:202},
 StudioConcrete:{kind:'concrete',color:[139,137,128],seed:203},StudioDiamondPlate:{kind:'diamond',color:[128,132,135],seed:204},
 StudioNeutralFabric:{kind:'fabric',color:[132,128,116],seed:205},StudioCobblestone:{kind:'cobble',color:[133,125,100],seed:206},
 StudioGravel:{kind:'gravel',color:[111,82,55],seed:207},StudioCeramicTile:{kind:'tile',color:[113,144,157],seed:208},
 RefWood:{kind:'refwood',color:[160,114,73],seed:300},
 RefBrick:{kind:'refbrick',color:[160,88,51],seed:301},
 RefConcrete:{kind:'refconcrete',color:[170,166,155],seed:302},
 RefMetal:{kind:'refmetal',color:[162,162,160],seed:303},
 RefFabric:{kind:'reffabric',color:[179,174,163],seed:304},
 RefStone:{kind:'refstone',color:[145,132,107],seed:305},
 RefSoil:{kind:'refsoil',color:[123,88,55],seed:306},
 RefTile:{kind:'reftile',color:[120,151,176],seed:307},
 StudioClayDry:{kind:'claydry',color:[166,112,76],seed:410},StudioClayWet:{kind:'claywet',color:[109,68,43],seed:410},StudioClayFired:{kind:'clayfired',color:[174,82,49],seed:410},StudioSand:{kind:'sand',color:[202,178,127],seed:411},StudioSnow:{kind:'snow',color:[223,232,240],seed:412}
});
const defaults=Object.freeze({stone:'Rock030',wood:'Planks011',metal:'PaintedMetal015',fabric:'Fabric001',ground:'Ground037'});
const channels=Object.freeze(['albedo','normal','roughness','metallic','ao','height']);
const clamp=x=>Math.max(0,Math.min(1,x)),byte=x=>Math.round(clamp(x)*255),mix=(a,b,t)=>a+(b-a)*t,smooth=x=>x*x*(3-2*x);
function hash(x,y,seed){let h=Math.imul(x+1,374761393)^Math.imul(y+1,668265263)^Math.imul(seed+1,1442695041);h=Math.imul(h^(h>>>13),1274126177);return ((h^(h>>>16))>>>0)/4294967295;}
function noise(u,v,nx,ny,seed){const x=u*nx,y=v*ny,i=Math.floor(x),j=Math.floor(y),a=smooth(x-i),b=smooth(y-j),wrap=(x,n)=>((x%n)+n)%n;return mix(mix(hash(wrap(i,nx),wrap(j,ny),seed),hash(wrap(i+1,nx),wrap(j,ny),seed),a),mix(hash(wrap(i,nx),wrap(j+1,ny),seed),hash(wrap(i+1,nx),wrap(j+1,ny),seed),a),b);}
function profile(level){if(!Number.isInteger(level)||level<1||level>10)throw Error('Nível de textura inválido');return {level,resolution:level===1?0:level===2?256:level===3?512:1024,channels:level===1?[]:level<4?['albedo']:level===4?['albedo','normal']:channels.slice(0,5),micro:level>=6,blend:level>=7,previewLevel:Math.min(level,7),offline:level>=8};}
function materialAt(id,u,v,seedOffset=0,pre=null){const q=Object.hasOwn(recipes,id)?recipes[id]:null;if(!q)throw Error('Receita procedural desconhecida: '+id);const seed=q.seed+seedOffset;if(u<0||u>=1)u=((u%1)+1)%1;if(v<0||v>=1)v=((v%1)+1)%1;
 const n=pre?pre[0]:noise(u,v,4,4,seed),m=pre?pre[1]:noise(u,v,16,16,seed+7),f=pre?pre[2]:noise(u,v,64,64,seed+17),grain=pre?pre[3]:noise(u,v,128,128,seed+23);
 let height=.48+.22*(n-.5)+.16*(m-.5)+.08*(f-.5),rough=.8,metal=0,ao=.88,shade=.8+.32*n+.15*(m-.5)+.08*(grain-.5),color=q.color;
 if(q.kind.startsWith('ref')){const fract=x=>x-Math.floor(x),sin=x=>Math.sin(2*Math.PI*x),gr=grain-.5,ff=f-.5,mm=m-.5,nn=n-.5;let edge=1,pattern=0;
 if(q.kind==='refwood'){const y=fract(v*6+.017*sin(u*3)+.010*mm),d=Math.min(y,1-y);edge=smooth(clamp((d-.012)/.022));const g=noise(u,v,9,91,seed+51),k=noise(u,v,5,37,seed+54),line=sin(v*79+.8*noise(u,v,5,11,seed+19));height=mix(.22,.54+.065*g+.045*line+.045*ff,edge);shade=(.82+.28*k+.13*line+.24*mm+.19*gr)*mix(.34,1,edge);ao=mix(.59,.98,edge);rough=.78+.11*g;}
 else if(q.kind==='refbrick'||q.kind==='refstone'){const stone=q.kind==='refstone',ny=stone?8:10,nx=stone?16:18,vy=v*ny+.035*sin(u*4)+.045*mm,row=Math.floor(vy),y=fract(vy),ux=u*nx+(row%2)*.5+.11*sin(v*ny)+.08*mm,x=fract(ux),d=Math.pow(Math.abs((x-.5)/.48),stone?3:7)+Math.pow(Math.abs((y-.5)/.46),stone?3:7);edge=smooth(clamp((1.04-d+.25*ff)/.25));const block=hash(Math.floor(ux)%nx,(row+ny)%ny,seed);height=mix(.24,.52+.14*(1-clamp(d))+.13*ff+.06*gr,edge);color=q.color.map((c,i)=>mix(stone?[61,55,43][i]:[124,115,95][i],c*(.73+.37*block+.23*mm+.24*ff+.23*gr),edge));shade=1;ao=mix(.71,.98,edge);rough=.87+.08*f;}
 else if(q.kind==='refconcrete'){const y=fract(v*5),d=Math.min(y,1-y);edge=smooth(clamp((d-.008)/.02));const pore=smooth(clamp((grain-.68)*5));height=mix(.37,.54+.032*ff-.045*pore,edge);shade=(.93+.12*nn+.12*ff+.13*gr-.16*pore)*mix(.65,1,edge);rough=.88;ao=mix(.83,.98,edge);}
 else if(q.kind==='refmetal'){const y=fract(v*6),d=Math.min(y,1-y);edge=smooth(clamp((d-.01)/.025));const x=u*24,z=v*20,i=Math.floor(x),j=Math.floor(z),a=fract(x)-.5,b=fract(z)-.5,sign=(i+j)%2===0?1:-1,along=(a+sign*b)/Math.SQRT2,across=(b-sign*a)/Math.SQRT2;pattern=smooth(clamp((.41-Math.abs(along))/.07))*smooth(clamp((.105-Math.abs(across))/.04));height=mix(.30,.47+.16*pattern+.024*ff,edge);shade=(.84+.20*mm+.20*pattern+.08*gr)*mix(.58,1,edge);rough=.32+.22*m;metal=.93;ao=mix(.76,.98,edge);}
 else if(q.kind==='reffabric'){const a=fract(54*u+48*v+.12*mm),b=fract(54*u-48*v+.12*nn),warp=Math.pow(Math.sin(Math.PI*a),.65),weft=Math.pow(Math.sin(Math.PI*b),.65),strand=Math.max(warp,weft*.92),hole=Math.min(warp,weft);height=.32+.18*strand+.055*hole+.02*ff;shade=.38+.67*strand+.18*hole+.15*gr;ao=.68+.29*strand;rough=.96;}
 else if(q.kind==='refsoil'){const a=u*36,b=v*36,i=Math.floor(a),j=Math.floor(b);let stone=0;for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){const ix=i+dx,iy=j+dy,wx=(ix+36)%36,wy=(iy+36)%36,px=ix+hash(wx,wy,seed),py=iy+hash(wx,wy,seed+2),radius=.10+.28*hash(wx,wy,seed+8),r=Math.hypot(a-px,(b-py)*1.4);stone=Math.max(stone,smooth(clamp((radius-r)/.09))*hash(wx,wy,seed+9));}height=.42+.14*mm+.11*ff+.09*gr+.23*stone;shade=.83+.28*nn+.29*mm+.36*ff+.28*gr+.78*stone;rough=.93;ao=.81+.15*stone;}
 else if(q.kind==='reftile'){const x=u*16,y=v*7,i=Math.floor(x),j=Math.floor(y),a=fract(x),b=fract(y),d=Math.min(a,1-a,b,1-b);edge=smooth(clamp((d-.012)/.018));const variant=hash(i,j,seed),blue=(i+j)%2===0;color=q.color.map((c,k)=>mix([54,49,42][k],(blue?c:[188,187,176][k])*(.91+.16*variant+.11*ff),edge));shade=1;height=mix(.33,.54+.015*ff,edge);rough=mix(.94,.32+.09*m,edge);ao=mix(.66,.98,edge);}
 }
 else if(q.kind==='brick'){const row=Math.floor(v*6),x=(u*4+(row%2)*.5)%1,y=(v*6)%1,dist=Math.min(x,1-x,y,1-y),edge=smooth(clamp((dist-.027)/.085)),block=hash(Math.floor((u*4+(row%2)*.5)%4),row,seed+31);height=mix(.16+.025*f,.58+.13*m+.06*f,edge);shade=.83+.28*block+.12*(m-.5)+.09*(grain-.5);color=q.color.map((c,i)=>mix([77,73,64][i],c*shade,edge));shade=1;ao=mix(.53,.94,edge);rough=mix(.98,.76,edge);}
 else if(q.kind==='wood'){const x=(u*5)%1,dist=Math.min(x,1-x),edge=smooth(clamp((dist-.016)/.045)),g=pre?pre[4]:noise(u,v,90,5,seed+53),w=.5+.5*Math.sin(2*Math.PI*(u*45+n*.8+m*.15)),board=hash(Math.floor(u*5),0,seed);height=mix(.18,.54+.10*g+.05*w+.035*f,edge);shade=.76+.28*board+.17*g+.06*w;shade*=mix(.42,1,edge);rough=.68+.18*g;ao=mix(.52,.96,edge);}
 else if(q.kind==='metal'){const rust=smooth(clamp((n*.65+m*.35-.51)*5));color=q.color.map((c,i)=>mix(c,[141,72,37][i],rust));height=.45+.08*(f-.5)+rust*.12*(m+.2);rough=mix(.27,.86,rust);metal=mix(.76,.02,rust);ao=.98-.22*rust;shade=.94+.12*f;}
 else if(q.kind==='fabric'){const warp=.5+.5*Math.cos(2*Math.PI*u*64),weft=.5+.5*Math.cos(2*Math.PI*v*64),parity=(Math.floor(u*64)+Math.floor(v*64))%2;const weave=parity?Math.max(warp*.7,weft):Math.max(warp,weft*.7);height=.4+.17*weave+.03*(f-.5);shade=.78+.27*weave+.1*(n-.5);rough=.91;ao=.79+.18*weave;}
 else if(['claydry','claywet','clayfired'].includes(q.kind)){
  // Periodic cellular cracks share the substrate across moisture/firing states.
  const cells=8,x=u*cells+.18*(n-.5),y=v*cells+.18*(m-.5),ix=Math.floor(x),iy=Math.floor(y),wrap=k=>((k%cells)+cells)%cells;
  let near=10,next=10;
  for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++){const a=ix+i,b=iy+j,dx=x-a-.15-.7*hash(wrap(a),wrap(b),seed+71),dy=y-b-.15-.7*hash(wrap(a),wrap(b),seed+72),d=Math.hypot(dx,dy);if(d<near){next=near;near=d;}else if(d<next)next=d;}
  const wet=q.kind==='claywet',fired=q.kind==='clayfired',width=wet?.015:fired?.035:.095,crack=1-smooth(clamp((next-near)/width)),pore=smooth(clamp((grain-.69)*4));
  const fine=wet?.035:fired?.075:.11,depth=wet?.018:fired?.045:.20;
  height=.54+.08*(m-.5)+fine*(f-.5)+.035*(grain-.5)-depth*crack-(wet?.005:.035)*pore;
  rough=wet?.24+.15*m:fired?.65+.15*f:.86+.11*f;ao=clamp(.99-(wet?.025:fired?.10:.35)*crack-.045*pore);
  shade=(.85+.20*n+.10*m+.09*f+.06*grain)*(1-(wet?.04:fired?.14:.42)*crack)*(1-(wet?.02:.08)*pore);
 }
 else if(q.kind==='sand'||q.kind==='snow'){
  const snow=q.kind==='snow',grainCell=hash(Math.floor(u*128),Math.floor(v*128),seed+55),ripple=.5+.5*Math.sin(2*Math.PI*(v*5+.20*n)),pore=smooth(clamp((grain-.70)*4));
  height=.49+(snow?.11:.07)*(m-.5)+(snow?.07:.16)*(ripple-.5)+.10*(f-.5)+.05*(grainCell-.5);
  rough=snow?.74+.20*f:.90+.09*f;ao=.90+.09*m;shade=(snow?.96:.82)+(snow?.06:.20)*n+.08*(f-.5)+.06*(grainCell-.5)-.035*pore;
 }
 else if(q.kind==='ground'){const moss=smooth(clamp((n*.7+m*.3-.45)*4));color=[mix(116,71,moss),mix(99,109,moss),mix(79,51,moss)];height=.4+.22*m+.1*f+.08*grain;rough=.92;ao=.77+.17*m;}
 else if(q.kind==='oldwood'){const t=(v*6)%1,dist=Math.min(t,1-t),edge=smooth(clamp((dist-.012)/.035)),g=.5+.5*Math.sin(2*Math.PI*(v*51+.85*n+.2*m)),board=.85+.23*hash(0,Math.floor(v*6),seed);height=mix(.12,.55+.10*g+.09*m+.07*f,edge);shade=board*(.70+.24*g+.18*m+.13*grain)*mix(.48,1,edge);rough=.73+.18*m;ao=mix(.52,.95,edge);}
 else if(q.kind==='concrete'){const t=(v*3)%1,edge=smooth(clamp((Math.min(t,1-t)-.008)/.025));height=mix(.25,.52+.08*m+.10*f+.06*grain,edge);shade=(.79+.24*n+.17*f+.13*grain)*mix(.68,1,edge);rough=.88+.10*f;ao=mix(.67,.95,edge);}
 else if(q.kind==='diamond'){const x=u*8,y=v*8,i=Math.floor(x),j=Math.floor(y),a=x-i-.5,b=y-j-.5,sign=(i+j)%2===0?1:-1,along=(a+sign*b)/Math.SQRT2,across=(b-sign*a)/Math.SQRT2,shape=smooth(clamp((.34-Math.abs(along))/.06))*smooth(clamp((.085-Math.abs(across))/.035));height=.36+.22*shape+.07*f+.03*grain;shade=.85+.18*m+.19*shape+.06*grain;metal=.94;rough=.28+.28*m;ao=.92+.06*shape;}
 else if(q.kind==='cobble'){const row=Math.floor(v*6),x=(u*5+(row%2)*.5)%1,y=(v*6)%1,a=Math.abs(x-.5),b=Math.abs(y-.5),d=Math.pow(a/.48,4)+Math.pow(b/.45,4),edge=smooth(clamp((1.02-d+.15*(m-.5))/.38)),block=hash(Math.floor((u*5+(row%2)*.5)%5),row,seed);height=mix(.13,.55+.17*(1-clamp(d))+.12*f,edge);color=q.color.map((c,i)=>mix([56,51,41][i],c*(.70+.35*block+.19*m+.13*f),edge));shade=1;rough=.85+.12*m;ao=mix(.45,.96,edge);}
 else if(q.kind==='gravel'){const x=u*24,y=v*24,i=Math.floor(x),j=Math.floor(y),a=x-i-.5-.18*(hash(i,j,seed)-.5),b=y-j-.5-.18*(hash(i,j,seed+5)-.5),r=.20+.22*hash(i,j,seed+11),pebble=smooth(clamp((r-Math.hypot(a,b))/.12));height=.29+.14*m+.30*pebble+.10*f+.06*grain;shade=.70+.24*n+.16*f+.45*pebble+.12*grain;rough=.86+.12*f;ao=.76+.20*pebble;}
 else if(q.kind==='tile'){const x=u*5,y=v*5,i=Math.floor(x),j=Math.floor(y),a=x-i,b=y-j,edge=smooth(clamp((Math.min(a,1-a,b,1-b)-.018)/.035)),variant=hash(i,j,seed);height=mix(.16,.57+.035*f,edge);color=q.color.map((c,k)=>mix([48,47,42][k],mix(c,[174,171,155][k],variant),edge));shade=.91+.12*m+.05*grain;rough=mix(.91,.32+.12*m,edge);ao=mix(.48,.98,edge);}
 else {height=.42+.26*n+.18*m+.08*f+.035*grain;rough=.73+.2*m;ao=.76+.18*m;}
 return {color:color.map(c=>Math.round(Math.max(0,Math.min(255,c*shade)))),height:clamp(height),rough:clamp(rough),metal:clamp(metal),ao:clamp(ao)};
}
// Precompute periodic lattice coordinates and interpolate rows without per-pixel hashing.
function noiseField(size,nx,ny,seed){const grid=new Float64Array(nx*ny);for(let y=0;y<ny;y++)for(let x=0;x<nx;x++)grid[y*nx+x]=hash(x,y,seed);const xs=Array.from({length:size},(_,i)=>{const f=(i+.5)/size*nx,j=Math.floor(f);return [j,(j+1)%nx,smooth(f-j)];}),out=new Float64Array(size*size);
 for(let y=0;y<size;y++){const f=(y+.5)/size*ny,j=Math.floor(f),a=j*nx,b=((j+1)%ny)*nx,t=smooth(f-j);for(let x=0;x<size;x++){const [i,k,w]=xs[x];out[y*size+x]=mix(mix(grid[a+i],grid[a+k],w),mix(grid[b+i],grid[b+k],w),t);}}return out;}
function generate(id,size=512,seedOffset=0,wanted=channels){
 if(!Object.hasOwn(recipes,id)||![64,128,256,512,1024,2048].includes(size)||!Number.isInteger(seedOffset)||seedOffset<0||seedOffset>1000000||!Array.isArray(wanted)||wanted.some(k=>!channels.includes(k)))throw Error('Parâmetros de textura inválidos');
 const maps=Object.fromEntries([...new Set(wanted)].map(k=>[k,new Uint8Array(size*size*4)])),height=new Float32Array(size*size),seed=recipes[id].seed+seedOffset,fields=[[4,4,0],[16,16,7],[64,64,17],[128,128,23],...(recipes[id].kind==='wood'?[[90,5,53]]:[])].map(([x,y,z])=>noiseField(size,x,y,seed+z)),pre=new Float64Array(fields.length);
 function write(k,i,r,g=r,b=r){const a=maps[k];if(a){a[i]=r;a[i+1]=g;a[i+2]=b;a[i+3]=255;}}
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){const i=y*size+x;for(let j=0;j<fields.length;j++)pre[j]=fields[j][i];const q=materialAt(id,(x+.5)/size,(y+.5)/size,seedOffset,pre);height[i]=q.height;write('albedo',i*4,...q.color);write('roughness',i*4,byte(q.rough));write('metallic',i*4,byte(q.metal));write('ao',i*4,byte(q.ao));write('height',i*4,byte(q.height));}
 if(maps.normal)for(let y=0;y<size;y++)for(let x=0;x<size;x++){const at=(a,b)=>height[((b+size)%size)*size+(a+size)%size],dx=(at(x+1,y)-at(x-1,y))*size*.055,dy=(at(x,y+1)-at(x,y-1))*size*.055,l=Math.hypot(dx,dy,1);write('normal',(y*size+x)*4,byte(.5-dx/l*.5),byte(.5-dy/l*.5),byte(.5+.5/l));}
 return {id,seedOffset,size,source:'procedural-v1',maps};
}
function source(id,kind,style='realistic'){return id||(style==='realistic'||style==='painted'?defaults[kind]||null:null);}
function key(id,seed){if(seed===undefined)return id;if(!Object.hasOwn(recipes,id)||!Number.isInteger(seed)||seed<0||seed>1000000)throw Error('Semente procedural inválida');return 'generated:'+id+':'+seed;}
function resolve(id){const m=/^generated:([A-Za-z0-9]+):([0-9]+)$/.exec(id||'');return m&&Object.hasOwn(recipes,m[1])&&Number(m[2])<=1000000?{id:m[1],seed:Number(m[2]),forced:true}:Object.hasOwn(recipes,id)?{id,seed:0,forced:false}:null;}
function describe(id,level,installed=false){const p=profile(level);return {...p,id,source:level===1?'solid':installed?'imported-session':resolve(id)?'procedural-v1':id?'missing':'none',requiresExternal:level>=8,notes:level>=8?'N8–N10 dependem de produção offline; prévia limitada a N7.':null};}
function assess(id,level,installed,dimensions,activeChannels,generatedResolution){const p=describe(id,level,installed),res=k=>dimensions?.[k]?.preview?Math.min(...dimensions[k].preview):generatedResolution||0;const channelsReady=p.channels.every(k=>activeChannels.includes(k)),resolutionReady=p.channels.every(k=>res(k)>=p.resolution);return {...p,actualResolution:level>1?(dimensions?.albedo?.preview||generatedResolution||null):null,activeChannels,dimensions:dimensions||null,channelsReady,resolutionReady,ready:channelsReady&&resolutionReady,requestedSatisfied:level<=6&&channelsReady&&resolutionReady,needsLayer:level>=7};}
function entityMaterial(e,style='flat'){const kind=e.surface?.kind||'auto',mat=kind==='auto'?(e.role==='environment'?(e.shape==='cylinder'?'wood':'ground'):e.role==='character'||e.role==='npc'?'fabric':e.role==='item'?'metal':'stone'):kind;return {kind:mat,id:key(source(e.surface?.asset,mat,style),e.surface?.textureSeed)};}
// Material readiness is not the same as achieved texture quality on an object.
function auditScene(p,materialStatus,renderer='WebGL'){
 const level=p.render?.level??5,style=p.render?.style||'flat',settings=p.render?.settings||{},ids=new Set(),entities=[];
 for(const e of p.entities){if(e.collectedBy)continue;const {id,kind}=entityMaterial(e,style),layer=level>=7?e.surface?.layer:null;if(id)ids.add(id);if(id&&layer?.asset)ids.add(layer.asset);
  const base=id?materialStatus(id,level):null,secondary=id&&layer?.asset?materialStatus(layer.asset,level):null,blendActive=!!(base?.ready&&secondary?.ready&&layer.amount>0),normalActive=level>=4&&(settings.normalStrength??1)>0,microActive=level>=6&&(settings.microStrength??.22)>0;
  let preview=level===1?1:base?.ready?Math.min(level,7):null;if(preview>=7&&!blendActive)preview=6;if(preview>=6&&!microActive)preview=5;if(preview>=4&&!normalActive)preview=3;
  entities.push({id:e.id,material:id,kind,intentionalSolid:kind==='solid'&&!id,layer:layer?.asset||null,blendActive,normalActive,microActive,effectivePreviewLevel:preview,offlineRequired:level>=8});
 }
 const sectionIds=new Set(p.entities.flatMap(e=>Object.values(e.surface?.slots||{}).map(s=>s.asset)));for(const id of sectionIds)ids.add(id);const materials=[...ids].map(id=>materialStatus(id,level)),applicable=entities.filter(e=>!e.intentionalSolid&&e.material),sceneHasBlend=entities.some(e=>e.blendActive);
 return {schema:'studio.games.texture-audit/1',requested:level,renderer,materials,entities,sceneHasBlend,sectionMaterials:[...sectionIds],requestedSatisfied:renderer==='WebGL'&&[...sectionIds].every(id=>materialStatus(id,level).ready)&&level<=7&&(level===1||applicable.length>0&&applicable.every(e=>e.effectivePreviewLevel>=Math.min(level,6))&&(level<7||sceneHasBlend))};
}
const api={recipes,defaults,channels,profile,materialAt,generate,source,key,resolve,describe,assess,entityMaterial,auditScene};if(typeof module!=='undefined')module.exports=api;else root.SGTexture=api;
})(globalThis);
