'use strict';
const fs=require('fs'),path=require('path'),{Book}=require('./book.js'),A=require('./engine.js');
const fixture=JSON.parse(fs.readFileSync(path.join(__dirname,'case.json'),'utf8'));
const cases=[];
for(const seed of [19,41,67]){
 const cfg={agents:12,ticks:40,seed,price:100,cash:10000,stock:4,fee:10,latency:3,ttl:6};
 const b=new Book(cfg),r=b.run(),z=new Book(cfg).run();
 const cash=r.agents.reduce((s,a)=>s+a.cash,0)+r.trades.reduce((s,t)=>s+t.fee,0),stock=r.agents.reduce((s,a)=>s+a.stock,0);
 cases.push({seed,transactions:r.trades.length,independent_cash:cash,independent_stock:stock,deterministic:JSON.stringify(r)===JSON.stringify(z),pass:cash===cfg.cash*cfg.agents&&stock===cfg.stock*cfg.agents&&r.audit.ok&&JSON.stringify(r)===JSON.stringify(z)&&r.trades.every(t=>t.buyer!==t.seller&&t.qty>0)});
}
const b=new Book({agents:3,ticks:1,seed:9,price:100,cash:10000,stock:4});
const q=fixture.menor_caso.q,rejected=b.submit(0,'S',100,q)===false;
b.submit(0,'S',100,1);b.submit(1,'S',100,1);b.submit(2,'B',100,2);
const r=b.report(),fifo=r.trades.length===2&&r.trades[0].seller===0&&r.trades[1].seller===1;
let invalid=false;try{b.submit(1,'B',-1,1)}catch{invalid=true}
const gate=cases.every(c=>c.pass)&&rejected&&fifo&&invalid&&r.audit.ok;
const rec={scope:'actual synthetic Agora Book module only; no real financial activity or advice. Native CARRASCO counterexample from fictitious order capacity.',cases,counterexample:fixture,unbacked_order_rejected:rejected,fifo,invalid_order:invalid,gate};
fs.writeFileSync(path.join(__dirname,'receipt-l1-16.json'),JSON.stringify(rec,null,2));console.log(JSON.stringify(rec));
