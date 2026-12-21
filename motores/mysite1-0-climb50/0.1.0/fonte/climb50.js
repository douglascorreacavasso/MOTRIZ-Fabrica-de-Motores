/* V5.6 — Oficina evolutiva: genoma, cruzamento, mutação e aprendizagem contextual local. */
function createGuardianForge56(seed=0x856ac1, saved=null){
 const caps=[10,10,8,6,8,5,6,7,5,10,10,10,5,8,6,8,5,7,6,8,10,10,7,6],limit=128;
 const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
 const hash=x=>{x=Math.imul(x^(x>>>16),0x7feb352d);x=Math.imul(x^(x>>>15),0x846ca68b);return (x^(x>>>16))>>>0};
 let serial=Number.isSafeInteger(saved?.serial)&&saved.serial>=0?Math.min(saved.serial,Number.MAX_SAFE_INTEGER-1000000):0;
 let state=hash((seed>>>0)^hash(serial+1))||1;
 function random(){state=(state+0x6d2b79f5)>>>0;let t=state;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);return ((t^(t>>>14))>>>0)/4294967296}
 const int=n=>Math.floor(random()*n);
 const valid=g=>Array.isArray(g)&&g.length===caps.length&&g.every((v,i)=>Number.isInteger(v)&&v>=0&&v<caps[i]);
 const archive=(Array.isArray(saved?.archive)?saved.archive.slice(-limit):[]).filter(x=>x&&valid(x.g)&&Number.isSafeInteger(x.id)&&x.id>0&&x.id<=serial).map(x=>({id:x.id,g:x.g.slice(),quality:clamp(Number.isFinite(x.quality)?x.quality:0,0,1)}));
 const stats=Array.from({length:4},(_,c)=>Array.from({length:10},(_,i)=>{const v=saved?.stats?.[c]?.[i];const n=Number.isFinite(v?.n)?clamp(Math.floor(v.n),0,10000):0;return {n,h:Number.isFinite(v?.h)?clamp(v.h,0,n):0}}));
 const roots=Array.from({length:10},(_,k)=>caps.map((cap,i)=>i===0?k:hash((k+1)*197+i*709)%cap));
 function key(g){return g.join('.')}
 function make(primary,previous){
  const root=roots[primary%10], pick=()=>{if(!archive.length)return {id:0,g:roots[int(10)]};const a=archive[int(archive.length)],b=archive[int(archive.length)];return random()<.65?(a.quality>=b.quality?a:b):a};
  const a=pick(),b=pick();let g=root.map((v,i)=>{const r=random();return r<.27?v:r<.65?a.g[i]:b.g[i]});
  const count=4+int(9);for(let i=0;i<count;i++){const at=int(caps.length);g[at]=int(caps[at])}
  g[0]=primary%10;if(g[1]===g[0])g[1]=(g[1]+1+int(9))%10;
  if(previous&&g[2]===previous.g[2]&&g[3]===previous.g[3])g[2]=(g[2]+1)%caps[2];
  const seen=new Set(archive.map(x=>key(x.g)));for(let i=0;i<32&&seen.has(key(g));i++){let at=2+int(caps.length-2);g[at]=(g[at]+1+int(caps[at]-1))%caps[at]}
  // A bounded archive preserves recent creations and seeds future offspring.
  const item={id:++serial,g:g.slice(),quality:0};archive.push(item);if(archive.length>limit)archive.shift();
  return {id:item.id,g:g.slice(),parents:[a.id,b.id],signature:key(g),seed:hash(item.id^hash(seed)),attack:[g[0],g[1],g[9],g[10],g[11],g[20],g[21]].filter((v,i,a)=>a.indexOf(v)===i)};
 }
 function choose(genome,context,pattern,primary){
  if(pattern===0)return primary;const row=stats[context],pool=genome.attack;if(random()<.22)return int(10);
  if(random()<.28)return pool[int(pool.length)];
  const total=row.reduce((n,v)=>n+v.n,0);
  return pool.reduce((best,i)=>{const score=k=>{const v=row[k];return (v.h+1)/(v.n+4)+.24*Math.sqrt(Math.log(total+2)/(v.n+1))};return score(i)>score(best)?i:best},pool[0]);
 }
 function attempt(context,mode){const v=stats[context][mode];if(v.n>=10000){v.n=Math.floor(v.n/2);v.h=Math.min(v.n,v.h/2)}v.n++;return {context,mode,hit:false}}
 function reward(token,id){if(!token||token.hit)return;token.hit=true;const v=stats[token.context][token.mode];v.h=Math.min(v.n,v.h+1);const item=archive.find(x=>x.id===id);if(item)item.quality=Math.min(1,item.quality*.92+.08)}
 function snapshot(){return {version:1,serial,archive:archive.map(x=>({id:x.id,g:x.g.slice(),quality:x.quality})),stats:stats.map(row=>row.map(x=>({...x})))}}
 return {make,choose,attempt,reward,snapshot};
}
/* MYSITE V5.1 — ascensão infinita, guardiões sucessivos e poderes. */
function architecture510(seed,region){
 const types=['Cripta dos Ecos','Catedral sem Lua','Estufa de Ossos','Abismo de Vitral','Torre dos Autômatos','Claustro das Ruínas','Ossuário Suspenso','Salão dos Espelhos'];
 let n=(seed^Math.imul(region+1,0x9e3779b9))>>>0;const next=()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n/4294967296};
 const family=(region+((seed>>>8)%8))%8,genes=Array.from({length:9},()=>next());
 return {region,family,name:types[family],genes,signature:family+':'+genes.map(v=>Math.floor(v*100)).join('.')};
}
function climate515(a){
 const G=a.genes,types=['Cinzas suspensas','Névoa de cripta','Chuva de vitral','Brisa espectral','Pó de engrenagens','Orvalho sombrio','Folhas mortas','Ecos luminosos'];
 const kind=(a.family+Math.floor(G[8]*3))%8;
 return {kind,name:types[kind],density:20+Math.floor(G[1]*25),angle:(G[2]-.5)*1.4,speed:24+G[3]*76,phase:G[4]*6.283};
}
function createClimb50(random=Math.random,heritage=null){
 const W=960,H=960,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),rnd=(a,b)=>a+random()*(b-a),over=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
 const forge=createGuardianForge56(Math.floor(random()*4294967296),heritage);let previousGenome=null;const architectureSeed=Math.floor(random()*4294967296)>>>0;let airborne=0,moving=0;const START_Y=832,BASE_Y=870,kinds57=['still','slide','spin','hop','vanish','zigzag','trap','spring','ice','fire','thorn'],caps57=[11,7,5,4,5,7,6,4,4];const platformPool=(Array.isArray(heritage?.platformPool)?heritage.platformPool.slice(-96):[]).filter(g=>Array.isArray(g)&&(g.length===5||g.length===8||g.length===9)&&g.every((v,i)=>Number.isInteger(v)&&v>=0&&v<caps57[i])).map(g=>[...g,...Array(9-g.length).fill(0)]);let rowY=BASE_Y,row=0,anchorX=W/2;const enemyCaps59=[3,6,8,7,5,6,5,5,4,4];const enemyPool=(Array.isArray(heritage?.enemyPool)?heritage.enemyPool.slice(-96):[]).filter(v=>v&&Array.isArray(v.g)&&v.g.length===enemyCaps59.length&&v.g.every((n,i)=>Number.isInteger(n)&&n>=0&&n<enemyCaps59[i])).map(v=>({g:v.g.slice(),q:clamp(Number.isFinite(v.q)?v.q:0,0,1)}));
 const comboArchive=(Array.isArray(heritage?.comboArchive)?heritage.comboArchive.slice(-96):[]).filter(v=>v&&typeof v.key==='string'&&/^\d:[0-4]:[0-3]$/.test(v.key)&&Number.isInteger(v.n)&&v.n>0&&v.n<=10000&&Number.isInteger(v.h)&&v.h>=0&&v.h<=v.n).map(v=>({...v}));
 const s={W,H,time:0,enemySerial:0,nextMinionVolley:0,hybridVolleys:0,coordinatedSteps:0,camera:0,highCamera:0,altitude:0,level:0,score:0,kills:0,power:0,unlocked:false,status:'playing',platforms:[],enemies:[],shots:[],waves:[],waveWait:0,waveHits:0,threats:[],bonuses:[],boss:null,events:[],nextSpawn:4,nextId:0,lastPlatform:0,empty:0,shotWait:0,jumpHeld:false,jumpBuffer:0,defeated:0,nextBoss:420,bossRest:0,serial:0,realm:0,architecture:architecture510(architectureSeed,0),climate:null,reactions:0,structuresUsed:0,lifeGap:0,coyote:0};
 s.climate=climate515(s.architecture);
 const p=s.p={x:466,y:START_Y,w:28,h:38,vx:0,vy:0,hp:5,maxHp:5,facing:1,ground:false,inv:0,frozen:0};
 const emit=(name)=>{s.events.push(name);if(s.events.length>40)s.events.shift()};
 function makePlatform57(center,y,safe,anchor=false){
  const id=++s.nextId,root=[safe?0:Math.floor(random()*11),Math.floor(random()*7),Math.floor(random()*5),Math.floor(random()*4),Math.floor(random()*5),Math.floor(random()*7),Math.floor(random()*6),Math.floor(random()*4),Math.floor(random()*4)],pick=()=>platformPool.length?platformPool[Math.floor(random()*platformPool.length)]:root,a=pick(),b=pick(),genes=root.map((v,i)=>random()<.35?v:random()<.5?a[i]:b[i]),at=Math.floor(random()*caps57.length);
  genes[at]=Math.floor(random()*caps57[at]);genes[0]=safe?(anchor||random()<.48?0:1):random()<.42?root[0]:genes[0];if(safe){genes[5]=0;genes[6]=0;genes[8]=0;}if(!safe){platformPool.push(genes.slice());if(platformPool.length>96)platformPool.shift()}
  const kind=kinds57[genes[0]],w=anchor?146+genes[1]*3:safe?124+genes[1]*4:96+genes[1]*6,x=clamp(center-w/2,14,W-w-14);const motionKinds=['still','slide','spin','hop','zigzag','seek','orbit'],effectKinds=['none','vanish','trap','spring','ice','fire'];const motion=!safe&&row>=7&&genes[5]>=5?motionKinds[genes[5]]:motionKinds.includes(kind)?kind:motionKinds[genes[5]%5],effect=motionKinds.includes(kind)?(row>=8&&!safe?effectKinds[genes[6]]:'none'):kind;
  return {id,x,y,w,h:20,baseX:x,baseY:y,baseW:w,style48:genes[3],motion,kind,effect,anchor,genes,splitMode:!safe&&row>=8?genes[8]:0,gap:0,solid:true,amplitude:safe?9+genes[2]*3:15+genes[2]*6,phase:rnd(0,6.28),period:3.4+genes[4]*.48,trapAt:null,warning:false,hot:false,angle:0,safe};
 }
 // V5.10: staggered bands and independent safe spine inspired by Amor Explosivo.
 function generate(){while(rowY>s.highCamera-300){rowY-=rnd(74,86);row++;
  const count=row%4===0?5:4,cell=W/count,offset=row%2?cell*.15:-cell*.15;
  const centers=[];for(let i=0;i<count;i++){const low=i?centers[i-1]+174:96,high=W-96-(count-1-i)*174;centers.push(clamp((i+.5)*cell+offset+rnd(-cell*.09,cell*.09),low,high))}
  const wanted=clamp(anchorX+rnd(-160,160),96,W-96),anchorIndex=centers.reduce((best,c,i)=>Math.abs(c-wanted)<Math.abs(centers[best]-wanted)?i:best,0);
  const nextSafe=centers.map((c,i)=>i).filter(i=>i!==anchorIndex).sort((a,b)=>Math.abs(centers[a]-centers[anchorIndex])-Math.abs(centers[b]-centers[anchorIndex]))[0];
  for(let i=0;i<count;i++){const anchor=i===anchorIndex,safe=anchor||i===nextSafe||row<3&&i%2===0;
   const platform=makePlatform57(centers[i],rowY+rnd(-18,18),safe,anchor);platform.band=row;platform.structure=!safe&&row>5&&platform.genes[7]>0&&platform.genes[2]>0?['','bell','lift','relic'][platform.genes[7]]:'';platform.reactionUntil=0;platform.reactionStart=0;platform.structureReady=0;s.platforms.push(platform);
   if(anchor){anchorX=platform.x+platform.w/2;s.lifeGap++;if(row>3&&(random()<.23||s.lifeGap>=14)){const kind=s.lifeGap>=14||random()<.29?'life':'power';if(kind==='life')s.lifeGap=0;s.bonuses.push({x:platform.x+platform.w/2-10,y:platform.y-25,w:20,h:22,kind,platform:platform.id})}}
  }
 }}
 s.platforms.push({id:0,x:0,y:BASE_Y,w:W,h:35,style48:-1,kind:'still',safe:true,solid:true});generate();
 function platformState57(b){if(!b.genes)return;const t=s.time+b.phase,cycle=(t%b.period)/b.period;b.x=b.baseX;b.y=b.baseY;b.w=b.baseW;b.solid=true;b.warning=false;b.hot=false;b.angle=0;b.gap=0;const motion=b.motion||b.kind,effect=b.effect||b.kind;
  if(motion==='slide')b.x+=Math.sin(t*.95)*b.amplitude;
  if(motion==='zigzag'){const u=(t*.38)%1;b.x+=(1-4*Math.abs(u-.5))*b.amplitude;b.y+=Math.sin(t*2.5)*10}
  if(motion==='hop'){b.y-=Math.pow(Math.max(0,Math.sin(t*1.2)),5)*(26+b.genes[2]*8);b.warning=Math.sin(t*1.2)>.55}
  if(motion==='spin'){b.angle=t*1.7;b.w=b.baseW*(.22+.78*Math.abs(Math.cos(b.angle)));b.x+=(b.baseW-b.w)/2}
  if(motion==='seek')b.x+=Math.sin(t*.65)*b.amplitude*.45+clamp(p.x+p.w/2-b.baseX-b.baseW/2,-b.amplitude,b.amplitude)*(.5+.5*Math.sin(t*.8));
  if(motion==='orbit'){b.x+=Math.cos(t*.95)*b.amplitude;b.y+=Math.sin(t*.95)*22}
  if(b.splitMode){const u=cycle<.2?0:cycle<.38?(cycle-.2)/.18:cycle<.72?1:cycle<.9?(.9-cycle)/.18:0;b.gap=Math.max(0,u)*Math.min(b.w*.42,24+b.splitMode*13);b.warning=b.warning||cycle>.14&&cycle<.38;}
  if(effect==='vanish'){b.warning=b.warning||cycle>.49&&cycle<.68;b.solid=cycle<.68}
  if(effect==='trap'&&b.trapAt!==null){const age=s.time-b.trapAt;b.warning=b.warning||age<.28;b.solid=age<.28;if(age>3.3)b.trapAt=null}
  if(effect==='fire'){b.warning=b.warning||cycle>.36&&cycle<.58;b.hot=cycle>=.58&&cycle<.84}
  if(!b.safe&&b.structure==='lift'){const u=(1+Math.sin(t*.78))/2;b.y-=u*42;}
  if(!b.safe&&b.reactionUntil>s.time){const age=s.time-b.reactionStart;b.warning=b.warning||age<.80;if(age>=.80){b.hot=true;b.reactive=true;}else b.reactive=false;}else b.reactive=false;
  b.x=clamp(b.x,8,W-b.w-8);
 }
 function support59(b,left,right){if(b.solid===false)return false;const mid=b.x+b.w/2,gap=b.gap||0;return gap?(right>b.x&&left<mid-gap/2)||(right>mid+gap/2&&left<b.x+b.w):right>b.x&&left<b.x+b.w;}
 function land57(b){const fresh=!p.ground||s.lastPlatform!==b.id,effect=b.effect||b.kind;p.y=b.y-p.h;p.vy=0;p.ground=true;s.lastPlatform=b.id;
 if(effect==='spring'&&fresh){p.vy=-1110;p.ground=false;emit('spring')}
 if(effect==='trap'&&b.trapAt===null){b.trapAt=s.time;emit('trap')}
 if(effect==='ice'&&fresh){p.frozen=1.1;emit('ice')}
 if(fresh&&b.structure&&s.time>=(b.structureReady||0)){b.structureReady=s.time+8;s.structuresUsed++;if(b.structure==='bell'){s.score+=35;emit('bell515')}else if(b.structure==='relic'){s.score+=75;emit('relic515')}else emit('lift515')}
 if(b.hot||effect==='thorn'){const hp=p.hp;damagePlayer();if(p.hp<hp)emit(b.reactive?'reactionHit515':b.hot?'platformFire':'platformThorn')}
 }
 function tier51(){return s.power>=10?3:s.power>=5?2:1}
 function difficulty(){return 1+Math.floor(s.altitude/400)+s.defeated*9+(s.boss?.phase||0)*3}
 function damagePlayer(){if(p.inv>0||s.status!=='playing')return;p.hp=Math.max(0,p.hp-1);p.inv=1.25;s.damageTaken=(s.damageTaken||0)+1;emit('hurt');if(!p.hp){s.status='lost';emit('lost')}}
 function collect(b){if(b.kind==='life'){if(p.hp<p.maxHp){p.hp++;s.healed=(s.healed||0)+1;emit('life')}else{s.score+=100;emit('fullLife')}}else{const old=tier51();s.power=Math.min(30,s.power+1);emit('power');if(tier51()>old)emit('evolve')}s.score+=50;}
 const archetypes51=[['A Máscara do Véu',172,126,0],['O Relógio Sem Rosto',148,158,1],['A Flor de Ossos',198,142,2],['O Corvo de Trapos',212,112,3],['A Marionete Vazia',138,184,4],['A Catedral Ambulante',185,165,5],['A Viúva de Vitral',204,148,6],['O Leviatã de Névoa',240,112,7],['O Cálice Invertido',155,177,8],['A Serpente do Eclipse',218,135,9]];
 function createBoss(){const n=s.defeated,entry=archetypes51[n%archetypes51.length],genome=forge.make(entry[3],previousGenome),genes=genome.g,generation=Math.floor(n/archetypes51.length)+1,hp=170+Math.min(1500,n*47+Math.floor(n/5)*70),morph=Math.imul(n+1,2654435761)>>>0,form={crest:morph%5,limbs:3+(morph>>>4)%5,eyeCount:1+(morph>>>9)%4,palette:(morph>>>15)%5,sigil:(morph>>>21)%7},titles=['do Abismo','da Lua Partida','das Cinzas','do Silêncio','do Espelho Negro','da Noite Sem Fim','do Osso Frio'],w=clamp(entry[1]+(genes[3]-2)*9,120,265),h=clamp(entry[2]+(genes[4]-3)*7,100,205);previousGenome=genome;s.boss={x:W/2-w/2,y:s.camera+95,w,h,name:entry[0]+(generation>1?' '+titles[(generation+form.sigil)%titles.length]+' · '+generation:''),kind:entry[3],phase:0,hp,maxHp:hp,attack:3,flash:0,age:0,pattern:0,variant:n,form,genome,ritual:(Math.floor(n/archetypes51.length)+form.sigil)%10};emit('boss')}
 function hurtBoss(d){const b=s.boss;if(!b||s.status!=='playing'||b.flash>0)return;b.hp=Math.max(0,b.hp-d);b.flash=.12;emit('bossHit');if(!b.hp){if(b.phase===2){s.defeated++;s.score+=5000;s.boss=null;s.threats=[];s.nextBoss=s.altitude+240;s.bossRest=6;s.nextSpawn=Math.max(s.nextSpawn,3);if(s.defeated%4===0&&p.hp<p.maxHp){p.hp++;s.healed=(s.healed||0)+1;}const oldTier=tier51();s.power=Math.min(30,s.power+1);p.inv=Math.max(p.inv,2);emit('victory');if(tier51()>oldTier)emit('evolve')}else{b.phase++;b.hp=b.maxHp;b.attack=2.1;b.flash=.85;b.pattern=0;s.threats=[];p.inv=Math.max(p.inv,.85);s.score+=1000;emit('phase')}}}
 function shoot(up,explicitUp=false,down=false){if(!s.unlocked||s.shotWait>0||s.status!=='playing')return false;const tier=tier51();s.shotWait=[.28,.26,.23][tier-1];const vertical=down||up&&(!p.ground||explicitUp),b=s.boss,baseAngle=down?Math.PI/2:vertical?-Math.PI/2:p.facing<0?Math.PI:0;let angle=baseAngle;if(vertical&&!down&&b){const a=Math.atan2(b.y+b.h/2-p.y-p.h/2,b.x+b.w/2-p.x-p.w/2);const diff=Math.atan2(Math.sin(a-baseAngle),Math.cos(a-baseAngle));angle+=clamp(diff,-.19,.19);}for(const spread of tier===1?[0]:tier===2?[0,.16*p.facing]:[0,-.19,.19]){const a=angle+spread,side=spread!==0,sz=side?10:12+(tier-1)*3;s.shots.push({x:p.x+p.w/2-sz/2,y:p.y+p.h/2-sz/2,w:sz,h:sz,vx:Math.cos(a)*(vertical?830:760),vy:Math.sin(a)*(vertical?830:760),ttl:1.6,damage:Math.max(1,Math.round((8+Math.min(s.power,10)*2+Math.max(0,s.power-10)*.85)*(side?.38:1))),tier,side});}emit('shot');if(s.altitude>=700&&s.waveWait<=0){s.waveWait=Math.max(1.15,2.7-s.power*.035);s.waves.push({x:p.x+p.w/2,y:p.y+p.h/2,vx:Math.cos(angle)*420,vy:Math.sin(angle)*420,r:18,age:0,ttl:.84,damage:16+s.power*2,hit:new Set(),bossHit:false});emit('wave516')}return true}
 function spawnEnemy(){
 const root=enemyCaps59.map(n=>Math.floor(random()*n)),pick=()=>{if(!enemyPool.length)return {g:root,q:0};const a=enemyPool[Math.floor(random()*enemyPool.length)],b=enemyPool[Math.floor(random()*enemyPool.length)];return random()<.65&&a.q>b.q?a:b},a=pick(),b=pick(),genes=root.map((v,i)=>random()<.36?v:random()<.5?a.g[i]:b.g[i]);
 for(let k=0;k<2;k++){const i=Math.floor(random()*genes.length);genes[i]=Math.floor(random()*enemyCaps59[i])}
 const entry={g:genes,q:0};enemyPool.push(entry);if(enemyPool.length>96)enemyPool.shift();
 const k=genes[0],side=random()<.5?-1:1,below=random()<.55,maxHp=14+Math.min(100,difficulty()*3)+k*4+genes[9]*2,w=40+genes[4]*5,h=34+genes[5]*4;
 s.enemies.push({x:below?clamp(p.x+rnd(-260,260),0,W-w):side<0?-w-4:W+5,y:below?Math.min(s.camera+H+70,p.y+rnd(160,290)):clamp(p.y+rnd(-185,75),s.camera+250,s.camera+H-60),below,w,h,kind:k,variant49:genes[3]%2,genes,entry,side,age:0,hp:maxHp,maxHp,delay:.85,dir:side<0?1:-1,flank:(++s.enemySerial%2?1:-1),attackClock:2+genes[6]*.35,vx:0,vy:0,windup:0,aim:null});
 }
 function moveEnemy59(b,dt){
 const G=b.genes,speed=Math.min(285,105+difficulty()*7)*(.82+G[6]*.045),dx=p.x-b.x,dy=p.y-b.y,d=Math.max(1,Math.hypot(dx,dy)),mode=G[1],a=b.age;let vx=dx/d*speed,vy=dy/d*speed;
 if(mode===1){vx=b.below?vx*.75:b.dir*speed*.85;vy=b.below?vy:Math.sin(a*3)*25}
 if(mode===2){vx+=Math.sin(a*5)*60;vy+=Math.cos(a*4)*45}
 if(mode===3){const sign=d>120?1:d<75?-1:0;vx=dx/d*speed*sign-dy/d*speed*.6;vy=dy/d*speed*sign+dx/d*speed*.6}
 if(mode===4){const t=a%3.2,k=t<.8?.25:t<1.35?1.4:.75;vx*=k;vy*=k}
 if(mode===5){vx=dx/d*speed*.8+Math.sin(a*3)*35;vy=dy/d*speed*(.55+.45*Math.abs(Math.cos(a*2)))}
 const allies=s.enemies.filter(e=>e!==b&&e.hp>0&&e.age>=e.delay&&Math.hypot(e.x-b.x,e.y-b.y)<260);b.coordinated=s.altitude>500&&allies.length>0;if(b.coordinated){s.coordinatedSteps++;const tx=clamp(p.x+b.flank*(95+G[7]*14),18,W-b.w-18),ty=p.y+(b.below?65:-45),dd=Math.max(1,Math.hypot(tx-b.x,ty-b.y));vx=vx*.65+(tx-b.x)/dd*speed*.35;vy=vy*.65+(ty-b.y)/dd*speed*.35;for(const e of allies){const ex=b.x-e.x,ey=b.y-e.y,dist=Math.hypot(ex,ey);if(dist>0&&dist<58){vx+=ex/dist*(58-dist)*1.6;vy+=ey/dist*(58-dist)*1.6}}}
 b.vx+=(vx-b.vx)*Math.min(1,dt*7);b.vy+=(vy-b.vy)*Math.min(1,dt*7);b.x+=b.vx*dt;b.y+=b.vy*dt;b.attackClock-=dt;
 if(b.windup>0){b.windup-=dt;if(b.windup<=0&&b.aim){if(s.threats.length<65){const angle=b.aim.angle;s.threats.push({x:b.x+b.w/2-7,y:b.y+b.h/2-7,w:14,h:14,vx:Math.cos(angle)*190,vy:Math.sin(angle)*190,kind:'minion59',ttl:3,delay:.18,enemyEntry:b.entry});emit('minionShot')}b.aim=null}}
 else if(G[8]>0&&s.altitude>500&&b.attackClock<=0&&d<380&&s.threats.length<60&&s.time>=s.nextMinionVolley){s.nextMinionVolley=s.time+.70;b.attackClock=4+G[7]*.6;b.windup=.8;b.aim={angle:Math.atan2(dy+(b.coordinated?clamp(p.vy*.12,-60,60):0),dx+(b.coordinated?clamp(p.vx*.18,-70,70):0))};emit('minionWarn')}
 if(over(p,b)){const hp=p.hp;damagePlayer();if(p.hp<hp)b.entry.q=Math.min(1,b.entry.q*.9+.1)}
 }
 // Compose a second inherited attack grammar, with a separate bounded learning archive.
 function hybrid512(b,mode,pattern,px,py){
  if((b.phase===0&&s.defeated<2)||pattern===0||s.threats.length>47)return;
  const g=b.genome.g,variant=(g[15]+g[23]+pattern)%4,candidates=[g[1]%5,g[9]%5,g[20]%5,g[21]%5],fallback=candidates[(pattern+g[13])%4];
  let type=fallback;if(pattern%3===2){let best=-1;for(const k of candidates){const entry=comboArchive.find(v=>v.key===mode+':'+k+':'+variant),score=entry?(entry.h+1)/(entry.n+4):.24;if(score>best){best=score;type=k}}}
  const key=mode+':'+type+':'+variant;let entry=comboArchive.find(v=>v.key===key);if(!entry){entry={key,n:0,h:0};comboArchive.push(entry);if(comboArchive.length>96)comboArchive.shift()}
  if(entry.n>=10000){entry.n=Math.floor(entry.n/2);entry.h=Math.min(entry.n,Math.floor(entry.h/2))}entry.n++;
  const token={entry,hit:false},speed=155+b.phase*22+variant*9,delay=1.25+variant*.11;
  let added=0;const add=(x,y,vx,vy,kind,extra=0,curve=0)=>{if(s.threats.length>=56||Math.hypot(x+9-px,y+9-py)<110)return;s.threats.push({x,y,w:18,h:18,vx,vy,kind,ttl:5,delay:delay+extra,curve,combo:token});added++};
  const side=(pattern+g[13])%2?1:-1,edge=side===1?8:W-26,other=side===1?W-26:8;
  if(type===0){ // Crossfire, with vertically offset entry lines.
   add(edge,clamp(py-100,s.camera+16,s.camera+H-26),side*speed,25,'cross512');
   add(other,clamp(py+100,s.camera+16,s.camera+H-26),-side*speed,-25,'cross512',.28);
  }else if(type===1){ // Rising shards, spread apart.
   for(const k of [-1,1])add(clamp(px+k*(95+variant*12),18,W-36),clamp(py+190,s.camera+H*.55,s.camera+H-20),-k*36,-speed,'rise512',k===1?.23:0);
  }else if(type===2){ // Delayed curved fan.
   const x=b.x+b.w/2-9,y=b.y+b.h-5,aim=Math.atan2(py-y,px-x);
   for(const k of [-1,1]){const a=aim+k*.34;add(x,y,Math.cos(a)*speed,Math.sin(a)*speed,'curve512',k===1?.20:0,k*(16+variant*8))}
  }else if(type===3){ // Open lane in descending rain.
   for(const k of [-1,1])add(clamp(px+k*(130+variant*16),12,W-30),s.camera+18,0,speed+30,'veil512',k===1?.25:0);
  }else{ // Staggered angled lances.
   add(edge,clamp(py+145,s.camera+22,s.camera+H-28),side*speed,-speed*.42,'lance512');
   add(edge,clamp(py-145,s.camera+22,s.camera+H-28),side*speed,speed*.42,'lance512',.32);
  }
  if(added){s.hybridVolleys++;emit('hybrid512')}else{entry.n--;if(entry.n===0){const at=comboArchive.indexOf(entry);if(at>=0)comboArchive.splice(at,1)}}
 }
 function react515(q){
  if(q.reacted||(!q.combo&&!q.learn)||!s.boss||s.boss.phase<1||s.time<(s.nextReaction||0))return;
  const b=s.platforms.find(b=>!b.safe&&b.solid!==false&&b.structure&&b.reactionUntil<=s.time&&q.x+q.w>b.x&&q.x<b.x+b.w&&q.y+q.h>b.y&&q.y<b.y+b.h);
  if(!b)return;q.reacted=true;b.reactionStart=s.time;b.reactionUntil=s.time+2.15;s.nextReaction=s.time+.65;s.reactions++;emit('reaction515');
 }
 function step(dt,input={}){
  if(s.status!=='playing')return;dt=clamp(dt,0,1/30);s.time+=dt;s.events.length=0;airborne+=(Number(!p.ground)-airborne)*dt*.7;moving+=(Math.abs(p.vx)/390-moving)*dt*.7;p.inv=Math.max(0,p.inv-dt);s.shotWait=Math.max(0,s.shotWait-dt);s.waveWait=Math.max(0,s.waveWait-dt);
  p.frozen=Math.max(0,p.frozen-dt);const priorGround=p.ground,priorId=s.lastPlatform;
  for(const b of s.platforms){const ox=b.x,oy=b.y,ow=b.w,wasWarning=b.warning;b.prevY=oy;b.prevX=ox;b.prevW=ow;b.prevSolid=b.solid;platformState57(b);if(!b.safe&&b.warning&&!wasWarning&&Math.abs(b.x+b.w/2-p.x-p.w/2)<130&&Math.abs(b.y-p.y-p.h)<100&&s.time>(s.platformSoundAt||0)){s.platformSoundAt=s.time+.65;emit('platformWarn')}if(priorGround&&priorId===b.id){if(b.solid){p.x=clamp(p.x+b.x-ox+(b.w-ow)/2,0,W-p.w);p.y+=b.y-oy;if(!support59(b,p.x,p.x+p.w)){p.ground=false;s.coyote=0}}else{p.ground=false;s.coyote=0}}for(const item of s.bonuses)if(item.platform===b.id){item.x+=b.x-ox+(b.w-ow)/2;item.y+=b.y-oy}}
  const dir=Number(!!input.right)-Number(!!input.left);if(dir)p.facing=dir;p.vx=dir*(p.frozen>0?175:390);
  s.coyote=p.ground?.085:Math.max(0,s.coyote-dt);s.jumpBuffer=Math.max(0,s.jumpBuffer-dt);if(input.jump&&!s.jumpHeld)s.jumpBuffer=.12;if(s.jumpBuffer>0&&(p.ground||s.coyote>0)){p.vy=-850;p.ground=false;s.coyote=0;s.jumpBuffer=0;emit('jump')}s.jumpHeld=!!input.jump;
  if(input.fire)shoot(!!input.up||!!input.jump,!!input.aimUp,!!input.down);
  const oldY=p.y,groundBefore=p.ground;p.x=clamp(p.x+p.vx*dt,0,W-p.w);p.vy+=1350*dt;p.y+=p.vy*dt;p.ground=false;
  if(p.vy>=0){let landing=null,best=Infinity;for(const b of s.platforms){if(!support59(b,p.x,p.x+p.w))continue;const previous=groundBefore&&priorId===b.id?b.y:(b.prevY??b.y),before=oldY+p.h-previous,after=p.y+p.h-b.y;if(before<=.7&&after>=0&&after-before>0){const hit=clamp(-before/(after-before),0,1);if(hit<best){best=hit;landing=b}}}if(landing){p.ground=groundBefore;land57(landing);}}
  s.altitude=Math.max(s.altitude,START_Y-p.y);const realm=Math.floor(s.altitude/850);if(realm!==s.realm){s.realm=realm;s.architecture=architecture510(architectureSeed,realm);s.climate=climate515(s.architecture);emit('realm')}s.level=difficulty();s.highCamera=Math.min(s.highCamera,p.y-H*.62);s.camera=clamp(p.y-H*.62,s.highCamera,Math.min(0,s.highCamera+360));generate();
  s.platforms=s.platforms.filter(b=>b.y<s.highCamera+H+580||b.id===s.lastPlatform);
  if(p.y>s.highCamera+H+330){p.inv=0;damagePlayer();if(s.status!=='playing')return;const b=s.platforms.filter(b=>b.safe&&b.solid!==false&&b.y>=s.highCamera+H*.48&&b.y<s.highCamera+H*.86).sort((a,b)=>b.y-a.y)[0]||s.platforms.find(b=>b.id===s.lastPlatform&&b.solid!==false);if(b){p.x=clamp(b.x+b.w/2-p.w/2,0,W-p.w);p.y=b.y-p.h;p.vy=0;p.ground=true;s.lastPlatform=b.id;}}
  if(!s.unlocked&&s.altitude>=260){s.unlocked=true;s.power=Math.max(1,s.power);emit('unlock')}
  s.bossRest=Math.max(0,s.bossRest-dt);if(!s.boss&&s.altitude>=s.nextBoss&&s.bossRest<=0)createBoss();
  if(s.boss){const b=s.boss;b.age+=dt;b.flash=Math.max(0,b.flash-dt);const motion=b.genome.g[12],clock=b.age*(.55+b.phase*.17),range=Math.min(195,100+b.phase*45),wave=motion===1?Math.sin(clock)*.75+Math.sin(clock*2)*.25:motion===2?Math.sin(clock*.72):motion===3?Math.sin(clock)*Math.cos(clock*.32):motion===4?Math.sin(clock*1.35):Math.sin(clock);b.x=clamp(W/2-b.w/2+wave*range,18,W-b.w-18);b.y=s.camera+90+Math.sin(b.age*(motion===2?.65:1.3))*(motion===3?34:14)+(b.genome.g[13]-3)*2;
   b.attack-=dt;if(b.attack<=0){b.attack=Math.max(1.65,[3.8,2.95,2.25][b.phase]-Math.min(.65,s.defeated*.025));const pattern=b.pattern++,context=Number(airborne>.55)*2+Number(moving>.48);const mode=forge.choose(b.genome,context,pattern,b.kind),token=forge.attempt(context,mode);const add=(x,y,vx,vy,kind,delay)=>{if(s.threats.length<56)s.threats.push({x,y,w:18,h:18,vx,vy,kind,ttl:5,delay:Math.max(.75,delay),learn:token,genomeId:b.genome.id,curve:(b.genome.g[22]-3)*8})};
   const cx=b.x+b.w/2-9,cy=b.y+b.h-5,px=p.x+p.w/2,py=p.y+p.h/2;
   const speed=145+b.phase*32+(b.genome.g[14]-2)*4+Math.min(55,s.defeated*2),aim=Math.atan2(py-cy,px-cx);
   if(mode===0){const n=2+b.phase;for(let i=0;i<n;i++){const angle=aim+(i-(n-1)/2)*.28;add(cx,cy,Math.cos(angle)*speed,Math.sin(angle)*speed,'eye',.85)}emit('warning')}
   else if(mode===1){const n=4+b.phase;for(let i=0;i<n;i++){const angle=Math.PI*(.10+.80*i/(n-1));add(cx,cy,Math.cos(angle)*speed,Math.sin(angle)*speed,'gear',.95+i*.06)}emit('warning')}
   else if(mode===2){const center=clamp(px,90,W-90);for(let i=-1-b.phase;i<=1+b.phase;i++)add(clamp(center+i*55,12,W-24),s.camera+24,0,180+b.phase*30,'rain',1.05);emit('rain')}
   else if(mode===3){const side=pattern%2?1:-1;for(let i=0;i<2+b.phase;i++)add(side===1?-16:W-2,py-50+i*62,side*(205+b.phase*20),0,'feather',.9+i*.12);emit('sweep')}
   else if(mode===4){for(let i=0;i<3+b.phase;i++){const x=clamp(px+(i%2?1:-1)*(72+Math.floor(i/2)*66),18,W-30),angle=Math.atan2(py-(s.camera+H*.32),px-x);add(x,s.camera+H*.32,Math.cos(angle)*speed,Math.sin(angle)*speed,'thread',1.15+i*.13)}emit('warning')}
   else if(mode===5){for(let i=0;i<4+b.phase;i++){const x=35+i*(W-90)/(3+b.phase);if(Math.abs(x-px)<58)continue;add(x,s.camera+16,0,210+b.phase*15,'bell',1.3)}emit('rain')}
   else if(mode===6){for(let i=0;i<3+b.phase;i++){const angle=aim+(i-(2+b.phase)/2)*.22;add(cx,cy,Math.cos(angle)*(speed+25),Math.sin(angle)*(speed+25),'sigil',1.1+i*.08)}emit('warning')}
   else if(mode===7){const side=pattern%2?1:-1;for(let i=0;i<3+b.phase;i++){const y=clamp(py-110+i*72,s.camera+130,s.camera+H-40);add(side===1?0:W-18,y,side*(150+b.phase*30),Math.sin(i*1.7)*65,'mist',1.15+i*.14)}emit('sweep')}
   else if(mode===8){for(let i=0;i<4+b.phase;i++){const angle=Math.PI*(.18+.64*i/(3+b.phase));add(cx,cy,Math.cos(angle)*(speed+35),Math.sin(angle)*(speed+35),'chalice',.9+i*.15)}emit('warning')}
   else{const n=4+b.phase;for(let i=0;i<n;i++){const x=clamp(px+(i-(n-1)/2)*90,15,W-33);add(x,s.camera+22,Math.sin(i*2.2)*55,190+b.phase*25,'eclipse',1.15+i*.16)}emit('rain')}
   hybrid512(b,mode,pattern,px,py);
   }}

  s.nextSpawn-=dt;if(s.nextSpawn<=0){const limit=s.boss?Math.min(8,3+Math.floor(s.defeated/3)):Math.min(13,5+Math.floor(s.defeated/2));if(s.enemies.length<limit&&s.bossRest<=0)spawnEnemy();s.nextSpawn=(s.boss?Math.max(1.65,3.55-s.defeated*.10):Math.max(.90,2.9/(1+(difficulty()-1)*.14)))+rnd(.15,.65)}
  for(const b of s.enemies){b.age+=dt;if(b.age<b.delay)continue;moveEnemy59(b,dt)}
  for(const q of s.threats){q.ttl-=dt;if(q.ttl<=0)continue;if(q.delay>0){q.delay-=dt;continue}q.vx=clamp(q.vx+(q.curve||0)*dt,-290,290);q.x+=q.vx*dt;q.y+=q.vy*dt;react515(q);if(over(p,q)){const hp=p.hp;damagePlayer();if(p.hp<hp){forge.reward(q.learn,q.genomeId);if(q.enemyEntry)q.enemyEntry.q=Math.min(1,q.enemyEntry.q*.9+.1);if(q.combo&&!q.combo.hit){q.combo.hit=true;q.combo.entry.h=Math.min(q.combo.entry.n,q.combo.entry.h+1);}}q.ttl=0}}
  if(s.status!=='playing')return;
  for(const q of s.shots){q.ttl-=dt;q.x+=q.vx*dt;q.y+=q.vy*dt;if(q.ttl<=0)continue;const b=s.enemies.find(b=>b.hp>0&&b.age>=b.delay&&over(q,b));if(b){b.hp-=q.damage;q.ttl=0;if(b.hp<=0){s.kills++;s.score+=100;emit('kill');if(random()<.065)s.bonuses.push({x:clamp(b.x,0,W-20),y:b.y,w:20,h:22,kind:random()<.28?'life':'power',ttl:9});}continue}if(s.boss&&over(q,s.boss)){hurtBoss(q.damage);q.ttl=0}}
  // Onda arcana: colisão circular crescente, uma vez por inimigo/guardião.
  for(const q of s.waves){q.age+=dt;q.ttl-=dt;q.x+=q.vx*dt;q.y+=q.vy*dt;q.r=18+q.age*105+Math.min(24,s.power);
   if(q.ttl<=0)continue;const hits=b=>{const x=clamp(q.x,b.x,b.x+b.w),y=clamp(q.y,b.y,b.y+b.h);return Math.hypot(q.x-x,q.y-y)<=q.r};
   for(const b of s.enemies){if(b.hp<=0||b.age<b.delay||q.hit.has(b)||!hits(b))continue;q.hit.add(b);b.hp-=q.damage;s.waveHits++;if(b.hp<=0){s.kills++;s.score+=100;emit('kill');if(random()<.18)s.bonuses.push({x:clamp(b.x,0,W-20),y:b.y,w:20,h:22,kind:random()<.45?'life':'power',ttl:9});}}
   if(s.boss&&!q.bossHit&&hits(s.boss)&&s.boss.flash<=0){q.bossHit=true;s.waveHits++;hurtBoss(q.damage)}
  }
  s.waves=s.waves.filter(q=>q.ttl>0&&q.y>s.camera-180&&q.y<s.camera+H+180&&q.x>-180&&q.x<W+180);
  s.enemies=s.enemies.filter(b=>b.hp>0&&b.age<15&&b.x>-100&&b.x<W+100&&b.y>s.camera-250&&b.y<s.camera+H+250);
  s.shots=s.shots.filter(q=>q.ttl>0&&q.x>-30&&q.x<W+30&&q.y>s.camera-160&&q.y<s.camera+H+160);s.threats=s.threats.filter(q=>q.ttl>0&&q.y<s.camera+H+200&&q.x>-100&&q.x<W+100);
  if(s.status!=='playing')return;
  s.bonuses=s.bonuses.filter(b=>{if(b.ttl!==undefined)b.ttl-=dt;if(over(p,b)){collect(b);return false}return b.y<s.highCamera+H+580&&(b.ttl===undefined||b.ttl>0)});s.level=difficulty();
 }
 return {s,step,shoot,hurtBoss,damagePlayer,collect,generate,tier51,heritage:()=>({...forge.snapshot(),platformPool:platformPool.map(g=>g.slice()),enemyPool:enemyPool.map(v=>({g:v.g.slice(),q:v.q})),comboArchive:comboArchive.map(v=>({...v}))})};
}
