"use strict";
function createFormula(){
 const allowed={abs:[1,Math.abs],sqrt:[1,Math.sqrt],min:[2,Math.min],max:[2,Math.max],round:[1,Math.round],floor:[1,Math.floor],ceil:[1,Math.ceil]};
 const finite=x=>{if(typeof x!=="number"||!Number.isFinite(x))throw Error("Resultado não finito");return x;};
 function calculate(text,variables={}){
  if(typeof text!=="string"||text.length>4000||!text.trim())throw Error("Expressão vazia ou acima do limite");
  if(!variables||typeof variables!=="object"||Array.isArray(variables)||Object.keys(variables).length>100)throw Error("Variáveis inválidas");
  for(const [k,v] of Object.entries(variables))if(!/^[A-Za-z_][A-Za-z0-9_]{0,63}$/.test(k)||Object.hasOwn(allowed,k)||["pi","e"].includes(k)||typeof v!=="number"||!Number.isFinite(v))throw Error("Variável inválida: "+k);
  const tokens=[];let i=0;
  while(i<text.length){const s=text.slice(i),ws=s.match(/^\s+/);if(ws){i+=ws[0].length;continue;}
   const n=s.match(/^(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?/),name=s.match(/^[A-Za-z_][A-Za-z0-9_]*/);
   if(n){tokens.push({type:"number",value:finite(Number(n[0]))});i+=n[0].length;}
   else if(name){tokens.push({type:"name",value:name[0]});i+=name[0].length;}
   else if("+-*/%^(),".includes(s[0])){tokens.push({type:s[0]});i++;}
   else throw Error("Símbolo não permitido");
   if(tokens.length>512)throw Error("Expressão acima do limite de tokens");
  }
  let at=0,depth=0;const peek=()=>tokens[at]?.type, take=t=>{if(peek()!==t)throw Error("Esperado: "+t);return tokens[at++];};
  function nested(fn){if(++depth>64)throw Error("Expressão muito aninhada");try{return fn();}finally{depth--;}}
  function atom(){
   if(peek()==="number")return take("number").value;
   if(peek()==="("){take("(");const v=nested(sum);take(")");return v;}
   if(peek()==="name"){
    const k=take("name").value;
    if(peek()==="("){if(!Object.hasOwn(allowed,k))throw Error("Função desconhecida");take("(");const args=[nested(sum)];while(peek()===","){take(",");args.push(nested(sum));}take(")");if(args.length!==allowed[k][0])throw Error("Quantidade de argumentos incorreta");return finite(allowed[k][1](...args));}
    if(k==="pi")return Math.PI;if(k==="e")return Math.E;if(Object.hasOwn(variables,k))return variables[k];throw Error("Variável desconhecida: "+k);
   }throw Error("Operando esperado");
  }
  function power(){const a=atom();if(peek()==="^"){take("^");return finite(a**nested(unary));}return a;}
  function unary(){if(peek()==="+"||peek()==="-"){const op=tokens[at++].type,v=nested(unary);return op==="-"?-v:v;}return power();}
  function product(){let a=unary();while(["*","/","%"].includes(peek())){const op=tokens[at++].type,b=unary();if((op==="/"||op==="%")&&b===0)throw Error("Divisor zero");a=finite(op==="*"?a*b:op==="/"?a/b:a%b);}return a;}
  function sum(){let a=product();while(["+","-"].includes(peek())){const op=tokens[at++].type,b=product();a=finite(op==="+"?a+b:a-b);}return a;}
  const value=finite(sum());if(at!==tokens.length)throw Error("Símbolos restantes");return value;
 }
 function compare(text,cases){
  if(!Array.isArray(cases)||cases.length<1||cases.length>100)throw Error("Use 1 a 100 casos");
  return cases.map((c,i)=>{try{if(!c||typeof c.expected!=="number"||!Number.isFinite(c.expected))throw Error("Expectativa inválida");const tolerance=c.tolerance??1e-9;if(typeof tolerance!=="number"||!Number.isFinite(tolerance)||tolerance<0)throw Error("Tolerância inválida");const actual=calculate(text,c.variables??{}),delta=Math.abs(actual-c.expected);return {case:i+1,actual,expected:c.expected,delta:Number.isFinite(delta)?delta:null,verdict:delta<=tolerance?"passou":"falhou"};}catch(e){return {case:i+1,verdict:"erro",error:e.message};}});
 }
 return {calculate,compare};
}
const RIPFormula=createFormula();
if(typeof module!=="undefined"&&module.exports)module.exports=RIPFormula;else globalThis.RIPFormula=RIPFormula;
