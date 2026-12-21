function simulationCore(C,P){
 const bounded=(x,n,a,b)=>{if(typeof x!=="number"||!Number.isFinite(x)||x<a||x>b)throw Error("Valor inválido: "+n);return x;};
 function value(s,type){
  if(typeof s!=="string"||!["resistor","battery"].includes(type))throw Error("Tipo ou valor de componente inválido.");
  const m=/^\s*(\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?)\s*(k|K|M|m|u|µ|n)?\s*(Ω|ohms?|V)?\s*$/.exec(s);
  if(!m)throw Error("Valor não reconhecido: "+s);
  const unit=m[3]||"",factors={"":1,k:1e3,K:1e3,M:1e6,m:1e-3,u:1e-6,µ:1e-6,n:1e-9};
  if((type==="resistor"&&unit&&!/^(Ω|ohms?)$/.test(unit))||(type==="battery"&&unit!=="V"&&unit!==""))throw Error("Unidade incompatível: "+s);
  return bounded(Number(m[1].replace(",","."))*factors[m[2]||""],type,type==="resistor"?.001:0,type==="resistor"?1e9:1000);
 }
 function linear(A,b){
  const n=b.length,rows=A.map((r,i)=>[...r,b[i]]);
  for(let k=0;k<n;k++){let pivot=k,best=0;
   for(let i=k;i<n;i++){const scale=Math.max(...rows[i].slice(k,n).map(Math.abs)),ratio=scale?Math.abs(rows[i][k])/scale:0;if(ratio>best){best=ratio;pivot=i;}}
   if(best<1e-12||Math.abs(rows[pivot][k])<1e-15)throw Error("Sistema singular ou mal condicionado.");
   [rows[k],rows[pivot]]=[rows[pivot],rows[k]];
   for(let i=k+1;i<n;i++){const f=rows[i][k]/rows[k][k];rows[i][k]=0;for(let j=k+1;j<=n;j++)rows[i][j]-=f*rows[k][j];}
  }
  const x=Array(n).fill(0);for(let i=n-1;i>=0;i--){let s=rows[i][n];for(let j=i+1;j<n;j++)s-=rows[i][j]*x[j];x[i]=s/rows[i][i];}
  if(x.some(v=>!Number.isFinite(v)))throw Error("Resultado não finito.");
  for(let i=0;i<n;i++){const terms=A[i].map((v,j)=>v*x[j]);if(Math.abs(terms.reduce((s,v)=>s+v,0)-b[i])>1e-8*Math.max(1,Math.abs(b[i]),terms.reduce((s,v)=>s+Math.abs(v),0)))throw Error("Resíduo numérico excessivo.");}return x;
 }
 function branchModel(x){
  if(x.type==="led"||x.type==="diode"){
   const v=x.value.trim(),vf=x.type==="led"&&v.toLowerCase()==="vermelho"?2:x.type==="diode"&&v.toUpperCase()==="1N4148"?.7:value(v,"battery");
   if(vf<=0||vf>20)throw Error("Limiar de diodo deve estar entre 0 e 20 V.");
   return {value:vf,nonlinear:true};
  }
  if(x.type==="switch"){const v=x.value.trim().toLowerCase();if(!["aberto","fechado"].includes(v))throw Error("Botão: informe Aberto ou Fechado.");return {value:v==="fechado"?.01:1e9};}
  return {value:value(x.value,x.type)};
 }
 function dc(project){
  const p=P.read(project),d=p.circuit,net=C.networks(d),lookup=new Map();
  net.nets.forEach((group,i)=>group.forEach(k=>lookup.set(k,i)));
  const unsupported=d.parts.filter(x=>!["resistor","battery","breadboard","led","diode","switch"].includes(x.type));
  if(unsupported.length)throw Error("Modelo DC não disponível para: "+unsupported.map(x=>x.id+" "+x.name).join(", "));
  const branches=d.parts.filter(x=>x.type!=="breadboard").map(x=>({id:x.id,type:x.type,a:lookup.get(C.key(x.id,x.type==="battery"?"+":["led","diode"].includes(x.type)?"A":"1")),b:lookup.get(C.key(x.id,x.type==="battery"?"-":["led","diode"].includes(x.type)?"K":"2")),...branchModel(x)}));
  const sources=branches.filter(x=>x.type==="battery");if(!sources.length)throw Error("Adicione uma fonte DC.");if(sources.some(x=>x.a===x.b))throw Error("Fonte em curto direto.");
  const ref=sources[0].b,active=[...new Set(branches.flatMap(x=>[x.a,x.b]))].sort((a,b)=>a-b);
  if(active.length+sources.length>150)throw Error("Limite experimental de 150 incógnitas.");
  const reach=new Set([ref]);let changed=true;while(changed){changed=false;for(const x of branches){if(reach.has(x.a)&&!reach.has(x.b)){reach.add(x.b);changed=true;}if(reach.has(x.b)&&!reach.has(x.a)){reach.add(x.a);changed=true;}}}
  if(active.some(x=>!reach.has(x)))throw Error("Ramo flutuante ou desconectado.");
  const nodes=active.filter(x=>x!==ref),idx=new Map(nodes.map((x,i)=>[x,i])),n=nodes.length+sources.length,diodes=branches.filter(x=>x.nonlinear),state=new Map(diodes.map(x=>[x.id,false])),si=new Map(sources.map((x,i)=>[x.id,nodes.length+i]));
  let sol,iterations=0;const visited=new Set(),offG=1e-9,onG=.1;
  const voltage=i=>i===ref?0:sol[idx.get(i)];
  function conductance(x){return x.nonlinear?(state.get(x.id)?onG:offG):1/x.value;}
  function offset(x){return x.nonlinear&&state.get(x.id)?-(onG-offG)*x.value:0;}
  for(;;){
   const signature=diodes.map(x=>state.get(x.id)?"1":"0").join("");
   if(visited.has(signature)||iterations>=64)throw Error("Modelo de diodo não convergiu; nenhum resultado parcial foi publicado.");
   visited.add(signature);iterations++;
   const A=Array.from({length:n},()=>Array(n).fill(0)),b=Array(n).fill(0),stamp=(i,j,v)=>{if(i!==undefined&&j!==undefined)A[i][j]+=v;};
   for(const x of branches.filter(x=>x.type!=="battery")){
    const i=idx.get(x.a),j=idx.get(x.b),g=conductance(x),k=offset(x);stamp(i,i,g);stamp(j,j,g);stamp(i,j,-g);stamp(j,i,-g);
    if(i!==undefined)b[i]-=k;if(j!==undefined)b[j]+=k;
   }
   sources.forEach((x,k)=>{const i=idx.get(x.a),j=idx.get(x.b),s=nodes.length+k;stamp(i,s,1);stamp(j,s,-1);stamp(s,i,1);stamp(s,j,-1);b[s]=x.value;});
   sol=linear(A,b);let changed=false;
   for(const x of diodes){const v=voltage(x.a)-voltage(x.b),old=state.get(x.id),next=Math.abs(v-x.value)<=1e-10?old:v>x.value;if(next!==old){state.set(x.id,next);changed=true;}}
   if(!changed)break;
  }
  const parts=branches.map(x=>{const voltageV=voltage(x.a)-voltage(x.b),currentA=x.type==="battery"?sol[si.get(x.id)]:conductance(x)*voltageV+offset(x);return {id:x.id,type:x.type,voltageV,currentA,powerW:voltageV*currentA,...(x.nonlinear?{state:state.get(x.id)?"conduction":"leakage",thresholdV:x.value}:x.type==="switch"?{state:x.value===.01?"closed":"open"}:{})};});
  const balanceW=parts.reduce((s,x)=>s+x.powerW,0);
  if(!Number.isFinite(balanceW)||Math.abs(balanceW)>1e-7*Math.max(1,parts.reduce((s,x)=>s+Math.abs(x.powerW),0)))throw Error("Balanço de potência inconsistente.");
  return {model:diodes.length?"dc-piecewise-mna-v1":"dc-linear-mna-v1",iterations,project:p.name,reference:net.nets[ref],nets:active.map(i=>({pins:net.nets[i],voltageV:voltage(i)})),parts,balanceW,ignoredIsolatedNets:net.nets.length-active.length,limitations:"DC: fontes ideais, resistores, botões (0,01 Ω fechado / 1 GΩ aberto) e diodos/LEDs por segmentos lineares (10 Ω em condução / 1 GΩ em fuga). Limiar aproximado; sem ruptura reversa, temperatura, brilho, firmware ou limites físicos. Corrente positiva do primeiro para o segundo terminal; potência negativa indica fornecimento.",fabricationReady:false};
 }
 function dividerExample(){const d=C.fresh(),v=C.add(d,"battery",30,55),r1=C.add(d,"resistor",350,55),r2=C.add(d,"resistor",350,250);r1.value="1 kΩ";r2.value="2 kΩ";C.wire(d,v.id+":+",r1.id+":1");C.wire(d,r1.id+":2",r2.id+":1");C.wire(d,r2.id+":2",v.id+":-");return P.create(d,"Divisor DC — sem Arduino");}
 function ledExample(){const d=C.fresh(),v=C.add(d,"battery",30,55),r=C.add(d,"resistor",350,55),l=C.add(d,"led",350,250);C.wire(d,v.id+":+",r.id+":1");C.wire(d,r.id+":2",l.id+":A");C.wire(d,l.id+":K",v.id+":-");return P.create(d,"LED DC — sem Arduino");}
 function capacitance(text){
  if(typeof text!=="string")throw Error("Capacitância textual necessária.");
  const m=/^\s*(\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?)\s*(m|u|µ|μ|n|p)?\s*F\s*$/.exec(text);
  if(!m)throw Error("Capacitância inválida: use F, mF, uF, µF, nF ou pF.");
  return bounded(Number(m[1].replace(",","."))*({"":1,m:1e-3,u:1e-6,"µ":1e-6,"μ":1e-6,n:1e-9,p:1e-12}[m[2]||""]),"capacitância (F)",1e-12,1);
 }
 function inductance(text){
  if(typeof text!=="string")throw Error("Indutância textual necessária.");
  const m=/^\s*(\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?)\s*(m|u|µ|μ|n)?\s*H\s*$/.exec(text);
  if(!m)throw Error("Indutância inválida: use H, mH, uH, µH ou nH.");
  return bounded(Number(m[1].replace(",","."))*({"":1,m:1e-3,u:1e-6,"µ":1e-6,"μ":1e-6,n:1e-9}[m[2]||""]),"indutância (H)",1e-9,100);
 }
 function rlcExample(){
  const d=C.fresh(),v=C.add(d,"battery",30,55),r=C.add(d,"resistor",350,55),l=C.add(d,"inductor",650,55),cap=C.add(d,"capacitor",650,300);
  r.value="10 Ω";l.value="100 mH";cap.value="100 µF";
  C.wire(d,v.id+":+",r.id+":1");C.wire(d,r.id+":2",l.id+":1");C.wire(d,l.id+":2",cap.id+":1");C.wire(d,cap.id+":2",v.id+":-");return P.create(d,"RLC série — resposta ao degrau");
 }
 function transientExample(){
  const d=C.fresh(),v=C.add(d,"battery",30,55),r=C.add(d,"resistor",350,55),c=C.add(d,"capacitor",350,250);
  r.value="1 kΩ";c.value="1000 µF";C.wire(d,v.id+":+",r.id+":1");C.wire(d,r.id+":2",c.id+":1");C.wire(d,c.id+":2",v.id+":-");return P.create(d,"Carga RC montada — τ = 1 s");
 }
 function motorParameters(text){
  if(typeof text!=="string")throw Error("Parâmetros textuais do motor necessários.");
  const limits={R:[.01,1e6],L:[1e-6,100],K:[1e-6,100],J:[1e-8,100],B:[0,100],D:[0,100]},out={};
  for(const field of text.split(";")){
   const m=/^\s*([RLKJBD])\s*=\s*(\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?)\s*$/.exec(field);
   if(!m||Object.hasOwn(out,m[1]))throw Error("Motor: use R=2;L=0.02;K=0.05;J=0.001;B=0.001;D=0.002 (SI).");
   out[m[1]]=bounded(Number(m[2].replace(",",".")),m[1],...limits[m[1]]);
  }
  if(Object.keys(out).length!==6)throw Error("Informe R, L, K, J, B e D no motor.");
  return out;
 }
 function motorExample(){
  const d=C.fresh(),v=C.add(d,"battery",30,55),m=C.add(d,"motor",350,55);
  C.wire(d,v.id+":+",m.id+":1");C.wire(d,m.id+":2",v.id+":-");return P.create(d,"Motor DC com carga viscosa");
 }
 function gearParameters(g){
  if(!g||typeof g!=="object"||Array.isArray(g)||Object.keys(g).length!==5||Object.keys(g).some(k=>!["motorId","teethIn","teethOut","inertia","drag"].includes(k))||typeof g.motorId!=="string"||!/^p[1-9][0-9]{0,5}$/.test(g.motorId))throw Error("Configuração de transmissão inválida.");
  const teethIn=bounded(g.teethIn,"dentes de entrada",8,200),teethOut=bounded(g.teethOut,"dentes de saída",8,200);
  if(!Number.isInteger(teethIn)||!Number.isInteger(teethOut))throw Error("Dentes devem ser inteiros.");
  return {motorId:g.motorId,teethIn,teethOut,inertia:bounded(g.inertia,"inércia de saída",0,100),drag:bounded(g.drag,"carga viscosa de saída",0,100),ratio:teethOut/teethIn};
 }
 function pwmParameters(p,steps){
  if(!p||typeof p!=="object"||Array.isArray(p)||Object.keys(p).length!==5||Object.keys(p).some(k=>!["sourceId","duty","periodSteps","direction","reverseStep"].includes(k))||typeof p.sourceId!=="string"||!/^p[1-9][0-9]{0,5}$/.test(p.sourceId))throw Error("Configuração PWM inválida.");
  const duty=bounded(p.duty,"ciclo ativo",0,1),periodSteps=bounded(p.periodSteps,"passos por período",4,1000);
  if(!Number.isInteger(periodSteps)||![-1,1].includes(p.direction)||!(p.reverseStep===null||Number.isInteger(p.reverseStep)&&p.reverseStep>=1&&p.reverseStep<steps))throw Error("Período, direção ou instante de inversão inválido.");
  return {sourceId:p.sourceId,duty,periodSteps,direction:p.direction,reverseStep:p.reverseStep};
 }
 function pwmAt(p,k,voltage){
  const fraction=Math.max(0,Math.min(1,p.duty*p.periodSteps-(k-1)%p.periodSteps)),sign=p.direction*(p.reverseStep!==null&&k>p.reverseStep?-1:1);
  return {fraction,voltageV:sign*voltage*fraction};
 }
 function pidParameters(p){
  const keys=["sourceId","motorId","targetRpm","kp","ki","kd","countsPerRev"];
  if(!p||typeof p!=="object"||Array.isArray(p)||Object.keys(p).length!==keys.length||keys.some(k=>!Object.hasOwn(p,k))||![p.sourceId,p.motorId].every(x=>typeof x==="string"&&/^p[1-9][0-9]{0,5}$/.test(x)))throw Error("Configuração PID inválida.");
  const countsPerRev=bounded(p.countsPerRev,"contagens por volta",1,100000);
  if(!Number.isInteger(countsPerRev))throw Error("Contagens por volta devem ser inteiras.");
  return {sourceId:p.sourceId,motorId:p.motorId,targetRpm:bounded(p.targetRpm,"alvo RPM",-100000,100000),kp:bounded(p.kp,"Kp",0,1000),ki:bounded(p.ki,"Ki",0,1000),kd:bounded(p.kd,"Kd",0,1000),countsPerRev};
 }
 function encoderCount(angle,cpr){
  const value=angle*cpr/(2*Math.PI),count=Math.round(value);
  if(!Number.isSafeInteger(count))throw Error("Contagem de encoder fora da precisão inteira.");
  return count;
 }
 function pidStep(p,state,measured,dt){
  const error=p.targetRpm-measured,derivative=(measured-state.measured)/dt;
  const candidate=state.integral+p.ki*error*dt,raw=p.kp*error+candidate-p.kd*derivative;
  const integral=(raw>1&&error>0||raw< -1&&error<0)?state.integral:candidate;
  const command=Math.max(-1,Math.min(1,p.kp*error+integral-p.kd*derivative));
  if(![error,derivative,integral,command].every(Number.isFinite))throw Error("Estado PID não finito.");
  return {error,integral,measured,command};
 }
 function robotParameters(r){
  const keys=["leftId","rightId","radiusM","trackM","leftFactor","rightFactor"];
  if(!r||typeof r!=="object"||Array.isArray(r)||Object.keys(r).length!==keys.length||keys.some(k=>!Object.hasOwn(r,k))||![r.leftId,r.rightId].every(x=>typeof x==="string"&&/^p[1-9][0-9]{0,5}$/.test(x))||r.leftId===r.rightId)throw Error("Selecione dois motores distintos.");
  const leftFactor=bounded(r.leftFactor,"fator esquerdo",-100,100),rightFactor=bounded(r.rightFactor,"fator direito",-100,100);
  if(Math.abs(leftFactor)<.0001||Math.abs(rightFactor)<.0001)throw Error("Fator de roda não pode ser zero.");
  return {leftId:r.leftId,rightId:r.rightId,radiusM:bounded(r.radiusM,"raio de roda",.001,10),trackM:bounded(r.trackM,"bitola",.001,100),leftFactor,rightFactor};
 }
 function wheelDriveParameters(o,robot,steps){
  const keys=["leftSource","rightSource","segments"];
  if(!robot||!o||typeof o!=="object"||Array.isArray(o)||Object.keys(o).length!==3||keys.some(k=>!Object.hasOwn(o,k))||![o.leftSource,o.rightSource].every(x=>typeof x==="string"&&/^p[1-9][0-9]{0,5}$/.test(x))||o.leftSource===o.rightSource||!Array.isArray(o.segments)||!o.segments.length||o.segments.length>32)throw Error("Controle diferencial: duas fontes distintas e até 32 segmentos.");
  let previous=0;
  const segments=o.segments.map(x=>{if(!x||typeof x!=="object"||Array.isArray(x)||Object.keys(x).length!==3||!["until","left","right"].every(k=>Object.hasOwn(x,k))||!Number.isInteger(x.until)||x.until<=previous||x.until>steps)throw Error("Segmentos devem ter fim inteiro crescente.");previous=x.until;return {until:x.until,left:bounded(x.left,"comando esquerdo",-1,1),right:bounded(x.right,"comando direito",-1,1)};});
  if(previous!==steps)throw Error("O último segmento deve terminar no total de intervalos.");
  return {leftSource:o.leftSource,rightSource:o.rightSource,segments};
 }
 function navigationParameters(n,robot,steps){
  const keys=["leftSource","rightSource","waypoints","maxSpeedMps","toleranceM"];
  if(!robot||!n||typeof n!=="object"||Array.isArray(n)||Object.keys(n).length!==keys.length||keys.some(k=>!Object.hasOwn(n,k))||!Array.isArray(n.waypoints)||!n.waypoints.length||n.waypoints.length>32)throw Error("Navegação exige robô e 1 a 32 destinos.");
  const drive=wheelDriveParameters({leftSource:n.leftSource,rightSource:n.rightSource,segments:[{until:steps,left:1,right:1}]},robot,steps);
  const waypoints=n.waypoints.map(p=>{if(!p||typeof p!=="object"||Array.isArray(p)||Object.keys(p).length!==2||!Object.hasOwn(p,"xM")||!Object.hasOwn(p,"zM"))throw Error("Destino inválido.");return {xM:bounded(p.xM,"X do destino",-10000,10000),zM:bounded(p.zM,"Z do destino",-10000,10000)};});
  return {leftSource:drive.leftSource,rightSource:drive.rightSource,waypoints,maxSpeedMps:bounded(n.maxSpeedMps,"velocidade desejada",.001,10),toleranceM:bounded(n.toleranceM,"tolerância",.001,10)};
 }
 function planRoute(n,e,options){
  if(!n||!e||!options||typeof options!=="object"||Array.isArray(options)||Object.keys(options).length!==1||!Object.hasOwn(options,"marginM"))throw Error("Planejamento exige navegação, cenário e margem.");
  if(e.obstacles.length>16||n.waypoints.length>8)throw Error("Planejador: até 16 obstáculos e 8 destinos.");
  const marginM=bounded(options.marginM,"margem da rota",0,100),padding=e.bodyRadiusM+marginM+n.toleranceM,epsilon=.001;
  const boxes=e.obstacles.map(b=>({minX:b.minX-padding,maxX:b.maxX+padding,minZ:b.minZ-padding,maxZ:b.maxZ+padding}));
  const inside=p=>boxes.some(b=>p.xM>=b.minX&&p.xM<=b.maxX&&p.zM>=b.minZ&&p.zM<=b.maxZ);
  const visible=(a,b)=>!boxes.some(o=>rayBox(a.xM,a.zM,b.xM-a.xM,b.zM-a.zM,o,1)!==null);
  const corners=boxes.flatMap(b=>[{xM:b.minX-epsilon,zM:b.minZ-epsilon},{xM:b.minX-epsilon,zM:b.maxZ+epsilon},{xM:b.maxX+epsilon,zM:b.minZ-epsilon},{xM:b.maxX+epsilon,zM:b.maxZ+epsilon}]).filter(p=>!inside(p));
  const waypoints=[],legs=[];let start={xM:0,zM:0},lengthM=0;
  if(inside(start))throw Error("Origem dentro da zona de exclusão da rota.");
  for(const goal of n.waypoints){
   if(inside(goal))throw Error("Destino dentro da zona de exclusão da rota.");
   const points=[start,goal,...corners],count=points.length,dist=Array(count).fill(Infinity),prev=Array(count).fill(-1),done=Array(count).fill(false);
   dist[0]=0;
   for(let i=0;i<count;i++){
    let u=-1;for(let j=0;j<count;j++)if(!done[j]&&(u===-1||dist[j]<dist[u]))u=j;
    if(u===-1||!Number.isFinite(dist[u]))break;
    if(u===1)break;done[u]=true;
    for(let v=0;v<count;v++)if(!done[v]&&v!==u&&visible(points[u],points[v])){
     const d=dist[u]+Math.hypot(points[u].xM-points[v].xM,points[u].zM-points[v].zM);if(d<dist[v]){dist[v]=d;prev[v]=u;}
    }
   }
   if(!Number.isFinite(dist[1]))throw Error("Nenhuma rota encontrada pelo grafo conservador.");
   const leg=[];for(let u=1;u!==0;u=prev[u]){if(u<0||leg.length>count)throw Error("Caminho inconsistente.");leg.push({...points[u]});}
   leg.reverse();waypoints.push(...leg);if(waypoints.length>256)throw Error("Rota excede 256 pontos intermediários.");
   lengthM+=dist[1];legs.push({goal:{...goal},endIndex:waypoints.length,lengthM:dist[1]});start=goal;
  }
  return {marginM,paddingM:padding,cornerOffsetM:epsilon,requestedWaypoints:n.waypoints.map(p=>({...p})),waypoints,legs,lengthM,method:"visibility-graph-expanded-aabb",trackingGuaranteed:false};
 }
 function navigationStep(n,robot,pose,index,gains){
  while(index<n.waypoints.length&&Math.hypot(n.waypoints[index].xM-pose.xM,n.waypoints[index].zM-pose.zM)<=n.toleranceM)index++;
  if(index===n.waypoints.length)return {index,left:0,right:0,distanceM:0,headingErrorRad:0};
  const p=n.waypoints[index],dx=p.xM-pose.xM,dz=p.zM-pose.zM,distanceM=Math.hypot(dx,dz),error=Math.atan2(dx,dz)-pose.yawRad,headingErrorRad=Math.atan2(Math.sin(error),Math.cos(error));
  const v=Math.min(n.maxSpeedMps,1.5*distanceM)*Math.max(0,Math.cos(headingErrorRad)),turn=headingErrorRad*robot.trackM;
  let left=(v+turn)/gains.left,right=(v-turn)/gains.right;
  const scale=Math.max(1,Math.abs(left),Math.abs(right));left/=scale;right/=scale;
  if(![left,right,distanceM,headingErrorRad].every(Number.isFinite))throw Error("Comando de navegação inválido.");
  return {index,left,right,distanceM,headingErrorRad};
 }
 function environmentParameters(e){
  const keys=["rangeM","bodyRadiusM","obstacles"];
  if(!e||typeof e!=="object"||Array.isArray(e)||Object.keys(e).length!==3||keys.some(k=>!Object.hasOwn(e,k))||!Array.isArray(e.obstacles)||e.obstacles.length>64)throw Error("Cenário inválido: até 64 obstáculos retangulares.");
  const obstacles=e.obstacles.map((b,i)=>{
   const keys=["minX","maxX","minZ","maxZ"];
   if(!b||typeof b!=="object"||Array.isArray(b)||Object.keys(b).length!==4||keys.some(k=>!Object.hasOwn(b,k)))throw Error("Obstáculo "+(i+1)+" inválido.");
   const o=Object.fromEntries(keys.map(k=>[k,bounded(b[k],k,-10000,10000)]));
   if(o.maxX<=o.minX||o.maxZ<=o.minZ)throw Error("Obstáculo "+(i+1)+": máximos devem superar mínimos.");
   return o;
  });
  return {rangeM:bounded(e.rangeM,"alcance do sensor",.001,1000),bodyRadiusM:bounded(e.bodyRadiusM,"raio do robô",.001,10),obstacles};
 }
 function brakeParameters(p,environment,wheelDrive){
  if(!environment||!wheelDrive||!p||typeof p!=="object"||Array.isArray(p)||Object.keys(p).length!==1||!Object.hasOwn(p,"marginM"))throw Error("Frenagem por proximidade exige cenário e comando independente das rodas.");
  const marginM=bounded(p.marginM,"margem de frenagem",0,1000);
  if(marginM>=environment.rangeM)throw Error("Margem deve ser menor que o alcance do cenário.");
  return {marginM};
 }
 function rayBox(x,z,dx,dz,b,range){
  let lo=0,hi=range;
  for(const [p,d,min,max] of [[x,dx,b.minX,b.maxX],[z,dz,b.minZ,b.maxZ]]){
   if(d===0){if(p<min||p>max)return null;continue;}
   const a=(min-p)/d,c=(max-p)/d;lo=Math.max(lo,Math.min(a,c));hi=Math.min(hi,Math.max(a,c));if(lo>hi)return null;
  }
  return lo;
 }
 function lidarParameters(l,e,steps){
  if(!e||!l||typeof l!=="object"||Array.isArray(l)||Object.keys(l).length!==2||!["beams","stride"].every(k=>Object.hasOwn(l,k)))throw Error("LiDAR exige cenário, raios e intervalo de leitura.");
  const beams=bounded(l.beams,"raios por leitura",8,180),stride=bounded(l.stride,"intervalo LiDAR",1,1000);
  if(!Number.isInteger(beams)||!Number.isInteger(stride))throw Error("Raios e intervalo devem ser inteiros.");
  if(beams*(1+Math.ceil(steps/stride))>36000)throw Error("Limite de 36.000 raios por execução; aumente o intervalo ou reduza raios.");
  return {beams,stride};
 }
 function lidarScan(e,pose,l,t){
  const {xM:x,zM:z,yawRad:yaw}=pose;
  if(![x,z,yaw,t].every(Number.isFinite))throw Error("Pose LiDAR inválida.");
  const rangesM=[],hits=[];let hitCount=0,nearestM=e.rangeM;
  for(let i=0;i<l.beams;i++){
   const a=yaw+i*2*Math.PI/l.beams,dx=Math.sin(a),dz=Math.cos(a);let d=e.rangeM,hit=0;
   for(const b of e.obstacles){const v=rayBox(x,z,dx,dz,b,e.rangeM);if(v!==null&&v<=d){d=v;hit=1;}}
   rangesM.push(d);hits.push(hit);if(hit){hitCount++;nearestM=Math.min(nearestM,d);}
  }
  return {t,xM:x,zM:z,yawRad:yaw,rangesM,hits,hitCount,nearestM};
 }
 function lidarMap(result){
  const l=result?.lidar;
  if(!l||!Number.isInteger(l.beams)||l.beams<8||l.beams>180||!Array.isArray(l.scans)||!l.scans.length||l.beams*l.scans.length>36000||typeof l.rangeM!=="number"||!Number.isFinite(l.rangeM)||l.rangeM<=0)throw Error("Resultado LiDAR inválido.");
  const points=[];let prev=-1;
  for(const scan of l.scans){
   if(!scan||![scan.t,scan.xM,scan.zM,scan.yawRad].every(Number.isFinite)||scan.t<0||scan.t<=prev||!Array.isArray(scan.rangesM)||!Array.isArray(scan.hits)||scan.rangesM.length!==l.beams||scan.hits.length!==l.beams)throw Error("Leitura LiDAR inválida.");
   prev=scan.t;
   for(let i=0;i<l.beams;i++){
    const d=scan.rangesM[i],hit=scan.hits[i];if(!Number.isFinite(d)||d<0||d>l.rangeM||!(hit===0||hit===1)||(!hit&&d!==l.rangeM))throw Error("Raio LiDAR inválido.");
    if(hit){const a=scan.yawRad+i*2*Math.PI/l.beams,positionMm=[1000*(scan.xM+d*Math.sin(a)),0,1000*(scan.zM+d*Math.cos(a))];if(!positionMm.every(Number.isFinite))throw Error("Ponto LiDAR não finito.");points.push({t:scan.t,beam:i,positionMm});}
   }
  }
  return {format:"s3d.lidar-points",version:1,units:"mm",up:"Y",forward:"Z",points,limitations:"Retornos ideais em plano X/Z, pose verdadeira simulada. Não é SLAM, malha 3D, mapa de ocupação nem importador homologado.",fabricationReady:false};
 }
 // Evidence grid, not a localization algorithm. Cell indices use floor, including negative coordinates.
 function occupancyMap(result,cellM=.05){
  cellM=bounded(cellM,"tamanho da célula",.005,10);
  const l=result?.lidar;
  lidarMap(result); // validate all rays, poses and timestamps before accumulating evidence
  const grid=new Map(),limit=100000,workLimit=2000000;let visits=0;
  const index=v=>{const i=Math.floor(v/cellM);if(!Number.isSafeInteger(i)||Math.abs(i)>100000000)throw Error("Coordenada fora do limite do mapa.");return i;};
  const add=(x,z,hit)=>{if(++visits>workLimit)throw Error("Limite de processamento do mapa; aumente o tamanho das células.");const key=x+","+z;let c=grid.get(key);if(!c){if(grid.size>=limit)throw Error("Limite de 100.000 células observadas; aumente o tamanho das células.");c={x,z,free:0,occupied:0};grid.set(key,c);}if(hit)c.occupied++;else c.free++;};
  for(const scan of l.scans)for(let i=0;i<l.beams;i++){
   const a=scan.yawRad+i*2*Math.PI/l.beams,d=scan.rangesM[i],dx=d*Math.sin(a),dz=d*Math.cos(a),ex=scan.xM+dx,ez=scan.zM+dz;
   let x=index(scan.xM),z=index(scan.zM);const endX=index(ex),endZ=index(ez),sx=Math.sign(dx),sz=Math.sign(dz);
   // Amanatides-Woo traversal. At an exact corner advance both axes; zero-width side touches are excluded.
   const txStep=sx?cellM/Math.abs(dx):Infinity,tzStep=sz?cellM/Math.abs(dz):Infinity;
   let tx=sx?((x+(sx>0?1:0))*cellM-scan.xM)/dx:Infinity,tz=sz?((z+(sz>0?1:0))*cellM-scan.zM)/dz:Infinity;
   while(x!==endX||z!==endZ){
    add(x,z,false);
    const nx=x===endX?Infinity:tx,nz=z===endZ?Infinity:tz;
    if(nx<nz){x+=sx;tx+=txStep;}else if(nz<nx){z+=sz;tz+=tzStep;}else{x+=sx;z+=sz;tx+=txStep;tz+=tzStep;}
   }
   add(endX,endZ,!!scan.hits[i]);
  }
  const counts={free:0,occupied:0,conflict:0},cells=[...grid.values()].sort((a,b)=>a.z-b.z||a.x-b.x).map(c=>{const state=c.free&&c.occupied?"conflict":c.occupied?"occupied":"free";counts[state]++;return {...c,state};});
  let bounds=null;if(cells.length){let minX=Infinity,maxX=-Infinity,minZ=Infinity,maxZ=-Infinity;for(const c of cells){minX=Math.min(minX,c.x);maxX=Math.max(maxX,c.x);minZ=Math.min(minZ,c.z);maxZ=Math.max(maxZ,c.z);}bounds={minX,maxX,minZ,maxZ};}
  const area=bounds?(bounds.maxX-bounds.minX+1)*(bounds.maxZ-bounds.minZ+1):0;
  return {format:"s3d.occupancy-grid",version:1,cellM,originM:[0,0],axes:"X/Z",cells,bounds,counts:{...counts,observed:cells.length,unknownWithinBounds:Number.isSafeInteger(area)?area-cells.length:null},visits,method:"ray-traversal-evidence-counts",limitations:"Células ausentes são desconhecidas, não livres. Contagens conflitantes são preservadas. A grade é uma discretização de raios ideais com pose conhecida; não é SLAM nem prova de espaço seguro.",fabricationReady:false};
 }
 function observeEnvironment(e,pose){
  const {xM:x,zM:z,yawRad:yaw}=pose;
  if(![x,z,yaw].every(Number.isFinite))throw Error("Pose do sensor inválida.");
  const reading={};
  for(const [name,offset] of [["front",0],["left",-Math.PI/2],["right",Math.PI/2]]){
   const a=yaw+offset,dx=Math.sin(a),dz=Math.cos(a);let distance=e.rangeM,hit=0;
   for(const b of e.obstacles){const d=rayBox(x,z,dx,dz,b,e.rangeM);if(d!==null&&d<=distance){distance=d;hit=1;}}
   reading["sensor_"+name+"_M"]=distance;reading["sensor_"+name+"_hit"]=hit;
  }
  let clearance=e.rangeM,contact=0;
  for(const b of e.obstacles){const dx=Math.max(b.minX-x,0,x-b.maxX),dz=Math.max(b.minZ-z,0,z-b.maxZ),gap=Math.hypot(dx,dz)-e.bodyRadiusM;clearance=Math.min(clearance,gap);if(gap<=0)contact=1;}
  return {...reading,robot_clearanceM:clearance,robot_contact:contact};
 }
 function robotStep(p,pose,leftAngle,rightAngle){
  const dl=p.radiusM*p.leftFactor*(leftAngle-pose.leftAngle),dr=p.radiusM*p.rightFactor*(rightAngle-pose.rightAngle),turn=(dl-dr)/p.trackM,ds=(dl+dr)/2,half=turn/2;
  const arc=Math.abs(half)<1e-6?1-half*half/6:Math.sin(half)/half,heading=pose.yawRad+half;
  const result={xM:pose.xM+ds*arc*Math.sin(heading),zM:pose.zM+ds*arc*Math.cos(heading),yawRad:pose.yawRad+turn,leftAngle,rightAngle,distanceM:pose.distanceM+Math.abs(ds)};
  if(Object.values(result).some(x=>!Number.isFinite(x)))throw Error("Trajetória não finita.");
  return result;
 }
 // Diagnostic only: interpolate wheel increments, bound the distance traveled from each midpoint.
 function sweepRobot(robot,e,start,leftAngle,rightAngle,budget=63){
  if(!Number.isInteger(budget)||budget<1||budget>255)throw Error("Orçamento de varredura inválido.");
  const dl=robot.radiusM*robot.leftFactor*(leftAngle-start.leftAngle),dr=robot.radiusM*robot.rightFactor*(rightAngle-start.rightAngle),length=Math.abs((dl+dr)/2);
  if(!Number.isFinite(length))throw Error("Comprimento do arco inválido.");
  if(!e.obstacles.length)return {status:0,evaluations:0,witnessFraction:null};
  let evaluations=0;
  const gapAt=f=>{
   const q=f===0?start:robotStep(robot,start,start.leftAngle+(leftAngle-start.leftAngle)*f,start.rightAngle+(rightAngle-start.rightAngle)*f);
   let gap=Infinity;for(const b of e.obstacles){const dx=Math.max(b.minX-q.xM,0,q.xM-b.maxX),dz=Math.max(b.minZ-q.zM,0,q.zM-b.maxZ);gap=Math.min(gap,Math.hypot(dx,dz)-e.bodyRadiusM);}
   evaluations++;return {gap,q};
  };
  // Endpoints are checked independently of the midpoint budget.
  if(gapAt(0).gap<=0)return {status:1,evaluations,witnessFraction:0};
  if(gapAt(1).gap<=0)return {status:1,evaluations,witnessFraction:1};
  const pending=[[0,1,0]];let unresolved=false,used=0;
  while(pending.length){
   if(used>=budget){unresolved=true;break;}
   const [a,b,depth]=pending.pop(),mid=(a+b)/2,{gap,q}=gapAt(mid);used++;
   if(gap<=0)return {status:1,evaluations,witnessFraction:mid};
   const bound=length*(b-a)/2,tolerance=1e-10*Math.max(1,Math.abs(q.xM),Math.abs(q.zM),length,e.bodyRadiusM);
   if(gap>bound+tolerance)continue;
   if(depth>=20){unresolved=true;continue;}
   pending.push([mid,b,depth+1],[a,mid,depth+1]);
  }
  return {status:unresolved?2:0,evaluations,witnessFraction:null};
 }
 function robotExample(){
  const d=C.fresh(),v1=C.add(d,"battery",30,55),l=C.add(d,"motor",350,55),v2=C.add(d,"battery",30,300),r=C.add(d,"motor",350,300);
  v2.value="3 V";C.wire(d,v1.id+":+",l.id+":1");C.wire(d,l.id+":2",v1.id+":-");C.wire(d,v2.id+":+",r.id+":1");C.wire(d,r.id+":2",v2.id+":-");C.wire(d,v1.id+":-",v2.id+":-");
  return P.create(d,"Robô diferencial — duas fontes e dois motores");
 }
 function robotTrajectory(result){
  if(!result?.robot||!Array.isArray(result.samples)||result.samples.length<1||result.samples.length>1000)throw Error("Simule um robô diferencial primeiro.");
  const frames=[{t:0,positionMm:[0,0,0],yawRad:0}];let prev=0;
  for(const row of result.samples){const {t,robot_xM:x,robot_zM:z,robot_yawRad:yaw}=row;if(![t,x,z,yaw,x*1000,z*1000].every(Number.isFinite)||t<=prev)throw Error("Amostra de trajetória inválida.");frames.push({t,positionMm:[1000*x,0,1000*z],yawRad:yaw});prev=t;}
  return {format:"s3d.robot-trajectory",version:1,units:"mm",up:"Y",forward:"Z",rotationAxis:"Y",frames,limitations:"Trajetória cinemática sem contato, escorregamento ou colisões. Formato de intercâmbio S3D experimental; não é importador do núcleo 3D.",fabricationReady:false};
 }
 function transient(project,options){
  if(!options||typeof options!=="object"||Array.isArray(options)||Object.keys(options).some(k=>!["duration","steps","gear","pwm","pid","robot","wheelDrive","environment","proximityBrake","sweepCheck","navigation","routePlan","lidar"].includes(k)))throw Error("Opções de transiente inválidas.");
  const duration=bounded(options.duration,"duração (s)",1e-6,1e6),steps=bounded(options.steps,"intervalos",2,1000);if(!Number.isInteger(steps))throw Error("Intervalos inteiros.");
  const dt=duration/steps,p=P.read(project),d=p.circuit,net=C.networks(d),lookup=new Map();
  net.nets.forEach((pins,i)=>pins.forEach(pin=>lookup.set(pin,i)));
  const allowed=["battery","resistor","capacitor","inductor","breadboard","switch","motor"],bad=d.parts.filter(x=>!allowed.includes(x.type));
  if(bad.length)throw Error("Transiente RLC não suporta: "+bad.map(x=>x.id+" "+x.name).join(", "));
  const branches=d.parts.filter(x=>x.type!=="breadboard").map(x=>({id:x.id,type:x.type,a:lookup.get(C.key(x.id,x.type==="battery"?"+":"1")),b:lookup.get(C.key(x.id,x.type==="battery"?"-":"2")),value:x.type==="capacitor"?capacitance(x.value):x.type==="inductor"?inductance(x.value):x.type==="motor"?motorParameters(x.value):branchModel(x).value}));
  const caps=branches.filter(x=>x.type==="capacitor"),coils=branches.filter(x=>x.type==="inductor"),motors=branches.filter(x=>x.type==="motor"),sources=branches.filter(x=>x.type==="battery");
  const robot=options.robot===undefined?null:robotParameters(options.robot);
  if(robot&&![robot.leftId,robot.rightId].every(id=>motors.some(x=>x.id===id)))throw Error("Motores do robô não encontrados.");
  let pose={xM:0,zM:0,yawRad:0,leftAngle:0,rightAngle:0,distanceM:0};
  const environment=options.environment===undefined?null:environmentParameters(options.environment);
  if(environment&&!robot)throw Error("Ative o robô diferencial para usar o cenário.");
  if(options.sweepCheck!==undefined&&typeof options.sweepCheck!=="boolean")throw Error("Varredura deve ser booleana.");
  const sweepCheck=options.sweepCheck===true;
  if(sweepCheck&&!environment)throw Error("Varredura exige cenário e robô.");
  const sweepSummary={clear:0,contact:0,uncertain:0,evaluations:0,firstContactInterval:null,firstWitnessS:null,firstUncertainInterval:null};
  const lidar=options.lidar===undefined?null:lidarParameters(options.lidar,environment,steps);
  const lidarScans=lidar?[lidarScan(environment,pose,lidar,0)]:[];
  const initialObservation=environment?observeEnvironment(environment,pose):null;
  let contactSamples=0,firstContactS=initialObservation?.robot_contact?0:null,minClearanceM=initialObservation?.robot_clearanceM??null;
  const pwm=options.pwm===undefined?null:pwmParameters(options.pwm,steps),pid=options.pid===undefined?null:pidParameters(options.pid);
  let navigation=options.navigation===undefined?null:navigationParameters(options.navigation,robot,steps);
  const routePlan=options.routePlan===undefined?null:planRoute(navigation,environment,options.routePlan);
  if(routePlan)navigation={...navigation,waypoints:routePlan.waypoints};
  if(navigation&&options.wheelDrive!==undefined)throw Error("Escolha sequência manual ou navegação, não ambas.");
  const wheelDrive=navigation?wheelDriveParameters({leftSource:navigation.leftSource,rightSource:navigation.rightSource,segments:[{until:steps,left:1,right:1}]},robot,steps):options.wheelDrive===undefined?null:wheelDriveParameters(options.wheelDrive,robot,steps);
  let navIndex=0,navGains=null,navReached=[];
  const proximityBrake=options.proximityBrake===undefined?null:brakeParameters(options.proximityBrake,environment,wheelDrive);
  let previousObservation=initialObservation,brakeTrigger=null,brakeIntervals=0;
  if(Number(!!pwm)+Number(!!pid)+Number(!!wheelDrive)>1)throw Error("Escolha apenas PWM manual, PID ou controle das rodas.");
  let leftSupply=null,rightSupply=null,driveIndex=0;
  if(wheelDrive){
   leftSupply=sources.find(x=>x.id===wheelDrive.leftSource);rightSupply=sources.find(x=>x.id===wheelDrive.rightSource);
   const l=motors.find(x=>x.id===robot.leftId),r=motors.find(x=>x.id===robot.rightId);
   if(!leftSupply||!rightSupply||!l||!r)throw Error("Fontes ou motores do controle diferencial não encontrados.");
   const pair=(a,b)=>(a.a===b.a&&a.b===b.b)||(a.a===b.b&&a.b===b.a);
   if(!pair(leftSupply,l)||!pair(rightSupply,r)||pair(leftSupply,rightSupply))throw Error("Controle diferencial exige uma fonte dedicada ligada diretamente a cada motor, com pares de nós distintos.");
  }
  const pidSource=pid?sources.find(x=>x.id===pid.sourceId):null;
  if(pid&&(!pidSource||!motors.some(x=>x.id===pid.motorId)))throw Error("Fonte ou motor PID não encontrado.");
  let control={integral:0,measured:0,command:0,error:0},encoderPrevious=0,encoderRpm=0;
  const controlled=pwm?sources.find(x=>x.id===pwm.sourceId):null;
  if(pwm&&!controlled)throw Error("Fonte PWM não encontrada.");
  const gear=options.gear===undefined?null:gearParameters(options.gear);
  let baseMotor=null;
  if(gear){const motor=motors.find(x=>x.id===gear.motorId);if(!motor)throw Error("Motor da transmissão não encontrado.");baseMotor={...motor.value};motor.value={...motor.value,J:motor.value.J+gear.inertia/gear.ratio**2,D:motor.value.D+gear.drag/gear.ratio**2};}
  if(navigation){
   const gain=(source,id,factor)=>{const m=motors.find(x=>x.id===id),p=m.value,sign=source.a===m.a?1:-1;return sign*factor*robot.radiusM*p.K*source.value/(p.R*(p.B+p.D)+p.K*p.K);};
   navGains={left:gain(leftSupply,robot.leftId,robot.leftFactor),right:gain(rightSupply,robot.rightId,robot.rightFactor)};
   if(Object.values(navGains).some(x=>!Number.isFinite(x)||Math.abs(x)<1e-12))throw Error("Ganho de roda inválido para navegação.");
  }
  if((!caps.length&&!coils.length&&!motors.length)||!sources.length)throw Error("Adicione uma fonte e um capacitor, indutor ou motor DC.");
  if(caps.length+coils.length+motors.length>16)throw Error("Limite de 16 componentes reativos nesta versão.");
  if(sources.some(x=>x.a===x.b))throw Error("Fonte em curto direto.");
  const ref=sources[0].b,active=[...new Set(branches.flatMap(x=>[x.a,x.b]))],nodes=active.filter(x=>x!==ref),idx=new Map(nodes.map((x,i)=>[x,i])),n=nodes.length+sources.length;
  if(n>32)throw Error("Limite de 32 incógnitas no modelo transiente.");
  const reach=new Set([ref]);let changed=true;while(changed){changed=false;for(const x of branches){if(reach.has(x.a)&&!reach.has(x.b)){reach.add(x.b);changed=true;}if(reach.has(x.b)&&!reach.has(x.a)){reach.add(x.a);changed=true;}}}
  if(active.some(x=>!reach.has(x)))throw Error("Ramo flutuante ou desconectado.");
  const mechanical=new Map(motors.map(x=>{const p=x.value,q=p.J/dt+p.B+p.D,g=1/(p.R+p.L/dt+p.K*p.K/q);return [x.id,{i:0,w:0,theta:0,q,g,h:0}];}));
  const A=Array.from({length:n},()=>Array(n).fill(0)),fixed=Array(n).fill(0),stamp=(i,j,v)=>{if(i!==undefined&&j!==undefined)A[i][j]+=v;};
  for(const x of branches.filter(x=>x.type!=="battery")){const i=idx.get(x.a),j=idx.get(x.b),g=x.type==="capacitor"?x.value/dt:x.type==="inductor"?dt/x.value:x.type==="motor"?mechanical.get(x.id).g:1/x.value;stamp(i,i,g);stamp(j,j,g);stamp(i,j,-g);stamp(j,i,-g);}
  sources.forEach((x,k)=>{const i=idx.get(x.a),j=idx.get(x.b),z=nodes.length+k;stamp(i,z,1);stamp(j,z,-1);stamp(z,i,1);stamp(z,j,-1);fixed[z]=x.value;});
  const previous=new Map([...caps,...coils].map(x=>[x.id,0])),samples=[],si=new Map(sources.map((x,i)=>[x.id,nodes.length+i]));
  let maxKclResidualA=0,maxMotorEnergyResidualJ=0,lastParts=[],lastNets=[];
  for(let k=1;k<=steps;k++){
   const b=fixed.slice(),drive=pwm?pwmAt(pwm,k,controlled.value):null;
   if(drive)b[si.get(controlled.id)]=drive.voltageV;
   let wheel=null,requestedWheel=null,nav=null;
   if(wheelDrive){while(k>wheelDrive.segments[driveIndex].until)driveIndex++;requestedWheel=wheelDrive.segments[driveIndex];
    if(navigation){nav=navigationStep(navigation,robot,pose,navIndex,navGains);while(navIndex<nav.index){navReached.push({index:++navIndex,observedAtS:(k-1)*dt});}requestedWheel={left:nav.left,right:nav.right};}
    wheel=requestedWheel;
    if(proximityBrake){if(brakeTrigger===null&&previousObservation.robot_clearanceM<=proximityBrake.marginM)brakeTrigger={observedAtS:(k-1)*dt,firstBrakeInterval:k,clearanceM:previousObservation.robot_clearanceM};if(brakeTrigger!==null){wheel={...requestedWheel,left:0,right:0};brakeIntervals++;}}
    b[si.get(leftSupply.id)]=leftSupply.value*wheel.left;b[si.get(rightSupply.id)]=rightSupply.value*wheel.right;
   }
   if(pid){control=pidStep(pid,control,encoderRpm,dt);b[si.get(pidSource.id)]=pidSource.value*control.command;}
   for(const x of caps){const i=idx.get(x.a),j=idx.get(x.b),history=x.value/dt*previous.get(x.id);if(i!==undefined)b[i]+=history;if(j!==undefined)b[j]-=history;}
   for(const x of coils){const i=idx.get(x.a),j=idx.get(x.b),history=previous.get(x.id);if(i!==undefined)b[i]-=history;if(j!==undefined)b[j]+=history;}
   for(const x of motors){const p=x.value,m=mechanical.get(x.id),i=idx.get(x.a),j=idx.get(x.b);m.h=m.g*(p.L/dt*m.i-p.K*(p.J/dt/m.q)*m.w);if(i!==undefined)b[i]-=m.h;if(j!==undefined)b[j]+=m.h;}
   const sol=linear(A,b),voltage=i=>i===ref?0:sol[idx.get(i)],row={t:dt*k},balance=new Map(active.map(i=>[i,{sum:0,scale:0}]));
   if(wheel)Object.assign(row,{wheel_segment:driveIndex+1,wheel_left_command:wheel.left,wheel_right_command:wheel.right,wheel_left_V:leftSupply.value*wheel.left,wheel_right_V:rightSupply.value*wheel.right});
   if(nav)Object.assign(row,{nav_reached:nav.index,nav_target:nav.index<navigation.waypoints.length?nav.index+1:0,nav_distanceM:nav.distanceM,nav_headingErrorRad:nav.headingErrorRad,nav_left_requested:nav.left,nav_right_requested:nav.right});
   if(proximityBrake)Object.assign(row,{brake_active:Number(brakeTrigger!==null),brake_feedbackClearanceM:previousObservation.robot_clearanceM,wheel_left_requested:requestedWheel.left,wheel_right_requested:requestedWheel.right});
   if(drive){row[controlled.id+"_pwm_V"]=drive.voltageV;row[controlled.id+"_duty_interval"]=drive.fraction;}
   if(pid){Object.assign(row,{pid_command:control.command,pid_voltageV:pidSource.value*control.command,pid_errorRpm:control.error,pid_feedbackRpm:control.measured,pid_integral:control.integral});}
   lastParts=branches.map(x=>{const voltageV=voltage(x.a)-voltage(x.b),currentA=x.type==="battery"?sol[si.get(x.id)]:x.type==="capacitor"?x.value/dt*(voltageV-previous.get(x.id)):x.type==="inductor"?previous.get(x.id)+dt/x.value*voltageV:x.type==="motor"?mechanical.get(x.id).g*voltageV+mechanical.get(x.id).h:voltageV/x.value;if(![voltageV,currentA].every(Number.isFinite))throw Error("Resultado transiente inválido.");
    if(x.type==="capacitor"){previous.set(x.id,voltageV);row[x.id+"_V"]=voltageV;row[x.id+"_A"]=currentA;row[x.id+"_J"]=.5*x.value*voltageV**2;}
    if(x.type==="inductor"){previous.set(x.id,currentA);row[x.id+"_V"]=voltageV;row[x.id+"_A"]=currentA;row[x.id+"_J"]=.5*x.value*currentA**2;}
    if(x.type==="motor"){
     const p=x.value,m=mechanical.get(x.id),w=(p.J/dt*m.w+p.K*currentA)/m.q,theta=m.theta+dt*w;
     const stored=.5*(p.L*currentA**2+p.J*w**2),delta=.5*(p.L*(currentA-m.i)*(currentA+m.i)+p.J*(w-m.w)*(w+m.w)),loss=dt*(p.R*currentA**2+(p.B+p.D)*w**2),numerical=.5*(p.L*(currentA-m.i)**2+p.J*(w-m.w)**2),input=dt*voltageV*currentA,residual=input-delta-loss-numerical;
     if(![w,theta,stored,delta,loss,numerical,input,residual].every(Number.isFinite)||Math.abs(residual)>1e-8*Math.max(1,Math.abs(input),Math.abs(delta),loss,numerical))throw Error("Balanço de energia do motor inconsistente.");
     if(gear&&x.id===gear.motorId){const outW=-w/gear.ratio,outAngle=-theta/gear.ratio,outTorque=gear.inertia*(-(w-m.w)/dt/gear.ratio)+gear.drag*outW;
      Object.assign(row,{[x.id+"_out_rad"]:outAngle,[x.id+"_out_rpm"]:outW*60/(2*Math.PI),[x.id+"_out_Nm"]:outTorque,[x.id+"_out_loadW"]:gear.drag*outW**2,[x.id+"_out_J"]:.5*gear.inertia*outW**2});}
     maxMotorEnergyResidualJ=Math.max(maxMotorEnergyResidualJ,Math.abs(residual));m.i=currentA;m.w=w;m.theta=theta;
     Object.assign(row,{[x.id+"_V"]:voltageV,[x.id+"_A"]:currentA,[x.id+"_rpm"]:w*60/(2*Math.PI),[x.id+"_rad"]:theta,[x.id+"_Nm"]:p.K*currentA,[x.id+"_loadNm"]:p.D*w,[x.id+"_loadW"]:p.D*w*w,[x.id+"_J"]:stored,[x.id+"_backEMF_V"]:p.K*w});
     if(pid&&x.id===pid.motorId){const count=encoderCount(theta,pid.countsPerRev);encoderRpm=(count-encoderPrevious)*60/(pid.countsPerRev*dt);encoderPrevious=count;Object.assign(row,{encoder_count:count,encoder_rpm:encoderRpm,encoder_rad:count*2*Math.PI/pid.countsPerRev});}
     if(Object.values(row).some(v=>!Number.isFinite(v)))throw Error("Resultado mecânico não finito.");
    }
    const a=balance.get(x.a),b=balance.get(x.b);a.sum+=currentA;b.sum-=currentA;a.scale+=Math.abs(currentA);b.scale+=Math.abs(currentA);
    return {id:x.id,type:x.type,voltageV,currentA,powerW:voltageV*currentA};});
   for(const x of balance.values()){maxKclResidualA=Math.max(maxKclResidualA,Math.abs(x.sum));if(Math.abs(x.sum)>1e-8*Math.max(1,x.scale))throw Error("Resíduo KCL excessivo no transiente.");}
   if(robot){const left=mechanical.get(robot.leftId).theta,right=mechanical.get(robot.rightId).theta;
    if(sweepCheck){const check=sweepRobot(robot,environment,pose,left,right);row.sweep_status=check.status;row.sweep_evaluations=check.evaluations;sweepSummary.evaluations+=check.evaluations;
     if(check.status===0)sweepSummary.clear++;else if(check.status===1){sweepSummary.contact++;if(sweepSummary.firstContactInterval===null){sweepSummary.firstContactInterval=k;sweepSummary.firstWitnessS=(k-1+check.witnessFraction)*dt;}}else{sweepSummary.uncertain++;if(sweepSummary.firstUncertainInterval===null)sweepSummary.firstUncertainInterval=k;}
    }
    pose=robotStep(robot,pose,left,right);Object.assign(row,{robot_xM:pose.xM,robot_zM:pose.zM,robot_yawRad:pose.yawRad,robot_distanceM:pose.distanceM});}
   if(environment){const observation=observeEnvironment(environment,pose);previousObservation=observation;Object.assign(row,observation);minClearanceM=Math.min(minClearanceM,observation.robot_clearanceM);if(observation.robot_contact){contactSamples++;if(firstContactS===null)firstContactS=row.t;}}
   if(lidar&&(k%lidar.stride===0||k===steps))lidarScans.push(lidarScan(environment,pose,lidar,row.t));
   samples.push(row);if(k===steps)lastNets=active.map(i=>({pins:net.nets[i],voltageV:voltage(i)}));
  }
  if(navigation){const end=navigationStep(navigation,robot,pose,navIndex,navGains);while(navIndex<end.index)navReached.push({index:++navIndex,observedAtS:duration});}
  return {model:gear?"electromechanical-geared-be-v1":motors.length?"electromechanical-network-be-v1":coils.length?"rlc-network-backward-euler-v1":"rc-network-backward-euler-v1",project:p.name,dtS:dt,steps,capacitors:caps.map(x=>({id:x.id,capacitanceF:x.value,initialVoltageV:0})),inductors:coils.map(x=>({id:x.id,inductanceH:x.value,initialCurrentA:0})),...(motors.length?{motors:motors.map(x=>({id:x.id,parameters:x.value,initialCurrentA:0,initialSpeedRadS:0,initialAngleRad:0})),maxMotorEnergyResidualJ}:{}),...(gear?{gear:{...gear,baseMotorParameters:baseMotor,ideal:true}}:{}),...(sweepCheck?{sweepCheck:{...sweepSummary,method:"adaptive-arc-distance-bound",midpointBudget:63,statusCodes:{"0":"clear-within-model","1":"contact-witness","2":"unresolved"},changesMotion:false,physicalCollision:false}}:{}),...(proximityBrake?{proximityBrake:{...proximityBrake,trigger:brakeTrigger,brakeIntervals,method:"latched-zero-voltage",collisionPreventionGuaranteed:false}}:{}),...(environment?{environment:{...environment,initialObservation,contactSamples,firstContactS,minClearanceM,method:"sampled-disc-aabb-and-three-rays",continuousCollision:false}}:{}),...(lidar?{lidar:{...lidar,rangeM:environment.rangeM,scans:lidarScans,rayCount:lidarScans.length*lidar.beams,hitCount:lidarScans.reduce((a,b)=>a+b.hitCount,0),method:"ideal-planar-360",poseSource:"simulated-ground-truth",changesMotion:false}}:{}),...(routePlan?{routePlan:{...routePlan,goalsReached:routePlan.legs.filter(leg=>leg.endIndex<=navIndex).length}}:{}),...(navigation?{navigation:{...navigation,reached:navReached,completed:navIndex===navigation.waypoints.length,estimatedWheelGainMps:navGains,method:"pose-feedback-waypoints",obstaclePlanning:!!routePlan,finalStopGuaranteed:false}}:{}),...(wheelDrive&&!navigation?{wheelDrive:{...wheelDrive,method:"independent-ideal-average-voltage",leftSourceVoltageV:leftSupply.value,rightSourceVoltageV:rightSupply.value}}:{}),...(robot?{robot:{...robot,method:"differential-arc-odometry",loadCoupled:false,coordinates:"X right, Y up, Z forward",shaftFactors:"signed wheel radians per motor radian"}}:{}),...(pid?{pid:{...pid,method:"sampled-speed-pid",actuator:"ideal-bidirectional-average-voltage",feedback:"quantized-motor-shaft",samplePeriodS:dt}}:{}),...(pwm?{pwm:{...pwm,frequencyHz:1/(dt*pwm.periodSteps),sourceVoltageV:controlled.value,method:"interval-average",offState:"ideal-zero-voltage"}}:{}),samples,reference:net.nets[ref],lastParts,lastNets,maxKclResidualA,limitations:"Euler implícito de primeira ordem; capacitores e indutores ideais, estados iniciais nulos, fontes em degrau ou PWM opcional com tensão média por intervalo, botões fixos. PWM usa fonte ideal bidirecional e zero volt no intervalo desligado (não circuito aberto); não representa ponte H real, chaveamento de transistor, corrente de bateria ou perdas de comutação. PID opcional usa encoder quantizado do eixo motor, velocidade por diferença de contagens, realimentação do intervalo anterior, derivada na medida e integração condicional anti-windup. Comando saturado em ±1, tensão média ideal, sem chaveamento físico. Primeira amostra em dt; impulsos não resolvidos. O método introduz amortecimento numérico: reduza dt e compare convergência. Motor DC linear com força contraeletromotriz e carga viscosa, com transmissão opcional ideal de um par externo (sem perdas, folga ou contato de dentes); sem saturação, aquecimento ou atrito seco. A inércia e carga de saída são refletidas no eixo; energia e carga do motor incluem a parcela refletida. Navegação opcional usa pose ideal anterior, destinos sequenciais, controle proporcional de distância e orientação e estimativa de ganho estacionário dos motores; planejamento opcional usa grafo de visibilidade de retângulos expandidos, com margem e tolerância, sem garantir que o movimento real siga a rota; não garante chegar ou parar dentro da tolerância. Controle diferencial opcional programa tensões médias assinadas de duas fontes ideais dedicadas por segmentos; não regula velocidade nem representa ponte H. LiDAR opcional: varreduras planas de 360 graus com pose simulada conhecida, sem ruído, reflexividade, oclusão vertical ou SLAM. Cenário opcional: três raios ideais a partir do centro, obstáculos retangulares e contato amostrado de disco; não impede movimento. Varredura opcional avalia o arco interpolado entre amostras com orçamento limitado; 0=livre segundo o modelo, 1=contato encontrado, 2=inconclusivo. Não calcula resposta física ou instante exato de primeiro contato. Frenagem opcional usa a distância geométrica do corpo na amostra anterior (não apenas os três raios), trava ambos os comandos em 0 V até o fim e preserva a dinâmica eletromecânica; não garante parada antes do obstáculo. Robô diferencial opcional: odometria cinemática ideal sem escorregamento, resposta a colisão ou carga do solo refletida no motor; fatores de roda são relativos ao eixo motor, não à saída de engrenagem. Sem ESR, semicondutores no transiente, firmware ou segurança física.",fabricationReady:false};
 }
 function rc(o){const v=bounded(o.v,"fonte",0,1000),r=bounded(o.r,"resistência",.001,1e9),c=bounded(o.c,"capacitância F",1e-12,1),initial=bounded(o.initial,"tensão inicial",-1000,1000),duration=bounded(o.duration,"duração",.000001,1e6),steps=bounded(o.steps,"amostras",2,1000);if(!Number.isInteger(steps))throw Error("Amostras inteiras.");const tau=r*c;return {model:"rc-analytic-v1",tauS:tau,samples:Array.from({length:steps+1},(_,i)=>{const t=duration*i/steps,decay=Math.exp(-t/tau),voltageV=initial*decay+v*(-Math.expm1(-t/tau));return {t,voltageV,currentA:(v-initial)*decay/r};}),limitations:"RC ideal de primeira ordem, parâmetros independentes da montagem.",fabricationReady:false};}
 function thermal(o){const ambient=bounded(o.ambient,"ambiente",-50,100),initial=bounded(o.initial,"inicial",-50,150),target=bounded(o.target,"alvo",-50,150),band=bounded(o.band,"meia banda",.01,50),watts=bounded(o.watts,"potência",0,1000),r=bounded(o.r,"resistência térmica",.001,100),capacity=bounded(o.capacity,"capacidade térmica",.01,1e6),dt=bounded(o.dt,"passo",.001,60),steps=bounded(o.steps,"passos",1,10000);if(!Number.isInteger(steps))throw Error("Passos inteiros.");let temp=initial,on=0,energyJ=0;const samples=[{t:0,tempC:temp,heater:0,energyJ}];for(let i=1;i<=steps;i++){on=temp<=target-band?1:temp>=target+band?0:on;const eq=ambient+on*watts*r;temp+=(eq-temp)*(-Math.expm1(-dt/(r*capacity)));energyJ+=on*watts*dt;samples.push({t:i*dt,tempC:temp,heater:on,energyJ});}return {model:"thermal-hysteresis-v1",samples,energyJ,limitations:"Modelo térmico concentrado e controle discreto; não é firmware nem CFD. Estado heater representa o intervalo anterior.",fabricationReady:false};}
 function measure(result,red,black,id){
  if(!result||!["dc-linear-mna-v1","dc-piecewise-mna-v1"].includes(result.model)||!Array.isArray(result.nets)||!Array.isArray(result.parts))throw Error("Resultado DC necessário.");
  const a=result.nets.find(n=>n.pins.includes(red)),b=result.nets.find(n=>n.pins.includes(black)),part=result.parts.find(p=>p.id===id);
  if(!a||!b||!part)throw Error("Terminal ou componente não disponível no resultado DC.");
  if(![a.voltageV,b.voltageV,part.currentA,part.powerW].every(Number.isFinite))throw Error("Medição inválida.");
  const voltageV=a.voltageV-b.voltageV;
  if(![voltageV,part.currentA,part.powerW].every(Number.isFinite))throw Error("Medição inválida.");
  return {red,black,voltageV,component:id,currentA:part.currentA,powerW:part.powerW};
 }
 return {dc,dividerExample,ledExample,rc,thermal,value,measure,capacitance,inductance,transient,transientExample,rlcExample,motorParameters,motorExample,gearParameters,pwmParameters,pwmAt,pidParameters,pidStep,encoderCount,robotParameters,robotStep,robotExample,robotTrajectory,wheelDriveParameters,environmentParameters,rayBox,observeEnvironment,brakeParameters,sweepRobot,navigationParameters,navigationStep,planRoute,lidarParameters,lidarScan,lidarMap,occupancyMap};
}
if(typeof module!=='undefined')module.exports=simulationCore;
