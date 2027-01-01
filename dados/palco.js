'use strict';
function touchSize({width,height,large}){
 const compact=width<620||height<510;
 return {compact,size:(compact?44:48)+large*4};
}
function contrastInk({rgb}){
 const lin=n=>n<=.04045?n/12.92:((n+.055)/1.055)**2.4;
 const y=[.2126,.7152,.0722].reduce((a,k,i)=>a+k*lin(((rgb>>(16-8*i))&255)/255),0);
 return {ink:y>.179?'#000000':'#ffffff',ratio:Math.floor(100*Math.max((y+.05)/.05,1.05/(y+.05)))/100};
}
function consoleFit(d){
 const {compact,size}=touchSize(d);
 return {...contrastInk(d),compact,size,gap:compact?6:10,columns:Math.max(1,Math.floor((d.width-24)/(size+68)))};
}
function motionBudget({reduced,load}){
 return {count:reduced?0:Math.max(3,12-Math.floor(load*9))};
}
function sparkPath({seed,phase,radius}){
 const theta=seed*2.399963,r=radius*(1-(1-phase)**3)*(.56+(seed%5)*.11);
 return {x:Math.cos(theta)*r,y:Math.sin(theta)*r+radius*phase*phase*.24,alpha:1-phase};
}
function feedbackBurst(d){
 const {count}=motionBudget(d);
 return {count,points:Array.from({length:count},(_,seed)=>sparkPath({...d,seed}))};
}
if(typeof module==='object')module.exports={touchSize,contrastInk,consoleFit,motionBudget,sparkPath,feedbackBurst};
