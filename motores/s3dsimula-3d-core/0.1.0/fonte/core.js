function circuitCore(){
  const catalog={
    uno:{name:"Arduino Uno R3",kind:"board",pins:[...Array.from({length:14},(_,i)=>"D"+i),...Array.from({length:6},(_,i)=>"A"+i),"5V","3V3","GND","GND2","VIN","RESET","AREF","IOREF","SDA","SCL"]},
    breadboard:{name:"Protoboard 10 colunas",kind:"breadboard",pins:Array.from({length:10},(_,i)=>"ABCDE".split("").concat("FGHIJ".split("")).map(r=>r+(i+1))).flat()},
    resistor:{name:"Resistor",kind:"part",pins:["1","2"],value:"330 Ω"},
    led:{name:"LED",kind:"part",pins:["A","K"],value:"Vermelho"},
    capacitor:{name:"Capacitor",kind:"part",pins:["1","2"],value:"100 nF"},
    inductor:{name:"Indutor",kind:"part",pins:["1","2"],value:"10 mH"},
    diode:{name:"Diodo",kind:"part",pins:["A","K"],value:"1N4148"},
    switch:{name:"Botão",kind:"part",pins:["1","2"]},
    transistor:{name:"Transistor NPN",kind:"part",pins:["B","C","E"]},
    mosfet:{name:"MOSFET",kind:"part",pins:["G","D","S"]},
    pot:{name:"Potenciômetro",kind:"part",pins:["1","W","2"],value:"10 kΩ"},
    battery:{name:"Fonte DC",kind:"part",pins:["+","-"],value:"5 V"},
    motor:{name:"Motor DC",kind:"part",pins:["1","2"],value:"R=2;L=0.02;K=0.05;J=0.001;B=0.001;D=0.002"},
    servo:{name:"Servo",kind:"part",pins:["VCC","GND","SIG"]},
    sensor:{name:"Sensor genérico",kind:"part",pins:["VCC","GND","OUT"]},
    ic:{name:"CI DIP-8 genérico",kind:"part",pins:Array.from({length:8},(_,i)=>String(i+1))},
    buzzer:{name:"Buzzer",kind:"part",pins:["+","-"]},
    regulator:{name:"Regulador genérico",kind:"part",pins:["IN","GND","OUT"]},
    custom:{name:"Componente ou placa personalizada",kind:"custom",pins:[]}
  };
  for(const def of Object.values(catalog)){Object.freeze(def.pins);Object.freeze(def);}Object.freeze(catalog);
  const clone=x=>JSON.parse(JSON.stringify(x));
  const fresh=()=>({version:1,parts:[],wires:[],sketch:""});
  const key=(id,pin)=>id+":"+pin;
  function validate(d){
    if(!d||d.version!==1||!Array.isArray(d.parts)||!Array.isArray(d.wires)||typeof d.sketch!=="string"||d.sketch.length>200000||d.parts.length>200||d.wires.length>500)throw Error("Formato ou tamanho inválido.");
    const ids=new Set(),pins=new Set();
    for(const p of d.parts){
      if(!p||typeof p.id!=="string"||!/^p[1-9]\d{0,5}$/.test(p.id)||ids.has(p.id)||typeof p.type!=="string"||!Object.hasOwn(catalog,p.type)||typeof p.name!=="string"||!p.name.trim()||p.name.length>100||typeof p.value!=="string"||p.value.length>100||!Number.isFinite(p.x)||!Number.isFinite(p.y)||p.x<0||p.y<0||p.x>1100||p.y>800||!Array.isArray(p.pins)||!p.pins.length||p.pins.length>100||new Set(p.pins).size!==p.pins.length||Array.from(p.pins).some(x=>typeof x!=="string"||!x.trim()||x.length>24||x.includes(":")))throw Error("Componente inválido.");
      if(p.type!=="custom"&&JSON.stringify(p.pins)!==JSON.stringify(catalog[p.type].pins))throw Error("Pinagem padrão alterada.");
      ids.add(p.id);p.pins.forEach(x=>pins.add(key(p.id,x)));
    }
    const seen=new Set();
    for(const w of d.wires){if(!Array.isArray(w)||w.length!==2||!pins.has(w[0])||!pins.has(w[1])||w[0]===w[1])throw Error("Ligação inválida.");const s=JSON.stringify(w.slice().sort());if(seen.has(s))throw Error("Ligação duplicada.");seen.add(s);}
    return d;
  }
  function add(d,type,x=30,y=30,custom=null){
    if(!Object.hasOwn(catalog,type))throw Error("Tipo inexistente.");
    const def=catalog[type],id="p"+(Math.max(0,...d.parts.map(p=>Number(p.id.slice(1))))+1);
    const p={id,type,name:type==="custom"?custom?.name:def.name,pins:clone(type==="custom"?custom?.pins??[]:def.pins),value:def.value??"",x,y};
    validate({...d,parts:[...d.parts,p]});d.parts.push(p);return p;
  }
  function wire(d,a,b){const w=[a,b];validate({...d,wires:[...d.wires,w]});d.wires.push(w);}
  function remove(d,id){d.parts=d.parts.filter(p=>p.id!==id);d.wires=d.wires.filter(w=>w.every(k=>!k.startsWith(id+":")));}
  function networks(d){
    validate(d);const parents=new Map();
    for(const p of d.parts)for(const pin of p.pins){const k=key(p.id,pin);parents.set(k,k);}
    function find(x){while(parents.get(x)!==x){parents.set(x,parents.get(parents.get(x)));x=parents.get(x);}return x;}
    function join(a,b){parents.set(find(a),find(b));}
    for(const p of d.parts){
      const connect=pins=>{for(const pin of pins.slice(1))join(key(p.id,pins[0]),key(p.id,pin));};
      if(p.type==="uno"){connect(["GND","GND2"]);connect(["A4","SDA"]);connect(["A5","SCL"]);}
      if(p.type==="breadboard")for(let i=1;i<=10;i++)for(const side of ["ABCDE","FGHIJ"])connect([...side].map(r=>r+i));
    }
    d.wires.forEach(w=>join(...w));const groups=new Map();for(const k of parents.keys()){const r=find(k);if(!groups.has(r))groups.set(r,[]);groups.get(r).push(k);}
    const nets=[...groups.values()],warnings=[];
    for(const p of d.parts)if(p.type==="uno"){
      for(const a of ["5V","3V3"])if(find(key(p.id,a))===find(key(p.id,"GND")))warnings.push(p.id+": "+a+" ligado diretamente ao GND.");
      if(find(key(p.id,"5V"))===find(key(p.id,"3V3")))warnings.push(p.id+": 5V e 3V3 unidos.");
    }
    for(const p of d.parts)if(p.type==="battery"&&find(key(p.id,"+"))===find(key(p.id,"-")))warnings.push(p.id+": terminais da fonte unidos.");
    return {nets,warnings};
  }
  function example(){
    const d=fresh(),u=add(d,"uno",30,55),b=add(d,"breadboard",450,55),r=add(d,"resistor",470,430),l=add(d,"led",750,430);
    [[u.id+":D13",r.id+":1"],[r.id+":2",l.id+":A"],[l.id+":K",u.id+":GND"]].forEach(w=>wire(d,...w));
    d.sketch="void setup() { pinMode(13, OUTPUT); }\nvoid loop() { digitalWrite(13, HIGH); delay(500); digitalWrite(13, LOW); delay(500); }";
    return d;
  }
  return {catalog,fresh,validate,add,wire,remove,networks,example,key};
}
if(typeof module !== 'undefined') module.exports = circuitCore;
